"""Hry: požehnání při spuštění hry a měření odehraných hodin.

Proti v2:
- požehnání nejvýš 1× denně na hráče (režim „daily“), denní limit na server, noční klid,
  zapíná a nastavuje ho jen správce v /nastaveni (členové ho od 22. 12. 2026 nevypínají),
- hodiny se zapisují jednou za 5 minut jedním malým zápisem (v2 přepisovala celý JSON),
- žádné role za hraní: v2 je sama vytvářela a rozdávala (Gamer, No Lifer…), v3 role
  nevytváří ani nepřiděluje. Existující role z v2 na serverech zůstanou, bot na ně nesahá.
"""

from __future__ import annotations

import datetime as dt
import logging
import random
import re
import sqlite3
import time
from typing import TYPE_CHECKING, Dict, List, Optional, Set, Tuple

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
    "🧠 /biblicquiz – biblický kvíz",
    "🎲 /minihra – biblické minihry",
    "👥 /squadup – parta na hraní",
    "🎁 /freegames – hry zdarma",
    "❓ /help – co umím",
]


# Medal (nahrávání klipů) přepisuje stav na „Left 4 Dead 2 with Medal“ – bez úpravy by to byla
# nová hra: druhé požehnání a hodiny zvlášť.
MEDAL_SUFFIX = re.compile(r"\s+with\s+medal(?:\.tv)?\s*$", re.IGNORECASE)
NOT_GAMES = {"medal", "medal.tv"}  # samotný nahrávač není hra


def clean_game_name(name: str) -> Optional[str]:
    """„Left 4 Dead 2 with Medal“ → „Left 4 Dead 2“. Samotný Medal → None."""
    base = MEDAL_SUFFIX.sub("", name.strip()).strip()
    if not base or base.casefold() in NOT_GAMES:
        return None
    return base[:200]


def playing_games(member: discord.Member) -> List[str]:
    """Všechno, co člen právě hraje, každá hra jednou, naposled spuštěná první.

    Aktivit „hraje“ může být víc naráz (hra + VS Code, Blender, druhá hra…), proto se nesmí
    brát jen první z nich – nově spuštěná hra by se za ní schovala. U stejné hry má vlastní
    detekce Discordu přednost před stavem z Medalu („ROBLOX“ × „Roblox with Medal“).
    """
    found: Dict[str, Tuple[float, bool, int, str]] = {}  # normalize(hra) → (start, z Medalu, pořadí, název)
    for i, a in enumerate(member.activities):
        if a.type != discord.ActivityType.playing or not getattr(a, "name", None):
            continue
        raw = str(a.name)
        game = clean_game_name(raw)
        if game is None:
            continue
        start = getattr(a, "start", None)
        entry = (start.timestamp() if isinstance(start, dt.datetime) else 0.0, bool(MEDAL_SUFFIX.search(raw)), i, game)
        key = normalize(game)
        old = found.get(key)
        if old is None:
            found[key] = entry
        else:  # stejná hra dvakrát (Discord + Medal): název od Discordu, start ten pozdější
            name_from = old if not old[1] or entry[1] else entry
            found[key] = (max(old[0], entry[0]), name_from[1], min(old[2], entry[2]), name_from[3])
    return [e[3] for e in sorted(found.values(), key=lambda e: (-e[0], e[2]))]


def playing_activity(member: discord.Member) -> Optional[str]:
    """Hra, které se počítají hodiny: naposled spuštěná (viz playing_games)."""
    games = playing_games(member)
    return games[0] if games else None


def same_game(a: Optional[str], b: Optional[str]) -> bool:
    """„ROBLOX“ od Discordu a „Roblox“ od Medalu je stejná hra."""
    return bool(a) and bool(b) and normalize(a) == normalize(b)


def started_game(before: discord.Member, after: discord.Member) -> Optional[str]:
    """Hra, kterou člen právě spustil (v `after` je, v `before` nebyla), jinak None."""
    was = playing_games(before)
    for game in playing_games(after):
        if not any(same_game(game, old) for old in was):
            return game
    return None


