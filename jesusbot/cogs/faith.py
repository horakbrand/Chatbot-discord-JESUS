"""Víra: ranní a večerní zprávy s veršem.

/verse, /bless, /rollblessing a menu „Požehnat“ z v2 jsou od v3 pryč (rozhodnutí 21. 12. 2026),
/modlitba taky (22. 12. 2026).
Požehnání ke hrám posílá presence.py.
"""

from __future__ import annotations

import logging
import random
from typing import TYPE_CHECKING

import discord
from discord.ext import commands, tasks

from ..core import calendar
from ..core.ui import Colors, embed, truncate

if TYPE_CHECKING:
    from ..core.bot import JesusBot

log = logging.getLogger(__name__)


class Faith(commands.Cog):
    def __init__(self, bot: JesusBot) -> None:
        self.bot = bot
        self.morning.change_interval(time=calendar.local_time(9, 0))
        self.evening.change_interval(time=calendar.local_time(22, 0))

    async def cog_load(self) -> None:
        self.morning.start()
        self.evening.start()

    async def cog_unload(self) -> None:
        self.morning.cancel()
        self.evening.cancel()

    # ── ranní / večerní zprávy ──
    async def _broadcast(self, key: str, build) -> None:
        """Pošle zprávu do kanálu požehnání na všech serverech – max. jednou denně (i po restartu)."""
        today = calendar.today().isoformat()
        if await self.bot.db.meta_get(f"{key}_last") == today:
            return
        await self.bot.db.meta_set(f"{key}_last", today)
        sent = 0
        for guild in self.bot.guilds:
            if not self.bot.settings.guild(guild.id, f"{key}.enabled"):
                continue
            channel = self.bot.guild_channel(guild, "blessing")
            if channel is None or not self.bot.can_send(channel):
                continue
            try:
                e = await build(guild)
                if e is not None:
                    await channel.send(embed=e)
                    sent += 1
            except discord.HTTPException as ex:
                log.warning("%s zpráva na %s selhala: %s", key, guild.name, ex)
        log.info("%s zpráva odeslána na %d serverů", key, sent)

    @tasks.loop(time=calendar.local_time(9, 0))
    async def morning(self) -> None:
        content = self.bot.content
        day = calendar.today()
        feast = calendar.feast_for(day)
        season = calendar.season_for(day)

        async def build(guild: discord.Guild) -> discord.Embed:
            topic = {"christmas": "vanoce", "easter": "velikonoce"}.get(season.key) if feast else None
            v = content.verse_of_day(day, salt=str(guild.id), topic=topic)
            if feast and self.bot.settings.guild(guild.id, "seasonal.enabled"):
                e = embed(f"{feast.emoji} {feast.name}", feast.greeting, calendar.liturgical_color(day))
            else:
                greeting = random.choice([
                    "Ať tě Bůh provází celým dnem!",
                    "Nový den, další šance. Požehnané ráno!",
                    "Ať máš dnes klid a kolem sebe dobré lidi.",
                    "Dobré ráno! Trochu štěstí a Boží pomoc se dnes budou hodit.",
                ])
                e = embed("🌅 Dobré ráno!", greeting, Colors.MORNING)
            e.add_field(name="📖 Dnešní verš", value=f"*„{truncate(v.text, 900)}“*\n— **{v.ref}**", inline=False)
            if season.key != "ordinary":
                e.set_footer(text=f"{season.emoji} {season.name} · ✝️ Ježíš Bot")
            return e

        await self._broadcast("morning", build)

    @tasks.loop(time=calendar.local_time(22, 0))
    async def evening(self) -> None:
        content = self.bot.content
        day = calendar.today()

        async def build(guild: discord.Guild) -> discord.Embed:
            v = content.random_verse("vecer")
            e = embed("🌙 Dobrou noc!", "Pro dnešek už stačí. Dobře si odpočiň a zítra zase s čistou hlavou.", Colors.NIGHT)
            e.add_field(name="📖 Na dobrou noc", value=f"*„{truncate(v.text, 600)}“*\n— **{v.ref}**", inline=False)
            if self.bot.settings.guild(guild.id, "blessings.mode") == "digest":
                rows = await self.bot.db.fetchall(
                    "SELECT game, COUNT(DISTINCT user_id) AS n FROM daily_games WHERE guild_id = ? AND day = ? "
                    "GROUP BY game ORDER BY n DESC LIMIT 8",
                    (guild.id, day.isoformat()),
                )
                if rows:
                    lines = [f"🎮 **{truncate(r['game'], 40)}** – {r['n']}×" for r in rows]
                    e.add_field(name="Dnes se hrálo", value="\n".join(lines) + "\n*Díky za dnešní hraní. Zítra zase!* 🙏", inline=False)
            return e

        await self._broadcast("evening", build)

    @morning.before_loop
    @evening.before_loop
    async def _wait_ready(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: JesusBot) -> None:
    await bot.add_cog(Faith(bot))
