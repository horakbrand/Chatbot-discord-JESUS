"""Profil, žebříčky a týdenní souhrn – vše zvlášť pro každý server (v2 je měla společné, #3).

XP zůstává jedno na uživatele (jako ve v2, žádná data se nedělí), ale žebříček
serveru ukazuje jen jeho členy. Level se počítá vždy z aktuálního XP (#4).
"""

from __future__ import annotations

import datetime as dt
import json
import logging
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

import discord
from discord import app_commands
from discord.ext import commands, tasks

from ..core import calendar
from ..core.ui import Colors, embed, error_embed, fmt_hours, medal, plural, progress_bar, respond, truncate
from ..core.xp import LevelInfo, level_info

if TYPE_CHECKING:
    from ..core.bot import JesusBot

log = logging.getLogger(__name__)

WEEKLY_KEYS = ("weekly_songs", "weekly_xp", "weekly_hours")


class Stats(commands.Cog):
    def __init__(self, bot: JesusBot) -> None:
        self.bot = bot
        self.ctx_menu = app_commands.ContextMenu(name="👤 Profil", callback=self.profile_context)

    async def cog_load(self) -> None:
        self.bot.tree.add_command(self.ctx_menu)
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
    @app_commands.command(name="profile", description="Profil: level, XP, série veršů a nejhranější hry")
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
        row = await db.fetchone("SELECT xp, streak_count, streak_last, streak_best FROM users WHERE user_id = ?", (target.id,))
        xp = int(row["xp"]) if row else 0
        info = level_info(xp)
        games = await db.fetchall(
            "SELECT game, hours FROM game_hours WHERE user_id = ? ORDER BY hours DESC LIMIT 5", (target.id,)
        )
        total = await db.fetchval("SELECT COALESCE(SUM(hours),0) FROM game_hours WHERE user_id = ?", (target.id,), 0)
        n_games = await db.fetchval("SELECT COUNT(*) FROM game_hours WHERE user_id = ?", (target.id,), 0)

        e = embed(f"👤 {target.display_name}", None, Colors.GOLD)
        e.set_thumbnail(url=target.display_avatar.url)
        e.add_field(
            name=f"{info.title} · level {info.level}",
            value=f"{progress_bar(info.progress, 14)}\n**{xp:,}** XP · do dalšího levelu {info.ceiling - xp:,} XP".replace(",", " "),
            inline=False,
        )
        streak = int(row["streak_count"]) if row else 0
        last = row["streak_last"] if row else None
        alive = last in (calendar.today().isoformat(), (calendar.today() - dt.timedelta(days=1)).isoformat())
        best = int(row["streak_best"]) if row else 0
        e.add_field(name="🔥 Série veršů", value=f"{streak if alive else 0} dní (rekord {best})")
        if interaction.guild:
            rank = await self._rank_of(interaction.guild, target.id)
            if rank:
                e.add_field(name="🏆 Pořadí na serveru", value=f"{rank}.")
        if games:
            lines = [f"`{fmt_hours(float(g['hours'])):>7}` {truncate(g['game'], 40)}" for g in games]
            e.add_field(
                name=f"🎮 Hry ({plural(int(n_games), 'hra', 'hry', 'her')}, celkem {fmt_hours(float(total))})",
                value="\n".join(lines),
                inline=False,
            )
        elif not self.bot.settings.user(target.id, "tracking"):
            e.add_field(name="🎮 Hry", value="Sledování her má vypnuté.", inline=False)
        await respond(interaction, embed=e, ephemeral=ephemeral)

    async def _rank_of(self, guild: discord.Guild, user_id: int) -> Optional[int]:
        ranked = await self._ranked(guild, "SELECT user_id, xp FROM users ORDER BY xp DESC", limit=100000)
        for i, (uid, _) in enumerate(ranked, 1):
            if uid == user_id:
                return i
        return None

    # ── /leaderboard ──
    @app_commands.command(name="leaderboard", description="Žebříček serveru – XP, odehrané hodiny nebo série veršů")
    @app_commands.describe(podle="Podle čeho řadit")
    @app_commands.choices(podle=[
        app_commands.Choice(name="⭐ XP", value="xp"),
        app_commands.Choice(name="🎮 Odehrané hodiny", value="hours"),
        app_commands.Choice(name="📅 Hodiny tento týden", value="weekly"),
        app_commands.Choice(name="🔥 Série veršů", value="streak"),
    ])
    @app_commands.guild_only()
    async def leaderboard(self, interaction: discord.Interaction, podle: Optional[app_commands.Choice[str]] = None) -> None:
        guild = interaction.guild
        assert guild is not None
        kind = podle.value if podle else "xp"
        today = calendar.today()
        yesterday = (today - dt.timedelta(days=1)).isoformat()
        queries = {
            "xp": ("⭐ Žebříček XP", "SELECT user_id, xp FROM users ORDER BY xp DESC"),
            "hours": ("🎮 Nejvíc odehráno", "SELECT user_id, SUM(hours) FROM game_hours GROUP BY user_id ORDER BY 2 DESC"),
            "weekly": ("📅 Nejvíc odehráno tento týden", "SELECT user_id, hours FROM weekly_hours ORDER BY hours DESC"),
            "streak": (
                "🔥 Nejdelší série veršů",
                f"SELECT user_id, streak_count FROM users WHERE streak_last IN ('{today.isoformat()}', '{yesterday}') "
                "ORDER BY streak_count DESC",
            ),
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
            elif kind == "streak":
                val = f"**{int(value)}** dní"
            else:
                val = f"**{fmt_hours(value)}**"
            lines.append(f"{medal(i)} {self._name(guild, uid)} – {val}")
        e = embed(title, "\n".join(lines), Colors.GOLD)
        e.set_footer(text=f"{guild.name} · ✝️ Ježíš Bot")
        await respond(interaction, embed=e)

    # ── /serverstats ──
    @app_commands.command(name="serverstats", description="Statistiky serveru – hudba, hraní, kvízy")
    @app_commands.guild_only()
    async def serverstats(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        assert guild is not None
        scope = f"guild:{guild.id}"
        db = self.bot.db
        rows = await db.fetchall("SELECT key, value FROM counters WHERE scope = ?", (scope,))
        c: Dict[str, float] = {r["key"]: float(r["value"]) for r in rows}
        ids = self._member_ids(guild)
        game_rows = await db.fetchall("SELECT user_id, game, hours FROM game_hours")
        per_game: Dict[str, float] = {}
        for r in game_rows:
            if int(r["user_id"]) in ids:
                per_game[r["game"]] = per_game.get(r["game"], 0.0) + float(r["hours"])
        top = sorted(per_game.items(), key=lambda kv: kv[1], reverse=True)[:5]

        e = embed(f"📊 {guild.name}", None, Colors.INFO)
        if guild.icon:
            e.set_thumbnail(url=guild.icon.url)
        e.add_field(name="👥 Členové", value=str(guild.member_count or len(guild.members)))
        e.add_field(name="🎵 Přehráno skladeb", value=f"{int(c.get('songs_total', 0)):,}".replace(",", " "))
        e.add_field(name="⭐ Získáno XP", value=f"{int(c.get('xp_total', 0)):,}".replace(",", " "))
        e.add_field(name="🎮 Odehráno", value=fmt_hours(sum(per_game.values())))
        e.add_field(name="🧠 Kvízů", value=str(int(c.get("quizzes", 0))))
        e.add_field(name="⚔️ Duelů", value=str(int(c.get("duels", 0))))
        if top:
            e.add_field(
                name="🔥 Nejhranější hry",
                value="\n".join(f"{medal(i)} {truncate(g, 40)} – {fmt_hours(h)}" for i, (g, h) in enumerate(top, 1)),
                inline=False,
            )
        if self.bot.settings.guild(guild.id, "legacy"):
            e.set_footer(text="Počty skladeb/XP se po serverech sčítají od přechodu na v3 · ✝️ Ježíš Bot")
        await respond(interaction, embed=e)

    # ── týdenní souhrn ──
    async def _weekly_embed(self, guild: discord.Guild) -> discord.Embed:
        scope = f"guild:{guild.id}"
        db = self.bot.db
        c = {r["key"]: float(r["value"]) for r in await db.fetchall("SELECT key, value FROM counters WHERE scope = ?", (scope,))}
        top = await self._ranked(guild, "SELECT user_id, hours FROM weekly_hours ORDER BY hours DESC", limit=5)
        end = calendar.today()
        start = end - dt.timedelta(days=6)
        e = embed("📅 Týdenní shrnutí", f"{start:%d.%m.} – {end:%d.%m.%Y}", Colors.MORNING)
        e.add_field(name="🎮 Odehráno", value=fmt_hours(c.get("weekly_hours", 0.0)))
        e.add_field(name="⭐ XP", value=f"{int(c.get('weekly_xp', 0)):,}".replace(",", " "))
        e.add_field(name="🎵 Skladeb", value=str(int(c.get("weekly_songs", 0))))
        if top:
            e.add_field(
                name="🏆 Hráči týdne",
                value="\n".join(f"{medal(i)} {self._name(guild, uid)} – {fmt_hours(h)}" for i, (uid, h) in enumerate(top, 1)),
                inline=False,
            )
        else:
            e.add_field(name="🏆 Hráči týdne", value="Tento týden je klid. Užijte si odpočinek! 🕊️", inline=False)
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
        e = embed(None, f"🎉 **{discord.utils.escape_markdown(member.display_name)}** dosáhl(a) levelu **{info.level}** – {info.title}!", Colors.GOLD)
        e.set_footer(text="Oznámení vypneš v /nastaveni · ✝️ Ježíš Bot")
        try:
            await ch.send(embed=e)
        except discord.HTTPException:
            pass


async def setup(bot: JesusBot) -> None:
    await bot.add_cog(Stats(bot))
