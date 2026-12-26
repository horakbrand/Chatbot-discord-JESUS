"""Hry zdarma – /freegames a denní přehled ve 20:10, který obsahuje JEN nové hry.

v2 posílala každý den stejný seznam (Epic mění hry jednou týdně → 7× totéž, až 10 embedů).

Každý server si v /nastaveni → 🎁 Hry zdarma vybere obchody (`freegames.platforms`) a může
vybrat roli, kterou bot u nových her označí (`freegames.role`) – bez výběru nikoho neoznačí.
„Brzy zdarma“ z Epicu je jen řádek v přehledu, samo o sobě se neposílá.
"""

from __future__ import annotations

import datetime as dt
import logging
from typing import TYPE_CHECKING, Iterable, List, Optional, Sequence, Set

import discord
from discord import app_commands
from discord.ext import commands, tasks

from ..core import calendar
from ..core.ui import Colors, embed, error_embed, respond, truncate
from ..services.freegames import PLATFORMS, SOURCE_LABELS, FreeGame, FreeGamesService

if TYPE_CHECKING:
    from ..core.bot import JesusBot

log = logging.getLogger(__name__)

MAX_EMBEDS = 10  # limit Discordu na zprávu
MAX_UPCOMING = 5


def platform_label(key: str) -> str:
    label, _color, icon = SOURCE_LABELS.get(key, (key, 0, "🎁"))
    return f"{icon} {label}"


def server_platforms(value) -> Set[str]:
    """Nastavení `freegames.platforms` → množina obchodů (None nebo nesmysl = všechny)."""
    if isinstance(value, (list, tuple)):
        chosen = {str(v) for v in value if str(v) in PLATFORMS}
        if chosen:
            return chosen
    return set(PLATFORMS)


def ping_for(guild: discord.Guild, role_id: Optional[int]):
    """(text, allowed_mentions) – označí jen roli vybranou správcem, nikoho jiného."""
    role = guild.get_role(role_id) if role_id else None
    if role is None or role.is_default():
        return None, discord.AllowedMentions.none()
    return role.mention, discord.AllowedMentions(everyone=False, users=False, roles=[role], replied_user=False)


def game_embed(g: FreeGame, big_image: bool) -> discord.Embed:
    label, color, icon = SOURCE_LABELS.get(g.source, (g.source.title(), Colors.FREE, "🎁"))
    title = f"{icon} {truncate(g.title, 200)}"
    e = discord.Embed(title=title, url=g.url, color=color)
    lines = []
    if g.upcoming and g.starts_at:
        lines.append(f"🔜 Zdarma od <t:{int(g.starts_at.timestamp())}:f>")
    elif g.ends_at:
        lines.append(f"⏳ Zdarma do <t:{int(g.ends_at.timestamp())}:f> (<t:{int(g.ends_at.timestamp())}:R>)")
    if g.worth:
        lines.append(f"💰 Běžná cena: ~~{g.worth}~~ → **zdarma**")
    if g.note:
        lines.append(g.note)
    e.description = "\n".join(lines) or "Zdarma na omezenou dobu."
    e.set_author(name=label)
    if g.image:
        if big_image:
            e.set_image(url=g.image)
        else:
            e.set_thumbnail(url=g.image)
    return e


def upcoming_lines(games: Iterable[FreeGame]) -> List[str]:
    out = []
    for g in games:
        when = f" – od <t:{int(g.starts_at.timestamp())}:f>" if g.starts_at else ""
        out.append(f"{SOURCE_LABELS.get(g.source, ('', 0, '🎁'))[2]} [{truncate(g.title, 80)}]({g.url}){when}")
    return out[:MAX_UPCOMING]


def build_message(games: Sequence[FreeGame], title: str, upcoming: Sequence[FreeGame] = ()) -> List[discord.Embed]:
    """Hlavička + embed za každou hru, která je zdarma TEĎ. Co bude zdarma brzy, je jen řádek v hlavičce."""
    current = [g for g in games if not g.upcoming]
    soon = [*(g for g in games if g.upcoming), *(g for g in upcoming if g.upcoming)]
    shown = current[: MAX_EMBEDS - 1]
    big = len(shown) <= 3
    head = embed(title, None, Colors.FREE)
    if shown:
        head.description = f"Aktuální nabídky zdarma: **{len(shown)}**\nNezapomeň si hry vyzvednout, než akce skončí."
    else:
        head.description = "Momentálně nic zdarma není. Na další nabídky si chvíli počkáme:"
    if soon:
        head.add_field(name="🔜 Brzy zdarma", value="\n".join(upcoming_lines(soon)), inline=False)
    sources = {g.source for g in shown}
    footer = "✝️ Ježíš Bot"
    if sources & {"steam", "gog", "itchio"}:
        footer += " · Steam, GOG a itch.io: GamerPower.com"
    head.set_footer(text=footer)
    return [head] + [game_embed(g, big) for g in shown]


