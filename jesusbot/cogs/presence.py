"""Hry: požehnání při spuštění hry a měření odehraných hodin.

Proti v2:
- požehnání nejvýš 1× denně na hráče (režim „daily“), denní limit na server, noční klid,
  každý si ho může vypnout přes /soukromi,
- hodiny se zapisují jednou za 5 minut jedním malým zápisem (v2 přepisovala celý JSON),
- žádné role za hraní: v2 je sama vytvářela a rozdávala (Gamer, No Lifer…), v3 role
  nevytváří ani nepřiděluje. Existující role z v2 na serverech zůstanou, bot na ně nesahá.
"""

from __future__ import annotations

import datetime as dt
import logging
import random
import time
from typing import TYPE_CHECKING, Dict, Optional, Set, Tuple

import discord
from discord.ext import commands, tasks

from ..content import normalize
from ..core import calendar
from ..core.ui import embed, season_color

if TYPE_CHECKING:
    from ..core.bot import JesusBot

log = logging.getLogger(__name__)

TRACK_MINUTES = 5
EVERY_MODE_COOLDOWN = 3600

STATUSES = [
    "🎵 /play – hudba z YouTube",
    "🙏 /modlitba – modlitby",
    "🧠 /biblicquiz – biblický kvíz",
    "🎲 /minihra – biblické minihry",
    "👥 /squadup – parta na hraní",
    "🎁 /freegames – hry zdarma",
    "❓ /help – co umím",
]


def playing_activity(member: discord.Member) -> Optional[str]:
    for a in member.activities:
        if a.type == discord.ActivityType.playing and getattr(a, "name", None):
            return str(a.name)[:200]
    return None


def end_of_day_ts() -> float:
    now = calendar.now()
    tomorrow = dt.datetime.combine(now.date() + dt.timedelta(days=1), dt.time(0, 0), tzinfo=now.tzinfo)
    return tomorrow.timestamp()