def merge_medal_names(conn: sqlite3.Connection) -> int:
    """Sloučí už zapsané „X with Medal“ do „X“ (hodiny i dnešní hraní). Vrátí počet sloučených řádků.

    Když člen už má „X“ s jinou velikostí písmen (ROBLOX × Roblox), přičte se k tomu.
    Volá se v transakci (Database.transaction).
    """
    rows = conn.execute("SELECT user_id, game, hours, last_played FROM game_hours").fetchall()
    existing: Dict[Tuple[int, str], str] = {}
    for r in rows:
        if not MEDAL_SUFFIX.search(r["game"]):
            existing.setdefault((r["user_id"], r["game"].casefold()), r["game"])
    merged = 0
    for r in rows:
        target = clean_game_name(r["game"]) if MEDAL_SUFFIX.search(r["game"]) else None
        if target is None:
            continue
        target = existing.setdefault((r["user_id"], target.casefold()), target)
        conn.execute(
            "INSERT INTO game_hours(user_id, game, hours, last_played) VALUES(?,?,?,?) "
            "ON CONFLICT(user_id, game) DO UPDATE SET hours = hours + excluded.hours, "
            "last_played = CASE WHEN excluded.last_played > COALESCE(last_played, '') "
            "THEN excluded.last_played ELSE last_played END",
            (r["user_id"], target, r["hours"], r["last_played"]),
        )
        conn.execute("DELETE FROM game_hours WHERE user_id = ? AND game = ?", (r["user_id"], r["game"]))
        merged += 1
    for r in conn.execute("SELECT guild_id, user_id, game, day FROM daily_games").fetchall():
        target = clean_game_name(r["game"]) if MEDAL_SUFFIX.search(r["game"]) else None
        if target is None:
            continue
        conn.execute(
            "INSERT OR IGNORE INTO daily_games(guild_id, user_id, game, day) VALUES(?,?,?,?)",
            (r["guild_id"], r["user_id"], target, r["day"]),
        )
        conn.execute(
            "DELETE FROM daily_games WHERE guild_id = ? AND user_id = ? AND game = ? AND day = ?",
            (r["guild_id"], r["user_id"], r["game"], r["day"]),
        )
        merged += 1
    return merged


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
        await self._merge_medal()
        self.track.start()
        self.rotate_status.start()

    async def _merge_medal(self) -> None:
        """Úklid po Medalu: jen když v databázi „… with Medal“ je, a se zálohou předem."""
        db = self.bot.db
        try:
            found = await db.fetchval(
                "SELECT 1 FROM game_hours WHERE game LIKE '% with medal%' "
                "UNION ALL SELECT 1 FROM daily_games WHERE game LIKE '% with medal%' LIMIT 1"
            )
            if not found:
                return
            if db.backup_dir is not None:
                await db.backup("pre-medal")
            merged = await db.transaction(merge_medal_names)
            log.info("Medal: sloučeno %d záznamů „… with Medal“ do názvů her", merged)
        except Exception:
            log.exception("Sloučení názvů her s Medalem selhalo – data zůstala beze změny")

    async def cog_unload(self) -> None:
        self.track.cancel()
        self.rotate_status.cancel()

    # ── požehnání při spuštění hry ──
    @commands.Cog.listener()
    async def on_presence_update(self, before: discord.Member, after: discord.Member) -> None:
        if after.bot or after.guild is None:
            return
        game = started_game(before, after)
        if not game:
            return
        try:
            await self._on_game_start(after, game)
        except Exception:
            log.exception("Zpracování spuštění hry selhalo (%s, %s)", after.id, game)

    async def _on_game_start(self, member: discord.Member, game: str) -> None:
        guild = member.guild
        s = self.bot.settings
        today = calendar.today().isoformat()
        # hraní se počítá všem (rozhodnutí 22. 12. 2026 – v /soukromi už nejde vypnout)
        await self.bot.db.execute(
            "INSERT OR IGNORE INTO daily_games(guild_id, user_id, game, day) VALUES(?,?,?,?)",
            (guild.id, member.id, game, today),
        )

        mode = s.guild(guild.id, "blessings.mode")
        if mode in ("off", "digest"):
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

            line, match = self.bot.content.game_line(game, s.guild(guild.id, "tone"))
            name = discord.utils.escape_markdown(member.display_name)
            e = embed(None, f"🎮 **{name}** právě hraje **{discord.utils.escape_markdown(game)}**.\n{line}", season_color())
            if match.genre:
                e.set_footer(text=f"{match.genre.label} · ✝️ Ježíš Bot")
            else:
                e.set_footer(text="✝️ Ježíš Bot")
            await channel.send(embed=e)
            # „už požehnáno“ až po odeslání: když Discord zprávu nepřijme, příště se to zkusí znovu
            await self.bot.db.cooldown_set(key, until)
            await self.bot.db.counter_add(f"guild:{guild.id}", cap_key, 1)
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
                if not game:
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