class FreeGames(commands.Cog):
    def __init__(self, bot: JesusBot) -> None:
        self.bot = bot
        self.service = FreeGamesService()
        # 20:10 hlavní běh, další časy jen jako opakování, kdyby zdroje zrovna nefungovaly
        self.daily.change_interval(time=[calendar.local_time(20, 10), calendar.local_time(20, 40), calendar.local_time(21, 30)])

    async def cog_load(self) -> None:
        self.daily.start()

    async def cog_unload(self) -> None:
        self.daily.cancel()
        await self.service.close()

    @app_commands.command(name="freegames", description="Hry zdarma – Epic Games, Steam, GOG, itch.io a PlayStation Plus")
    async def freegames(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(thinking=True)
        result = await self.service.fetch()
        if interaction.guild is not None:
            allowed = server_platforms(self.bot.settings.guild(interaction.guild.id, "freegames.platforms"))
            result.games = [g for g in result.games if g.source in allowed]
        if not result.games:
            failed = [k for k, v in result.status.items() if v != "ok"]
            msg = "Momentálně tu nejsou žádné nabídky her zdarma."
            if failed:
                msg = f"Nepodařilo se načíst: {', '.join(failed)}. Zkus to prosím později."
            await respond(interaction, embed=error_embed(msg))
            return
        await interaction.followup.send(embeds=build_message(result.games, "🎁 Hry zdarma"))

    @tasks.loop(time=calendar.local_time(20, 10))
    async def daily(self) -> None:
        day = calendar.today().isoformat()
        if await self.bot.db.meta_get("freegames_last") == day:
            return
        result = await self.service.fetch(force=True)
        if not any(v == "ok" for v in result.status.values()):
            log.warning("Hry zdarma: všechny zdroje selhaly, zkusím to znovu později (%s)", result.status)
            return
        await self.bot.db.meta_set("freegames_last", day)
        if not result.games:
            log.info("Hry zdarma: dnes nic zdarma")
            return
        posted = 0
        for guild in self.bot.guilds:
            if not self.bot.settings.guild(guild.id, "freegames.enabled"):
                continue
            ch = self.bot.guild_channel(guild, "freegames")
            if ch is None or not self.bot.can_send(ch):
                continue
            rows = await self.bot.db.fetchall(
                "SELECT item_key FROM posted_items WHERE guild_id = ? AND kind = 'freegame'", (guild.id,)
            )
            known = {r["item_key"] for r in rows}
            allowed = server_platforms(self.bot.settings.guild(guild.id, "freegames.platforms"))
            fresh = [g for g in result.games if g.key not in known and not g.upcoming and g.source in allowed]
            if not fresh:
                continue
            soon = [g for g in result.games if g.upcoming and g.source in allowed]
            content, mentions = ping_for(guild, self.bot.settings.role_id(guild.id, "freegames.role"))
            try:
                await ch.send(content=content, embeds=build_message(fresh, "🎁 Nové hry zdarma", soon),
                              allowed_mentions=mentions)
            except discord.HTTPException as e:
                log.warning("Hry zdarma na %s selhaly: %s", guild.name, e)
                continue
            now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
            await self.bot.db.executemany(
                "INSERT OR IGNORE INTO posted_items(guild_id, kind, item_key, posted_at) VALUES(?, 'freegame', ?, ?)",
                [(guild.id, g.key, now) for g in fresh],
            )
            posted += 1
        await self.bot.db.execute("DELETE FROM posted_items WHERE posted_at < ?", (
            (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=120)).isoformat(timespec="seconds"),
        ))
        log.info("Hry zdarma: nové hry poslány na %d serverů", posted)

    @daily.before_loop
    async def _before_daily(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: JesusBot) -> None:
    await bot.add_cog(FreeGames(bot))
