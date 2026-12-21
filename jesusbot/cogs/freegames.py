"""Hry zdarma – /freegames a denní přehled ve 20:10, který obsahuje JEN nové hry.

v2 posílala každý den stejný seznam (Epic mění hry jednou týdně → 7× totéž, až 10 embedů).
"""

from __future__ import annotations

import datetime as dt
import logging
from typing import TYPE_CHECKING, List

import discord
from discord import app_commands
from discord.ext import commands, tasks

from ..core import calendar
from ..core.ui import Colors, embed, error_embed, respond, truncate
from ..services.freegames import SOURCE_LABELS, FreeGame, FreeGamesService

if TYPE_CHECKING:
    from ..core.bot import JesusBot

log = logging.getLogger(__name__)

MAX_EMBEDS = 10  # limit Discordu na zprávu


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


def build_message(games: List[FreeGame], title: str) -> List[discord.Embed]:
    shown = games[: MAX_EMBEDS - 1]
    big = len(shown) <= 3
    head = embed(title, None, Colors.FREE)
    current = sum(1 for g in shown if not g.upcoming)
    upcoming = len(shown) - current
    parts = []
    if current:
        parts.append(f"**{current}** zdarma teď")
    if upcoming:
        parts.append(f"**{upcoming}** brzy")
    head.description = " · ".join(parts) + "\nRychle si je vyzvedni – po skončení akce už zdarma nebudou. 🙏"
    sources = {g.source for g in shown}
    footer = "✝️ Ježíš Bot"
    if sources & {"steam", "gog"}:
        footer += " · Steam/GOG: data z GamerPower.com"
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

    @app_commands.command(name="freegames", description="Hry zdarma – Epic Games, Steam, GOG a PlayStation Plus")
    async def freegames(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(thinking=True)
        result = await self.service.fetch()
        if not result.games:
            failed = [k for k, v in result.status.items() if v != "ok"]
            msg = "Teď nejsou žádné hry zdarma."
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
            fresh = [g for g in result.games if g.key not in known and not g.upcoming]
            if not fresh:
                continue
            try:
                await ch.send(embeds=build_message(fresh, "🎁 Nové hry zdarma"))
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
