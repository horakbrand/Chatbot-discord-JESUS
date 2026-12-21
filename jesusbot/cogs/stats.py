"""Profil, žebříčky a týdenní souhrn – vše zvlášť pro každý server (v2 je měla společné, #3).

XP zůstává jedno na uživatele (jako ve v2, žádná data se nedělí), ale žebříček
serveru ukazuje jen jeho členy. Level se počítá vždy z aktuálního XP (#4).

Série veršů (/verse) je od v3 pryč. Sloupce streak_* v tabulce users zůstávají kvůli
exportu zpět do v2 (tools/export_v2.py), bot je jen už nezobrazuje.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

import discord
from discord import app_commands
from discord.ext import commands, tasks

from ..core import calendar, legacy
from ..core.ui import (
    Colors,
    embed,
    error_embed,
    fmt_date,
    fmt_hours,
    medal,
    plural,
    progress_bar,
    respond,
    season_color,
    truncate,
)
from ..core.xp import LevelInfo, level_info

if TYPE_CHECKING:
    from ..core.bot import JesusBot

log = logging.getLogger(__name__)

WEEKLY_KEYS = ("weekly_songs", "weekly_xp", "weekly_hours")


def fmt_int(n: float) -> str:
    """12345 → „12 345“."""
    return f"{int(n):,}".replace(",", " ")


def profile_view(
    *,
    name: str,
    avatar_url: str,
    xp: int,
    rank: Optional[int],
    games: List[Tuple[str, float]],
    n_games: int,
    total_hours: float,
    tracking: bool,
    member_since: Optional[dt.date] = None,
    guild_name: Optional[str] = None,
    color: Optional[int] = None,
) -> discord.ui.LayoutView:
    """Karta profilu (Components V2): avatar, level, progress bar, pořadí, nejhranější hry."""
    info = level_info(xp)
    view = discord.ui.LayoutView(timeout=None)
    card = discord.ui.Container(accent_colour=color if color is not None else season_color())
    card.add_item(discord.ui.Section(
        f"## 👤 {discord.utils.escape_markdown(truncate(name, 60))}\n**{info.title}** · level **{info.level}**",
        accessory=discord.ui.Thumbnail(avatar_url, description="Profilový obrázek"),
    ))
    pct = round(info.progress * 100)
    card.add_item(discord.ui.TextDisplay(
        f"`{progress_bar(info.progress, 16)}` {pct} %\n"
        f"⭐ **{fmt_int(xp)} XP** · do levelu {info.level + 1} zbývá {fmt_int(info.ceiling - xp)} XP"
    ))
    card.add_item(discord.ui.Separator())
    facts = []
    if rank:
        facts.append(f"🏆 **{rank}.** na serveru")
    if n_games:
        facts.append(f"🎮 {plural(n_games, 'hra', 'hry', 'her')}")
        facts.append(f"⏱️ {fmt_hours(total_hours)}")
    if facts:
        card.add_item(discord.ui.TextDisplay(" · ".join(facts)))
    if games:
        lines = [f"{medal(i)} {discord.utils.escape_markdown(truncate(g, 40))} – {fmt_hours(h)}" for i, (g, h) in enumerate(games, 1)]
        card.add_item(discord.ui.TextDisplay("### 🎮 Nejhranější hry\n" + "\n".join(lines)))
    elif not tracking:
        card.add_item(discord.ui.TextDisplay("-# 🎮 Sledování her má vypnuté v /soukromi."))
    else:
        card.add_item(discord.ui.TextDisplay("-# 🎮 Zatím žádné odehrané hry."))
    footer = []
    if member_since and guild_name:
        footer.append(f"na serveru {discord.utils.escape_markdown(truncate(guild_name, 40))} od {fmt_date(member_since)}")
    footer.append("✝️ Ježíš Bot")
    card.add_item(discord.ui.TextDisplay("-# " + " · ".join(footer)))
    view.add_item(card)
    return view


class Stats(commands.Cog):
    def __init__(self, bot: JesusBot) -> None:
        self.bot = bot
        self.ctx_menu = app_commands.ContextMenu(name="👤 Profil", callback=self.profile_context)
        self._v2_guild: Optional[int] = None  # server, kterému patří statistiky z v2 (legacy.ensure_guild_stats)

    async def cog_load(self) -> None:
        self.bot.tree.add_command(self.ctx_menu)
        try:
            self._v2_guild = json.loads(await self.bot.db.meta_get(legacy.GUILD_STATS_KEY) or "{}").get("guild")
        except (TypeError, ValueError, AttributeError):
            self._v2_guild = None
        self.weekly.start()

    async def cog_unload(self) -> None:
        self.bot.tree.remove_command(self.ctx_menu.name, type=self.ctx_menu.type)
        self.weekly.cancel()

    # ── pomocníci ──
    @staticmethod
    def _member_ids(guild: discord.Guild) -> set:
        return {m.id for m in guild.members if not m.bot}

    async def _ranked(self, guild: discord.Guild, sql: str, limit: int = 10) -> List[Tuple[int, float]]:
        """Seřazený žebříček omezený na členy serveru."""
        ids = self._member_ids(guild)
        rows = await self.bot.db.fetchall(sql)
        out = [(int(r[0]), float(r[1])) for r in rows if int(r[0]) in ids and r[1]]
        return out[:limit]

    def _name(self, guild: discord.Guild, uid: int) -> str:
        m = guild.get_member(uid)
        return discord.utils.escape_markdown(m.display_name) if m else f"<@{uid}>"

    # ── /profile ──
    @app_commands.command(name="profile", description="Profil: level, XP a nejhranější hry")
    @app_commands.describe(uzivatel="Čí profil zobrazit (prázdné = tvůj)")
    async def profile(self, interaction: discord.Interaction, uzivatel: Optional[discord.User] = None) -> None:
        await self._send_profile(interaction, uzivatel or interaction.user)

    async def profile_context(self, interaction: discord.Interaction, user: discord.User) -> None:
        await self._send_profile(interaction, user, ephemeral=True)

    async def _send_profile(self, interaction: discord.Interaction, target: discord.abc.User, ephemeral: bool = False) -> None:
        if target.bot:
            await respond(interaction, embed=error_embed("Boti profil nemají."), ephemeral=True)
            return
        db = self.bot.db
        xp = int(await db.fetchval("SELECT xp FROM users WHERE user_id = ?", (target.id,), 0) or 0)
        games = await db.fetchall(
            "SELECT game, hours FROM game_hours WHERE user_id = ? ORDER BY hours DESC LIMIT 5", (target.id,)
        )
        total = await db.fetchval("SELECT COALESCE(SUM(hours),0) FROM game_hours WHERE user_id = ?", (target.id,), 0)
        n_games = await db.fetchval("SELECT COUNT(*) FROM game_hours WHERE user_id = ?", (target.id,), 0)
        guild = interaction.guild
        member = guild.get_member(target.id) if guild else None
        view = profile_view(
            name=target.display_name,
            avatar_url=target.display_avatar.url,
            xp=xp,
            rank=await self._rank_of(guild, target.id) if guild else None,
            games=[(str(g["game"]), float(g["hours"])) for g in games],
            n_games=int(n_games or 0),
            total_hours=float(total or 0),
            tracking=bool(self.bot.settings.user(target.id, "tracking")),
            member_since=member.joined_at.date() if member is not None and member.joined_at else None,
            guild_name=guild.name if guild else None,
        )
        try:
            if interaction.response.is_done():
                await interaction.followup.send(view=view, ephemeral=ephemeral)
            else:
                await interaction.response.send_message(view=view, ephemeral=ephemeral)
        except discord.HTTPException as e:
            log.warning("Profil se nepodařilo poslat: %s", e)

    async def _rank_of(self, guild: discord.Guild, user_id: int) -> Optional[int]:
        ranked = await self._ranked(guild, "SELECT user_id, xp FROM users ORDER BY xp DESC", limit=100000)
        for i, (uid, _) in enumerate(ranked, 1):
            if uid == user_id:
                return i
        return None

    # ── /leaderboard ──
    @app_commands.command(name="leaderboard", description="Žebříček serveru – XP nebo odehrané hodiny")
    @app_commands.describe(podle="Podle čeho řadit")
    @app_commands.choices(podle=[
        app_commands.Choice(name="⭐ XP", value="xp"),
        app_commands.Choice(name="🎮 Odehrané hodiny", value="hours"),
        app_commands.Choice(name="📅 Hodiny tento týden", value="weekly"),
    ])
    @app_commands.guild_only()
    async def leaderboard(self, interaction: discord.Interaction, podle: Optional[app_commands.Choice[str]] = None) -> None:
        guild = interaction.guild
        assert guild is not None
        kind = podle.value if podle else "xp"
        queries = {
            "xp": ("⭐ Žebříček XP", "SELECT user_id, xp FROM users ORDER BY xp DESC"),
            "hours": ("🎮 Nejvíc odehráno", "SELECT user_id, SUM(hours) FROM game_hours GROUP BY user_id ORDER BY 2 DESC"),
            "weekly": ("📅 Nejvíc odehráno tento týden", "SELECT user_id, hours FROM weekly_hours ORDER BY hours DESC"),
        }
        title, sql = queries[kind]
        ranked = await self._ranked(guild, sql)
        if not ranked:
            await respond(interaction, embed=error_embed("Zatím tu nejsou žádná data."), ephemeral=True)
            return
        lines = []
        for i, (uid, value) in enumerate(ranked, 1):
            if kind == "xp":
                info = level_info(int(value))
                val = f"**{int(value):,}** XP · {info.title}".replace(",", " ")
            else:
                val = f"**{fmt_hours(value)}**"
            lines.append(f"{medal(i)} {self._name(guild, uid)} – {val}")
        e = embed(title, "\n".join(lines), season_color())
        e.set_footer(text=f"{guild.name} · ✝️ Ježíš Bot")
        await respond(interaction, embed=e)

    # ── /serverstats ──
    @app_commands.command(name="serverstats", description="Statistiky serveru – lidé, hraní, hudba, tento týden")
    @app_commands.guild_only()
    async def serverstats(self, interaction: discord.Interaction) -> None:
        assert interaction.guild is not None
        await respond(interaction, embed=await self.serverstats_embed(interaction.guild))

    async def _counters(self, guild_id: int) -> Dict[str, float]:
        rows = await self.bot.db.fetchall("SELECT key, value FROM counters WHERE scope = ?", (f"guild:{guild_id}",))
        return {r["key"]: float(r["value"]) for r in rows}

    async def _game_totals(self, guild: discord.Guild) -> Tuple[Dict[str, float], int]:
        """Odehrané hodiny podle her (jen dnešní členové serveru) a kolik z nich hraje."""
        ids = self._member_ids(guild)
        per_game: Dict[str, float] = {}
        players = set()
        for r in await self.bot.db.fetchall("SELECT user_id, game, hours FROM game_hours"):
            uid = int(r["user_id"])
            if uid in ids:
                per_game[r["game"]] = per_game.get(r["game"], 0.0) + float(r["hours"])
                players.add(uid)
        return per_game, len(players)

    async def _games_since(self, guild_id: int, since: dt.date, limit: int = 5) -> List[Tuple[str, int]]:
        """Co se na serveru od daného dne hrálo, podle počtu hráčů (daily_games drží 14 dní)."""
        rows = await self.bot.db.fetchall(
            "SELECT game, COUNT(DISTINCT user_id) AS n FROM daily_games WHERE guild_id = ? AND day >= ? "
            "GROUP BY game ORDER BY n DESC, game LIMIT ?",
            (guild_id, since.isoformat(), limit),
        )
        return [(str(r["game"]), int(r["n"])) for r in rows]

    @staticmethod
    def _games_by_players(games: List[Tuple[str, int]]) -> str:
        return "\n".join(
            f"{medal(i)} {truncate(g, 40)} – {plural(n, 'hráč', 'hráči', 'hráčů')}" for i, (g, n) in enumerate(games, 1)
        )

    def counts_since_v3(self, guild_id: int) -> bool:
        """Server z v2, kterému se jeho statistiky z v2 připsat nepodařilo (v2 jich měla víc)."""
        return bool(self.bot.settings.guild(guild_id, "legacy")) and self._v2_guild != guild_id

    async def serverstats_embed(self, guild: discord.Guild) -> discord.Embed:
        c = await self._counters(guild.id)
        per_game, players = await self._game_totals(guild)
        top = sorted(per_game.items(), key=lambda kv: kv[1], reverse=True)[:5]
        today = await self._games_since(guild.id, calendar.today())
        people = len(self._member_ids(guild)) or int(guild.member_count or 0)

        e = embed(f"📊 {guild.name}", None, Colors.INFO)
        if guild.icon:
            e.set_thumbnail(url=guild.icon.url)
        e.add_field(name="👥 Lidé", value=fmt_int(people))
        e.add_field(name="🎮 Hráči", value=fmt_int(players))
        e.add_field(name="🕹️ Her", value=fmt_int(len(per_game)))
        e.add_field(name="⏱️ Odehráno", value=fmt_hours(sum(per_game.values())))
        e.add_field(name="🎵 Skladeb", value=fmt_int(c.get("songs_total", 0)))
        e.add_field(name="⭐ XP", value=fmt_int(c.get("xp_total", 0)))
        e.add_field(name="🧠 Kvízů", value=fmt_int(c.get("quizzes", 0)))
        e.add_field(name="🎲 Miniher", value=fmt_int(c.get("minigames", 0)))
        e.add_field(name="👥 Part", value=fmt_int(c.get("squads", 0)))
        e.add_field(
            name="📅 Tento týden",
            value=f"⏱️ {fmt_hours(c.get('weekly_hours', 0.0))} · ⭐ {fmt_int(c.get('weekly_xp', 0))} XP · "
                  f"🎵 {plural(int(c.get('weekly_songs', 0)), 'skladba', 'skladby', 'skladeb')}",
            inline=False,
        )
        if top:
            e.add_field(
                name="🔥 Nejhranější hry",
                value="\n".join(f"{medal(i)} {truncate(g, 40)} – {fmt_hours(h)}" for i, (g, h) in enumerate(top, 1)),
                inline=False,
            )
        if today:
            e.add_field(name="🕹️ Dnes se hraje", value=self._games_by_players(today), inline=False)
        footer = "Hodiny a hry: členové serveru · ✝️ Ježíš Bot"
        if self.counts_since_v3(guild.id):
            footer = "Skladby a XP se tu počítají od přechodu na v3 · " + footer
        e.set_footer(text=footer)
        return e

    # ── týdenní souhrn ──
    async def _weekly_embed(self, guild: discord.Guild) -> discord.Embed:
        c = await self._counters(guild.id)
        top = await self._ranked(guild, "SELECT user_id, hours FROM weekly_hours ORDER BY hours DESC", limit=5)
        end = calendar.today()
        start = end - dt.timedelta(days=6)
        e = embed("📅 Týdenní shrnutí", f"{start:%d.%m.} – {end:%d.%m.%Y}", Colors.MORNING)
        e.add_field(name="🎮 Odehráno", value=fmt_hours(c.get("weekly_hours", 0.0)))
        e.add_field(name="⭐ XP", value=fmt_int(c.get("weekly_xp", 0)))
        e.add_field(name="🎵 Skladeb", value=str(int(c.get("weekly_songs", 0))))
        if top:
            e.add_field(
                name="🏆 Hráči týdne",
                value="\n".join(f"{medal(i)} {self._name(guild, uid)} – {fmt_hours(h)}" for i, (uid, h) in enumerate(top, 1)),
                inline=False,
            )
        else:
            e.add_field(name="🏆 Hráči týdne", value="Tento týden je klid. Užijte si odpočinek! 🕊️", inline=False)
        games = await self._games_since(guild.id, start)
        if games:
            e.add_field(name="🕹️ Hry týdne", value=self._games_by_players(games), inline=False)
        return e

    @app_commands.command(name="weeklysummary", description="Souhrn tohoto týdne na serveru")
    @app_commands.guild_only()
    async def weeklysummary(self, interaction: discord.Interaction) -> None:
        assert interaction.guild is not None
        await respond(interaction, embed=await self._weekly_embed(interaction.guild))

    @tasks.loop(time=calendar.local_time(19, 0))
    async def weekly(self) -> None:
        today = calendar.today()
        if today.weekday() != 6:  # jen v neděli
            return
        week = calendar.week_key(today)
        if await self.bot.db.meta_get("weekly_last_reset") == week:
            return
        sent = 0
        for guild in self.bot.guilds:
            if not self.bot.settings.guild(guild.id, "weekly.enabled"):
                continue
            ch = self.bot.guild_channel(guild, "blessing")
            if ch is None or not self.bot.can_send(ch):
                continue
            try:
                await ch.send(embed=await self._weekly_embed(guild))
                sent += 1
            except discord.HTTPException as e:
                log.warning("Týdenní souhrn na %s selhal: %s", guild.name, e)
        await self._reset_week(week)
        log.info("Týdenní souhrn odeslán na %d serverů, týdenní statistiky vynulovány (%s)", sent, week)

    async def _reset_week(self, week: str) -> None:
        """Archivuje týdenní čísla (pro jistotu) a vynuluje je – v jedné transakci."""

        def _do(conn) -> None:
            counters = [dict(r) for r in conn.execute(
                "SELECT scope, key, value FROM counters WHERE key IN (?,?,?)", WEEKLY_KEYS
            )]
            hours = [tuple(r) for r in conn.execute("SELECT user_id, hours FROM weekly_hours")]
            conn.execute(
                "INSERT OR REPLACE INTO meta(key, value) VALUES(?, ?)",
                (f"weekly_archive:{week}", json.dumps({"counters": counters, "hours": hours})),
            )
            conn.execute("UPDATE counters SET value = 0 WHERE key IN (?,?,?)", WEEKLY_KEYS)
            conn.execute("DELETE FROM weekly_hours")
            conn.execute("DELETE FROM counters WHERE scope = 'daily'")
            conn.execute("DELETE FROM cooldowns WHERE until < CAST(strftime('%s','now') AS REAL)")
            conn.execute("DELETE FROM daily_games WHERE day < date('now', '-14 day')")
            conn.execute("DELETE FROM counters WHERE key LIKE 'blessings:%' AND key < ?",
                         (f"blessings:{(calendar.today() - dt.timedelta(days=14)).isoformat()}",))
            conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES('weekly_last_reset', ?)", (week,))
            conn.execute(  # ISO čas pro export zpět do v2 (stats.last_weekly_reset)
                "INSERT OR REPLACE INTO meta(key, value) VALUES('weekly_last_reset_at', ?)",
                (dt.datetime.now().isoformat(timespec="seconds"),),
            )
            # archivy starší než ~půl roku pryč
            old = [r[0] for r in conn.execute("SELECT key FROM meta WHERE key LIKE 'weekly_archive:%' ORDER BY key")]
            for k in old[:-26]:
                conn.execute("DELETE FROM meta WHERE key = ?", (k,))

        await self.bot.db.transaction(_do)

    @weekly.before_loop
    async def _before_weekly(self) -> None:
        await self.bot.wait_until_ready()

    # ── nový level ──
    @commands.Cog.listener()
    async def on_jesus_levelup(self, guild: Optional[discord.Guild], user_id: int, info: LevelInfo) -> None:
        if guild is None or info.level < 2 or not self.bot.settings.user(user_id, "levelup"):
            return
        if calendar.is_quiet_hours():
            return
        ch = self.bot.guild_channel(guild, "blessing")
        if ch is None or not self.bot.can_send(ch):
            return
        member = guild.get_member(user_id)
        if member is None:
            return
        e = embed(None, f"🎉 **{discord.utils.escape_markdown(member.display_name)}** dosáhl(a) levelu **{info.level}** – {info.title}!", season_color())
        e.set_footer(text="Oznámení vypneš v /soukromi · ✝️ Ježíš Bot")
        try:
            await ch.send(embed=e)
        except discord.HTTPException:
            pass


async def setup(bot: JesusBot) -> None:
    await bot.add_cog(Stats(bot))