class Presence(commands.Cog):
    def __init__(self, bot: JesusBot) -> None:
        self.bot = bot
        self._inflight: Set[Tuple[int, int]] = set()
        self._status_i = 0

    async def cog_load(self) -> None:
        self.track.start()
        self.rotate_status.start()

    async def cog_unload(self) -> None:
        self.track.cancel()
        self.rotate_status.cancel()

    # ── požehnání při spuštění hry ──
    @commands.Cog.listener()
    async def on_presence_update(self, before: discord.Member, after: discord.Member) -> None:
        if after.bot or after.guild is None:
            return
        game = playing_activity(after)
        if not game or game == playing_activity(before):
            return
        try:
            await self._on_game_start(after, game)
        except Exception:
            log.exception("Zpracování spuštění hry selhalo (%s, %s)", after.id, game)

    async def _on_game_start(self, member: discord.Member, game: str) -> None:
        guild = member.guild
        s = self.bot.settings
        today = calendar.today().isoformat()
        if s.user(member.id, "tracking"):
            await self.bot.db.execute(
                "INSERT OR IGNORE INTO daily_games(guild_id, user_id, game, day) VALUES(?,?,?,?)",
                (guild.id, member.id, game, today),
            )

        mode = s.guild(guild.id, "blessings.mode")
        if mode in ("off", "digest") or not s.user(member.id, "blessings"):
            return
        if s.guild(guild.id, "blessings.quiet_hours") and calendar.is_quiet_hours():
            return
        channel = self.bot.guild_channel(guild, "blessing")
        if channel is None or not self.bot.can_send(channel):
            return

        flight = (guild.id, member.id)
        if flight in self._inflight:  # Discord posílá presence změny v rychlých dávkách
            return
        self._inflight.add(flight)
        try:
            now = time.time()
            if mode == "every":
                key, until = f"gb:{guild.id}:{member.id}:{normalize(game)}", now + EVERY_MODE_COOLDOWN
            else:  # daily
                key, until = f"gb:{guild.id}:{member.id}:{today}", end_of_day_ts()
            if await self.bot.db.cooldown_left(key, now) > 0:
                return
            cap = int(s.guild(guild.id, "blessings.daily_cap") or 0)
            cap_key = f"blessings:{today}"
            if cap and await self.bot.db.counter_get(f"guild:{guild.id}", cap_key) >= cap:
                return
            await self.bot.db.cooldown_set(key, until)
            await self.bot.db.counter_add(f"guild:{guild.id}", cap_key, 1)

            line, match = self.bot.content.game_line(game, s.guild(guild.id, "tone"))
            name = discord.utils.escape_markdown(member.display_name)
            e = embed(None, f"🎮 **{name}** právě hraje **{discord.utils.escape_markdown(game)}**.\n{line}", season_color())
            if match.genre:
                e.set_footer(text=f"{match.genre.label} · ✝️ Ježíš Bot · požehnání vypneš v /soukromi")
            else:
                e.set_footer(text="✝️ Ježíš Bot · požehnání vypneš v /soukromi")
            await channel.send(embed=e)
        except discord.HTTPException as ex:
            log.warning("Požehnání ke hře na %s selhalo: %s", guild.name, ex)
        finally:
            self._inflight.discard(flight)

    # ── měření hodin ──
    @tasks.loop(minutes=TRACK_MINUTES)
    async def track(self) -> None:
        players: Dict[int, Tuple[str, Set[int]]] = {}
        for guild in self.bot.guilds:
            for m in guild.members:
                if m.bot or m.status == discord.Status.offline:
                    continue
                game = playing_activity(m)
                if not game or not self.bot.settings.user(m.id, "tracking"):
                    continue
                entry = players.setdefault(m.id, (game, set()))
                entry[1].add(guild.id)
        if not players:
            return
        delta = TRACK_MINUTES / 60
        stamp = dt.datetime.now().isoformat(timespec="seconds")

        def _write(conn) -> None:
            for uid, (game, gids) in players.items():
                conn.execute(
                    "INSERT INTO game_hours(user_id, game, hours, last_played) VALUES(?,?,?,?) "
                    "ON CONFLICT(user_id, game) DO UPDATE SET hours = hours + excluded.hours, last_played = excluded.last_played",
                    (uid, game, delta, stamp),
                )
                conn.execute(
                    "INSERT INTO weekly_hours(user_id, hours) VALUES(?, ?) "
                    "ON CONFLICT(user_id) DO UPDATE SET hours = hours + excluded.hours",
                    (uid, delta),
                )
                for gid in gids:
                    for key in ("hours_total", "weekly_hours"):
                        conn.execute(
                            "INSERT INTO counters(scope, key, value) VALUES(?, ?, ?) "
                            "ON CONFLICT(scope, key) DO UPDATE SET value = value + excluded.value",
                            (f"guild:{gid}", key, delta),
                        )
            for key in ("hours_total", "weekly_hours"):
                conn.execute(
                    "INSERT INTO counters(scope, key, value) VALUES('global', ?, ?) "
                    "ON CONFLICT(scope, key) DO UPDATE SET value = value + excluded.value",
                    (key, delta * len(players)),
                )

        try:
            await self.bot.db.transaction(_write)
        except Exception:
            log.exception("Zápis odehraných hodin selhal")

    @track.before_loop
    async def _before_track(self) -> None:
        await self.bot.wait_until_ready()

    # ── XP za poslech hudby ve voice ──
    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState) -> None:
        if member.bot or after.channel is None or before.channel == after.channel:
            return
        vc = member.guild.voice_client
        if vc is not None and vc.channel == after.channel and (vc.is_playing() or vc.is_paused()):  # type: ignore[union-attr]
            await self.bot.award_xp(member.id, "voice", guild=member.guild)

    # ── status bota ──
    @tasks.loop(minutes=10)
    async def rotate_status(self) -> None:
        options = list(STATUSES)
        season = calendar.season_for()
        if season.key != "ordinary":
            options.append(f"{season.emoji} {season.name}")
        feast = calendar.feast_for()
        if feast:
            options = [f"{feast.emoji} {feast.name}"] + options
        text = options[self._status_i % len(options)] if not feast else options[0]
        self._status_i += 1
        try:
            await self.bot.change_presence(activity=discord.CustomActivity(name=text))
        except Exception:
            log.debug("Změna statusu selhala", exc_info=True)

    @rotate_status.before_loop
    async def _before_status(self) -> None:
        await self.bot.wait_until_ready()
        self._status_i = random.randrange(len(STATUSES))


async def setup(bot: JesusBot) -> None:
    await bot.add_cog(Presence(bot))
