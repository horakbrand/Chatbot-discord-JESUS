"""Hudba z YouTube – přehrávač s frontou pro každý server.

Opravy proti v2:
- rozbité video frontu nezastaví – přeskočí se a hraje se dál (#2),
- duplicity se počítají přímo z fronty, takže po /leave nic „nezamrzne“ (#8),
- jedna živá zpráva s ovládáním místo nové zprávy ke každé skladbě,
- opus z YouTube se jen kopíruje (žádné překódování → výrazně nižší zátěž Raspberry Pi),
- vlastní opakované připojení k voice (náhrada za nefunkční patch z v2 pro chybu 4006),
- po restartu bota (aktualizace) se fronta obnoví.
"""

from __future__ import annotations

import asyncio
import json
import logging
import random
import time
from collections import deque
from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING, Deque, Dict, List, Optional

import discord
from discord import app_commands
from discord.ext import commands

from ..core.ui import Colors, embed, error_embed, fmt_duration, ok_embed, plural, progress_bar, respond, truncate
from ..services.ytdlp import (
    ErrorKind,
    StreamInfo,
    YtdlpService,
    classify_error,
    friendly_error,
    is_playlist_url,
    is_url,
)

if TYPE_CHECKING:
    from ..core.bot import JesusBot

log = logging.getLogger(__name__)

IDLE_TIMEOUT = 180  # s bez další skladby → odpojit
ALONE_TIMEOUT = 60  # s sám ve voice → odpojit
RESUME_MAX_AGE = 15 * 60  # obnovit frontu jen po krátkém restartu
PREFETCH_MAX_AGE = 300  # stream URL z /play použít rovnou, pokud je čerstvá
MAX_QUEUE = 500
MAX_FAILS_IN_ROW = 3
LOOP_LABELS = {"off": "vypnuto", "track": "🔂 skladba", "queue": "🔁 fronta"}


@dataclass
class Track:
    url: str
    title: str
    duration: Optional[int] = None
    requester_id: int = 0
    thumbnail: Optional[str] = None

    def __post_init__(self) -> None:
        self._prefetched: Optional[StreamInfo] = None
        self._prefetched_at = 0.0

    def prefetch(self, info: StreamInfo) -> None:
        self._prefetched, self._prefetched_at = info, time.monotonic()

    def take_prefetched(self) -> Optional[StreamInfo]:
        info, self._prefetched = self._prefetched, None
        if info and time.monotonic() - self._prefetched_at < PREFETCH_MAX_AGE:
            return info
        return None

    @property
    def link(self) -> str:
        return f"[{truncate(self.title, 80)}]({self.url})" if is_url(self.url) else truncate(self.title, 80)


# ──────────────────────────────────────────────────────────────────────────────
#  Přehrávač jednoho serveru
# ──────────────────────────────────────────────────────────────────────────────
class GuildPlayer:
    def __init__(self, cog: Music, guild: discord.Guild, text_channel_id: int) -> None:
        self.cog = cog
        self.bot = cog.bot
        self.guild_id = guild.id
        self.text_channel_id = text_channel_id
        self.queue: Deque[Track] = deque()
        self.current: Optional[Track] = None
        self.current_info: Optional[StreamInfo] = None
        self.loop_mode = "off"
        self.panel: Optional[discord.Message] = None
        self.failures = 0
        self.closing = False
        self._started_at = 0.0
        self._paused_at: Optional[float] = None
        self._paused_total = 0.0
        self._skipped = False
        self._wakeup = asyncio.Event()
        self._track_done = asyncio.Event()
        self._alone_task: Optional[asyncio.Task] = None
        self.task = asyncio.create_task(self._run(), name=f"music-player-{guild.id}")

    # ── vlastnosti ──
    @property
    def guild(self) -> Optional[discord.Guild]:
        return self.bot.get_guild(self.guild_id)

    @property
    def vc(self) -> Optional[discord.VoiceClient]:
        g = self.guild
        return g.voice_client if g else None  # type: ignore[return-value]

    @property
    def text_channel(self) -> Optional[discord.abc.Messageable]:
        g = self.guild
        ch = g.get_channel(self.text_channel_id) if g else None
        return ch if isinstance(ch, (discord.TextChannel, discord.VoiceChannel, discord.Thread)) else None

    @property
    def position(self) -> float:
        if not self.current:
            return 0.0
        now = self._paused_at or time.monotonic()
        return max(0.0, now - self._started_at - self._paused_total)

    @property
    def is_paused(self) -> bool:
        vc = self.vc
        return bool(vc and vc.is_paused())

    def urls(self) -> set:
        s = {t.url for t in self.queue}
        if self.current:
            s.add(self.current.url)
        return s

    # ── fronta ──
    def add(self, tracks: List[Track]) -> int:
        free = MAX_QUEUE - len(self.queue)
        added = tracks[: max(0, free)]
        self.queue.extend(added)
        self._wakeup.set()
        return len(added)

    async def _next_track(self) -> Optional[Track]:
        loop = asyncio.get_running_loop()
        deadline = loop.time() + IDLE_TIMEOUT
        while not self.queue:
            self._wakeup.clear()
            remaining = deadline - loop.time()
            if remaining <= 0:
                return None
            try:
                await asyncio.wait_for(self._wakeup.wait(), remaining)
            except asyncio.TimeoutError:
                return None
        return self.queue.popleft()

    async def _run(self) -> None:
        try:
            while not self.closing:
                track = await self._next_track()
                if track is None:
                    log.info("Hudba: %s – nic ve frontě %ds, odpojuji", self.guild_id, IDLE_TIMEOUT)
                    asyncio.create_task(self.cog.destroy(self.guild_id, reason="idle"))
                    return
                if not await self._play(track):
                    return
        except asyncio.CancelledError:
            pass
        except Exception:
            log.exception("Přehrávač %s spadl", self.guild_id)
            asyncio.create_task(self.cog.destroy(self.guild_id, reason="error"))

    async def _play(self, track: Track) -> bool:
        """Přehraje jednu skladbu. Vrací False, když má přehrávač skončit."""
        vc = self.vc
        if vc is None or not vc.is_connected():
            self.queue.appendleft(track)
            log.warning("Hudba: %s – voice není připojený, ukončuji přehrávač", self.guild_id)
            asyncio.create_task(self.cog.destroy(self.guild_id, reason="disconnected"))
            return False

        try:
            info = track.take_prefetched() or await self.cog.yt.extract(track.url)
        except Exception as e:
            await self._on_failure(track, e)
            return True
        if not is_url(track.url) or track.title in ("", "Načítám…"):
            track.url, track.title = info.webpage_url, info.title
        track.duration = track.duration or info.duration
        track.thumbnail = track.thumbnail or info.thumbnail

        try:
            source = discord.FFmpegOpusAudio(
                info.stream_url,
                before_options=YtdlpService.ffmpeg_before_options(info),
                options="-vn",
                codec="copy" if info.is_opus else None,
                bitrate=YtdlpService.bitrate(),
            )
        except Exception as e:  # typicky chybí ffmpeg
            await self._on_failure(track, e)
            return True

        loop = asyncio.get_running_loop()
        errors: List[Optional[Exception]] = []

        def _after(err: Optional[Exception]) -> None:
            errors.append(err)
            loop.call_soon_threadsafe(self._track_done.set)

        self._track_done.clear()
        self._skipped = False
        try:
            vc.play(source, after=_after)
        except discord.ClientException as e:
            await self._on_failure(track, e)
            return True

        self.current, self.current_info = track, info
        self._started_at, self._paused_at, self._paused_total = time.monotonic(), None, 0.0
        await self.update_panel(new_track=True)
        await self.bot.bump(self.guild_id, "songs_total")
        await self.bot.bump(self.guild_id, "weekly_songs")

        await self._track_done.wait()
        elapsed = time.monotonic() - self._started_at
        err = errors[0] if errors else None
        if self.closing:
            return False
        # Stream, který skončí hned po startu, je skoro vždy zablokovaný (HTTP 403) – ne konec písničky.
        quick_fail = not self._skipped and elapsed < 4 and (info.duration or 60) > 15
        if err is not None or quick_fail:
            await self._on_failure(track, err or RuntimeError("HTTP Error 403: stream skončil hned po startu"))
        else:
            self.failures = 0
            self.cog.note_success()
        if not self._skipped:
            if self.loop_mode == "track":
                self.queue.appendleft(track)
            elif self.loop_mode == "queue":
                self.queue.append(track)
        self.current, self.current_info = None, None
        return True

    async def _on_failure(self, track: Track, error: BaseException) -> None:
        kind = classify_error(error)
        self.failures += 1
        self.current, self.current_info = None, None
        log.warning("Hudba: %s – „%s“ selhalo (%s): %s", self.guild_id, track.title, kind, error)
        ch = self.text_channel
        if ch is not None:
            try:
                await ch.send(
                    embed=embed(None, f"⚠️ Přeskakuji **{truncate(track.title, 80)}** – {friendly_error(error)}.",
                                Colors.WARN, footer=None),
                    delete_after=45,
                )
            except discord.HTTPException:
                pass
        if kind in (ErrorKind.YOUTUBE, ErrorKind.SETUP):
            await self.cog.on_platform_failure(self, kind, error)
        if self.failures >= MAX_FAILS_IN_ROW and kind != ErrorKind.VIDEO:
            if ch is not None:
                try:
                    await ch.send(embed=embed(
                        "⏸️ Přehrávání zastaveno",
                        f"{MAX_FAILS_IN_ROW} skladby po sobě selhaly ({friendly_error(error)}). "
                        "Fronta zůstává uložená – zkus to za chvíli znovu přes `/play`.",
                        Colors.WARN,
                    ))
                except discord.HTTPException:
                    pass
            self.failures = 0
            self._wakeup.clear()
            # počkej, až někdo přidá skladbu nebo dá /skip – nespamuj chybami pořád dokola
            held = list(self.queue)
            self.queue.clear()
            self.cog.held_queues[self.guild_id] = held

    # ── ovládání ──
    def skip(self) -> bool:
        vc = self.vc
        if vc and (vc.is_playing() or vc.is_paused()):
            self._skipped = True
            vc.stop()
            return True
        return False

    def pause(self) -> bool:
        vc = self.vc
        if vc and vc.is_playing():
            vc.pause()
            self._paused_at = time.monotonic()
            return True
        return False

    def resume(self) -> bool:
        vc = self.vc
        if vc and vc.is_paused():
            vc.resume()
            if self._paused_at:
                self._paused_total += time.monotonic() - self._paused_at
            self._paused_at = None
            return True
        return False

    def shuffle(self) -> bool:
        if len(self.queue) < 2:
            return False
        items = list(self.queue)
        random.shuffle(items)
        self.queue = deque(items)
        return True

    def cycle_loop(self) -> str:
        order = ["off", "track", "queue"]
        self.loop_mode = order[(order.index(self.loop_mode) + 1) % len(order)]
        return self.loop_mode

    # ── panel ──
    def panel_embed(self) -> discord.Embed:
        t = self.current
        if t is None:
            e = embed("🎵 Hudba", "Nic se nehraje.", Colors.MUSIC)
            return e
        state = "⏸️ Pozastaveno" if self.is_paused else "▶️ Právě hraje"
        e = embed(state, f"**{t.link}**", Colors.MUSIC)
        dur = t.duration or (self.current_info.duration if self.current_info else None)
        if dur:
            e.description += f"\n`{fmt_duration(self.position)}` {progress_bar(self.position / dur, 14)} `{fmt_duration(dur)}`"
        info = self.current_info
        if info and info.uploader:
            e.add_field(name="Kanál", value=truncate(info.uploader, 60))
        if t.requester_id:
            e.add_field(name="Přidal(a)", value=f"<@{t.requester_id}>")
        if self.queue:
            nxt = self.queue[0]
            total = sum(x.duration or 0 for x in self.queue)
            e.add_field(
                name=f"Další ({plural(len(self.queue), 'skladba', 'skladby', 'skladeb')}, ~{fmt_duration(total)})",
                value=truncate(nxt.title, 90),
                inline=False,
            )
        if self.loop_mode != "off":
            e.add_field(name="Opakování", value=LOOP_LABELS[self.loop_mode])
        if t.thumbnail:
            e.set_thumbnail(url=t.thumbnail)
        return e

    async def update_panel(self, new_track: bool = False) -> None:
        ch = self.text_channel
        if ch is None or not self.bot.can_send(ch):  # type: ignore[arg-type]
            return
        view = self.cog.panel_view
        e = self.panel_embed()
        try:
            # Panel upravujeme na místě, jen když je poslední zprávou v kanálu – jinak by ho
            # nikdo neviděl. Starý panel se pak smaže, takže na serveru je vždy jen jeden.
            if self.panel and (not new_track or getattr(ch, "last_message_id", None) == self.panel.id):
                await self.panel.edit(embed=e, view=view)
                return
            old, self.panel = self.panel, await ch.send(embed=e, view=view)
            if old:
                await _safe_delete(old)
        except discord.NotFound:
            self.panel = None
        except discord.HTTPException as ex:
            log.debug("Panel hudby nejde aktualizovat: %s", ex)

    # ── ukončení ──
    async def close(self, disconnect: bool = True) -> None:
        self.closing = True
        if self._alone_task:
            self._alone_task.cancel()
        if self.task is not asyncio.current_task():
            self.task.cancel()
        vc = self.vc
        if vc:
            try:
                if vc.is_playing() or vc.is_paused():
                    vc.stop()
                if disconnect:
                    await vc.disconnect(force=True)
            except Exception:
                log.debug("Odpojení voice selhalo", exc_info=True)
        if self.panel:
            await _safe_delete(self.panel)
            self.panel = None

    def snapshot(self) -> Optional[dict]:
        vc = self.vc
        tracks = ([self.current] if self.current else []) + list(self.queue)
        if not tracks or vc is None or vc.channel is None:
            return None
        return {
            "voice_channel_id": vc.channel.id,
            "text_channel_id": self.text_channel_id,
            "queue": [asdict(t) for t in tracks[:MAX_QUEUE]],
            "loop": self.loop_mode,
        }


async def _safe_delete(msg: discord.Message) -> None:
    try:
        await msg.delete()
    except discord.HTTPException:
        pass


# ──────────────────────────────────────────────────────────────────────────────
#  Trvalý panel s tlačítky (funguje i po restartu bota)
# ──────────────────────────────────────────────────────────────────────────────
class MusicPanel(discord.ui.View):
    def __init__(self, cog: Music) -> None:
        super().__init__(timeout=None)
        self.cog = cog

    async def _player(self, interaction: discord.Interaction) -> Optional[GuildPlayer]:
        player = self.cog.players.get(interaction.guild_id or 0)
        if player is None or player.current is None:
            await respond(interaction, embed=error_embed("Nic se nehraje."), ephemeral=True)
            return None
        problem = self.cog.listener_problem(interaction)
        if problem:
            await respond(interaction, embed=error_embed(problem), ephemeral=True)
            return None
        return player

    async def _refresh(self, interaction: discord.Interaction, player: GuildPlayer) -> None:
        try:
            await interaction.response.edit_message(embed=player.panel_embed(), view=self)
        except discord.HTTPException:
            pass

    @discord.ui.button(emoji="⏯️", style=discord.ButtonStyle.secondary, custom_id="jesus:music:toggle")
    async def toggle(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        player = await self._player(interaction)
        if player:
            if not player.resume():
                player.pause()
            await self._refresh(interaction, player)

    @discord.ui.button(emoji="⏭️", style=discord.ButtonStyle.secondary, custom_id="jesus:music:skip")
    async def skip(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        player = await self._player(interaction)
        if player:
            player.skip()
            await interaction.response.defer()

    @discord.ui.button(emoji="⏹️", style=discord.ButtonStyle.secondary, custom_id="jesus:music:stop")
    async def stop(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        player = await self._player(interaction)
        if player:
            await interaction.response.defer()
            await self.cog.destroy(player.guild_id, reason="stop")
            ch = interaction.channel
            if ch is not None:
                try:
                    await ch.send(f"⏹️ {interaction.user.mention} zastavil(a) hudbu.", delete_after=30)  # type: ignore[union-attr]
                except discord.HTTPException:
                    pass

    @discord.ui.button(emoji="🔀", style=discord.ButtonStyle.secondary, custom_id="jesus:music:shuffle")
    async def shuffle(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        player = await self._player(interaction)
        if player:
            if player.shuffle():
                await self._refresh(interaction, player)
            else:
                await respond(interaction, embed=error_embed("K zamíchání fronty potřebuješ alespoň dvě skladby."), ephemeral=True)

    @discord.ui.button(emoji="🔁", style=discord.ButtonStyle.secondary, custom_id="jesus:music:loop")
    async def loop(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        player = await self._player(interaction)
        if player:
            player.cycle_loop()
            await self._refresh(interaction, player)


class QueuePages(discord.ui.View):
    PER_PAGE = 10

    def __init__(self, player: GuildPlayer) -> None:
        super().__init__(timeout=180)
        self.player = player
        self.page = 0

    @property
    def pages(self) -> int:
        return max(1, -(-len(self.player.queue) // self.PER_PAGE))

    def render(self) -> discord.Embed:
        p = self.player
        lines = []
        if p.current:
            lines.append(f"**▶️ {p.current.link}** `{fmt_duration(p.current.duration)}`\n")
        items = list(p.queue)
        start = self.page * self.PER_PAGE
        for i, t in enumerate(items[start : start + self.PER_PAGE], start + 1):
            lines.append(f"`{i:>3}.` {t.link} `{fmt_duration(t.duration)}`")
        if not items:
            lines.append("*Fronta je prázdná.*")
        total = sum(t.duration or 0 for t in items)
        e = embed("🎶 Fronta", "\n".join(lines), Colors.MUSIC)
        e.set_footer(text=f"Strana {self.page + 1}/{self.pages} · {plural(len(items), 'skladba', 'skladby', 'skladeb')} · ~{fmt_duration(total)}")
        self.prev.disabled = self.page == 0
        self.next.disabled = self.page >= self.pages - 1
        return e

    @discord.ui.button(emoji="◀️", style=discord.ButtonStyle.secondary)
    async def prev(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        self.page = max(0, self.page - 1)
        await interaction.response.edit_message(embed=self.render(), view=self)

    @discord.ui.button(emoji="▶️", style=discord.ButtonStyle.secondary)
    async def next(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        self.page = min(self.pages - 1, self.page + 1)
        await interaction.response.edit_message(embed=self.render(), view=self)


# ──────────────────────────────────────────────────────────────────────────────
#  Cog
# ──────────────────────────────────────────────────────────────────────────────
class Music(commands.Cog):
    def __init__(self, bot: JesusBot) -> None:
        self.bot = bot
        self.yt = YtdlpService(bot.config)
        self.players: Dict[int, GuildPlayer] = {}
        self.held_queues: Dict[int, List[Track]] = {}
        self.panel_view = MusicPanel(self)
        self._platform_alert_at = 0.0
        bot.ytdlp = self.yt  # type: ignore[attr-defined]  – pro /diag a updater

    async def cog_load(self) -> None:
        self.bot.add_view(self.panel_view)

    async def cog_unload(self) -> None:
        """Při vypnutí/restartu uloží fronty, aby po startu mohla hudba pokračovat."""
        snapshots = []
        for gid, player in list(self.players.items()):
            snap = player.snapshot()
            if snap:
                snapshots.append((gid, snap))
        if snapshots:
            now = time.time()
            await self.bot.db.executemany(
                "INSERT OR REPLACE INTO music_resume(guild_id, voice_channel_id, text_channel_id, queue, saved_at) "
                "VALUES(?,?,?,?,?)",
                [(gid, s["voice_channel_id"], s["text_channel_id"], json.dumps(s, ensure_ascii=False), now) for gid, s in snapshots],
            )
            log.info("Hudba: uloženo %d front pro obnovení po restartu", len(snapshots))
        for gid in list(self.players):
            await self.destroy(gid, reason="shutdown")

    # ── pomocníci ──
    def note_success(self) -> None:
        self._platform_alert_at = 0.0

    async def on_platform_failure(self, player: GuildPlayer, kind: str, error: BaseException) -> None:
        """YouTube/ffmpeg selhává. Samoopravu yt-dlp řeší cogs/maintenance.py (událost níž)."""
        self.bot.dispatch("jesus_ytdlp_failure", player.guild_id, kind, error)
        now = time.time()
        if now - self._platform_alert_at < 6 * 3600:
            return
        self._platform_alert_at = now
        st = self.yt.status()
        desc = (
            f"**Chyba:** `{truncate(str(error), 300)}`\n"
            f"**yt-dlp:** {st['yt_dlp']} · **JS runtime:** {st['js_runtime'] or '❌ chybí'}"
            f"{'' if st['js_ok'] else ' (potřeba ' + st['js_requirement'] + ')'} · "
            f"**FFmpeg:** {'✅' if st['ffmpeg'] else '❌ chybí'}\n\n"
            + ("Bot zkusí yt-dlp aktualizovat sám (`AUTO_UPDATE_YTDLP`), výsledek pošle sem. "
               if self.bot.config.auto_update_ytdlp else "Automatická aktualizace yt-dlp je vypnutá (`AUTO_UPDATE_YTDLP=false`). ")
            + "Ručně: tlačítko v `/diag`."
        )
        await self.bot.notify_admins("🎵 Přehrávání z YouTube selhává", desc, color=Colors.WARN)

    def listener_problem(self, interaction: discord.Interaction) -> Optional[str]:
        """Ovládat hudbu smí jen ten, kdo je ve stejném voice kanálu (nebo admin)."""
        member = interaction.user
        guild = interaction.guild
        if not isinstance(member, discord.Member) or guild is None:
            return "Tento příkaz funguje pouze na serveru."
        vc = guild.voice_client
        if vc is None or vc.channel is None:
            return None
        if member.guild_permissions.manage_guild:
            return None
        if not member.voice or member.voice.channel != vc.channel:
            return f"Pro ovládání hudby se ke mně připoj do kanálu {vc.channel.mention}."  # type: ignore[union-attr]
        return None

    async def connect(self, channel: discord.VoiceChannel | discord.StageChannel) -> discord.VoiceClient:
        """Připojení s opakováním – Pi občas dostane 4006/timeout při prvním pokusu."""
        guild = channel.guild
        last: Optional[BaseException] = None
        for attempt in range(3):
            vc = guild.voice_client
            if vc is not None and vc.is_connected():
                if vc.channel != channel:
                    await vc.move_to(channel)  # type: ignore[union-attr]
                return vc  # type: ignore[return-value]
            try:
                return await channel.connect(timeout=20, reconnect=True, self_deaf=True)
            except discord.ClientException:
                vc = guild.voice_client
                if vc is not None:
                    return vc  # type: ignore[return-value]
            except Exception as e:  # asyncio.TimeoutError, ConnectionClosed(4006), OSError…
                last = e
                log.warning("Připojení k voice %s selhalo (pokus %d/3): %s", channel.id, attempt + 1, e)
                stale = guild.voice_client
                if stale is not None:
                    try:
                        await stale.disconnect(force=True)
                    except Exception:
                        pass
                await asyncio.sleep(1.5 * (attempt + 1))
        raise last or RuntimeError("Nepodařilo se připojit k hlasovému kanálu")

    def get_or_create(self, guild: discord.Guild, text_channel_id: int) -> GuildPlayer:
        player = self.players.get(guild.id)
        if player is None or player.closing:
            player = GuildPlayer(self, guild, text_channel_id)
            self.players[guild.id] = player
        return player

    def restore_held(self, player: GuildPlayer) -> int:
        """Vrátí do fronty skladby odložené po opakovaných chybách."""
        held = self.held_queues.pop(player.guild_id, None)
        if not held:
            return 0
        known = player.urls()
        return player.add([t for t in held if t.url not in known])

    async def destroy(self, guild_id: int, reason: str = "") -> None:
        player = self.players.pop(guild_id, None)
        if player is None:
            guild = self.bot.get_guild(guild_id)
            if guild and guild.voice_client:
                await guild.voice_client.disconnect(force=True)
            return
        log.info("Hudba: ukončuji přehrávač %s (%s)", guild_id, reason)
        await player.close(disconnect=True)

    # ── příkazy ──
    async def _enqueue(self, interaction: discord.Interaction, query: str) -> None:
        guild = interaction.guild
        member = interaction.user
        if guild is None or not isinstance(member, discord.Member):
            await respond(interaction, embed=error_embed("Hudba funguje jen na serveru."), ephemeral=True)
            return
        if not member.voice or member.voice.channel is None:
            await respond(interaction, embed=error_embed("Nejdřív se připoj do hlasového kanálu."), ephemeral=True)
            return
        vc = guild.voice_client
        if vc is not None and vc.channel != member.voice.channel and (vc.is_playing() or vc.is_paused()):  # type: ignore[union-attr]
            await respond(interaction, embed=error_embed(f"Už hraju v {vc.channel.mention}."), ephemeral=True)  # type: ignore[union-attr]
            return
        query = query.strip()
        if not query:
            await respond(interaction, embed=error_embed("Napiš odkaz nebo název skladby."), ephemeral=True)
            return

        await interaction.response.defer(thinking=True)
        try:
            await self.connect(member.voice.channel)  # type: ignore[arg-type]
        except Exception as e:
            log.warning("Voice připojení selhalo: %s", e)
            await respond(interaction, embed=error_embed("Nepodařilo se připojit do hlasového kanálu. Zkus to prosím znovu."))
            return
        channel_id = interaction.channel_id or 0
        player = self.get_or_create(guild, channel_id)
        player.text_channel_id = channel_id

        if is_playlist_url(query):
            try:
                title, entries = await self.yt.playlist(query)
            except Exception as e:
                await respond(interaction, embed=error_embed(f"Playlist se nepodařilo načíst – {friendly_error(e)}."))
                return
            known = player.urls()
            fresh = [en for en in entries if en.url not in known]
            added = player.add([Track(en.url, en.title, en.duration, member.id) for en in fresh])
            skipped = len(entries) - len(fresh)
            msg = f"📜 Z playlistu **{truncate(title, 80)}** přidáno {plural(added, 'skladba', 'skladby', 'skladeb')}."
            if skipped:
                msg += f" Přeskočené duplicitní skladby: {skipped}."
            if len(entries) >= self.bot.config.max_playlist_tracks:
                msg += f"\n*(Limit je {self.bot.config.max_playlist_tracks} skladeb – dá se změnit v .env: MAX_PLAYLIST_TRACKS.)*"
            await respond(interaction, embed=embed(None, msg, Colors.MUSIC, footer=None))
        else:
            try:
                info = await self.yt.extract(query)
            except Exception as e:
                await respond(interaction, embed=error_embed(f"Tuto skladbu se nepodařilo přehrát – {friendly_error(e)}."))
                if classify_error(e) in (ErrorKind.YOUTUBE, ErrorKind.SETUP):
                    await self.on_platform_failure(player, classify_error(e), e)
                return
            if info.webpage_url in {t.url for t in player.queue}:
                await respond(interaction, embed=error_embed(f"**{truncate(info.title, 80)}** už ve frontě je."))
                return
            track = Track(info.webpage_url, info.title, info.duration, member.id, info.thumbnail)
            track.prefetch(info)
            if player.add([track]) == 0:
                await respond(interaction, embed=error_embed(f"Fronta je plná ({MAX_QUEUE} skladeb)."))
                return
            if player.current is None and len(player.queue) <= 1:
                await respond(interaction, embed=embed(None, f"▶️ Pouštím **{track.link}**", Colors.MUSIC, footer=None))
            else:
                await respond(interaction, embed=embed(
                    None, f"➕ Pozice ve frontě: {len(player.queue)} – **{track.link}** `{fmt_duration(track.duration)}`",
                    Colors.MUSIC, footer=None,
                ))
        restored = self.restore_held(player)
        if restored:
            await respond(interaction, f"♻️ Vrátil jsem do fronty i {plural(restored, 'odloženou skladbu', 'odložené skladby', 'odložených skladeb')}.", ephemeral=True)
        await self.bot.award_xp(member.id, "music", guild=guild)

    @app_commands.command(name="play", description="Přehraj hudbu z YouTube podle odkazu nebo názvu, včetně playlistů")
    @app_commands.describe(dotaz="Odkaz na video či playlist, případně název skladby")
    @app_commands.guild_only()
    async def play(self, interaction: discord.Interaction, dotaz: str) -> None:
        await self._enqueue(interaction, dotaz)

    @app_commands.command(name="yt", description="Přidej skladbu z YouTube do fronty (stejné jako /play)")
    @app_commands.describe(url="Odkaz na YouTube nebo název skladby")
    @app_commands.guild_only()
    async def yt_cmd(self, interaction: discord.Interaction, url: str) -> None:
        await self._enqueue(interaction, url)

    async def _control(self, interaction: discord.Interaction) -> Optional[GuildPlayer]:
        player = self.players.get(interaction.guild_id or 0)
        if player is None or (player.current is None and not player.queue):
            await respond(interaction, embed=error_embed("Nic se nehraje."), ephemeral=True)
            return None
        problem = self.listener_problem(interaction)
        if problem:
            await respond(interaction, embed=error_embed(problem), ephemeral=True)
            return None
        return player

    @app_commands.command(name="skip", description="Přeskoč aktuální skladbu")
    @app_commands.guild_only()
    async def skip(self, interaction: discord.Interaction) -> None:
        player = await self._control(interaction)
        if player is None:
            return
        title = player.current.title if player.current else None
        if player.skip():
            await respond(interaction, f"⏭️ {interaction.user.mention} přeskočil(a) **{truncate(title or '', 80)}**")
            await self.bot.award_xp(interaction.user.id, "music", guild=interaction.guild)
        else:
            await respond(interaction, embed=error_embed("Teď se nic nepřehrává."), ephemeral=True)

    @app_commands.command(name="pause", description="Pozastav přehrávání")
    @app_commands.guild_only()
    async def pause(self, interaction: discord.Interaction) -> None:
        player = await self._control(interaction)
        if player is None:
            return
        if player.pause():
            await respond(interaction, "⏸️ Pozastaveno. Pokračuj přes `/resume`.")
            await player.update_panel()
        else:
            await respond(interaction, embed=error_embed("Není co pozastavit."), ephemeral=True)

    @app_commands.command(name="resume", description="Pokračuj v přehrávání")
    @app_commands.guild_only()
    async def resume(self, interaction: discord.Interaction) -> None:
        player = await self._control(interaction)
        if player is None:
            return
        if player.resume():
            await respond(interaction, "▶️ Pokračuji v přehrávání.")
            await player.update_panel()
        else:
            await respond(interaction, embed=error_embed("Přehrávání není pozastavené."), ephemeral=True)

    @app_commands.command(name="stop", description="Zastav přehrávání, vyprázdni frontu a odpoj bota")
    @app_commands.guild_only()
    async def stop(self, interaction: discord.Interaction) -> None:
        player = await self._control(interaction)
        if player is None:
            return
        await self.destroy(player.guild_id, reason="stop")
        self.held_queues.pop(player.guild_id, None)
        await respond(interaction, "⏹️ Zastaveno, fronta je prázdná.")

    @app_commands.command(name="leave", description="Odpoj bota z hlasového kanálu")
    @app_commands.guild_only()
    async def leave(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if guild is None or guild.voice_client is None:
            await respond(interaction, embed=error_embed("Nejsem připojený k hlasovému kanálu."), ephemeral=True)
            return
        problem = self.listener_problem(interaction)
        if problem:
            await respond(interaction, embed=error_embed(problem), ephemeral=True)
            return
        await self.destroy(guild.id, reason="leave")
        self.held_queues.pop(guild.id, None)
        await respond(interaction, "👋 Odpojuji se. Zase někdy!")

    @app_commands.command(name="np", description="Co právě hraje")
    @app_commands.guild_only()
    async def np(self, interaction: discord.Interaction) -> None:
        player = self.players.get(interaction.guild_id or 0)
        if player is None or player.current is None:
            await respond(interaction, embed=error_embed("Nic se nehraje."), ephemeral=True)
            return
        await respond(interaction, embed=player.panel_embed(), ephemeral=True)

    @app_commands.command(name="queue", description="Zobraz frontu skladeb")
    @app_commands.guild_only()
    async def queue(self, interaction: discord.Interaction) -> None:
        player = self.players.get(interaction.guild_id or 0)
        if player is None or (player.current is None and not player.queue):
            await respond(interaction, embed=error_embed("Fronta je prázdná."), ephemeral=True)
            return
        view = QueuePages(player)
        await respond(interaction, embed=view.render(), view=view, ephemeral=True)

    @app_commands.command(name="shuffle", description="Zamíchej frontu")
    @app_commands.guild_only()
    async def shuffle(self, interaction: discord.Interaction) -> None:
        player = await self._control(interaction)
        if player is None:
            return
        if player.shuffle():
            await respond(interaction, f"🔀 Zamícháno ({plural(len(player.queue), 'skladba', 'skladby', 'skladeb')}).")
            await player.update_panel()
        else:
            await respond(interaction, embed=error_embed("K zamíchání fronty potřebuješ alespoň dvě skladby."), ephemeral=True)

    @app_commands.command(name="remove", description="Odeber skladbu z fronty")
    @app_commands.describe(pozice="Číslo skladby ve frontě (viz /queue)")
    @app_commands.guild_only()
    async def remove(self, interaction: discord.Interaction, pozice: app_commands.Range[int, 1, MAX_QUEUE]) -> None:
        player = await self._control(interaction)
        if player is None:
            return
        if pozice > len(player.queue):
            await respond(interaction, embed=error_embed(f"Taková pozice ve frontě není. Počet skladeb: {len(player.queue)}."), ephemeral=True)
            return
        items = list(player.queue)
        removed = items.pop(pozice - 1)
        player.queue = deque(items)
        await respond(interaction, f"🗑️ Odebráno: **{truncate(removed.title, 80)}**")

    @app_commands.command(name="loop", description="Opakování: vypnuto / skladba / celá fronta")
    @app_commands.describe(rezim="Co opakovat")
    @app_commands.choices(rezim=[
        app_commands.Choice(name="Vypnout", value="off"),
        app_commands.Choice(name="🔂 Aktuální skladbu", value="track"),
        app_commands.Choice(name="🔁 Celou frontu", value="queue"),
    ])
    @app_commands.guild_only()
    async def loop(self, interaction: discord.Interaction, rezim: app_commands.Choice[str]) -> None:
        player = await self._control(interaction)
        if player is None:
            return
        player.loop_mode = rezim.value
        await respond(interaction, f"Opakování: **{LOOP_LABELS[rezim.value]}**")
        await player.update_panel()

    @app_commands.command(name="voicetest", description="Otestuj zvuk – bot přehraje třísekundový tón")
    @app_commands.guild_only()
    async def voicetest(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        member = interaction.user
        if guild is None or not isinstance(member, discord.Member):
            return
        if not YtdlpService.has_ffmpeg():
            await respond(interaction, embed=error_embed("Na serveru chybí FFmpeg (`sudo apt install ffmpeg`)."), ephemeral=True)
            return
        player = self.players.get(guild.id)
        if player and player.current:
            await respond(interaction, embed=error_embed("Teď hraje hudba – test by ji přerušil."), ephemeral=True)
            return
        if not member.voice or member.voice.channel is None:
            await respond(interaction, embed=error_embed("Připoj se do hlasového kanálu."), ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        t0 = time.monotonic()
        try:
            vc = await self.connect(member.voice.channel)  # type: ignore[arg-type]
        except Exception as e:
            await respond(interaction, embed=error_embed(f"Připojení selhalo: {truncate(str(e), 150)}"), ephemeral=True)
            return
        connect_ms = (time.monotonic() - t0) * 1000
        try:
            source = discord.FFmpegOpusAudio("sine=frequency=440:sample_rate=48000:duration=3", before_options="-f lavfi")
            vc.play(source)
            await asyncio.sleep(3.5)
        except Exception as e:
            await respond(interaction, embed=error_embed(f"Testovací tón se nepodařilo přehrát: {truncate(str(e), 150)}"), ephemeral=True)
            return
        latency = getattr(vc, "latency", float("nan")) * 1000
        await respond(
            interaction,
            embed=ok_embed(f"Zvuk funguje. Připojení {connect_ms:.0f} ms, odezva hlasového připojení {latency:.0f} ms."),
            ephemeral=True,
        )
        if guild.id not in self.players:
            await vc.disconnect(force=True)

    # ── události ──
    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState) -> None:
        guild = member.guild
        if self.bot.user and member.id == self.bot.user.id:
            if after.channel is None and guild.id in self.players:
                # bota někdo odpojil/vyhodil → uklidit bez dalšího odpojování
                player = self.players.pop(guild.id)
                await player.close(disconnect=False)
            return
        vc = guild.voice_client
        player = self.players.get(guild.id)
        if vc is None or vc.channel is None or player is None:
            return
        humans = [m for m in vc.channel.members if not m.bot]  # type: ignore[union-attr]
        if not humans:
            if player._alone_task is None or player._alone_task.done():
                player._alone_task = asyncio.create_task(self._leave_if_alone(guild.id))
        elif player._alone_task and not player._alone_task.done():
            player._alone_task.cancel()

    async def _leave_if_alone(self, guild_id: int) -> None:
        await asyncio.sleep(ALONE_TIMEOUT)
        guild = self.bot.get_guild(guild_id)
        vc = guild.voice_client if guild else None
        if vc and vc.channel and not [m for m in vc.channel.members if not m.bot]:  # type: ignore[union-attr]
            log.info("Hudba: %s – ve voice nikdo není, odpojuji", guild_id)
            await self.destroy(guild_id, reason="alone")

    @commands.Cog.listener()
    async def on_jesus_ready(self) -> None:
        """Obnoví fronty uložené před restartem."""
        rows = await self.bot.db.fetchall("SELECT guild_id, queue, saved_at FROM music_resume")
        if not rows:
            return
        await self.bot.db.execute("DELETE FROM music_resume")
        for row in rows:
            if time.time() - float(row["saved_at"]) > RESUME_MAX_AGE:
                continue
            try:
                await self._resume(row["guild_id"], json.loads(row["queue"]))
            except Exception:
                log.exception("Obnovení hudby na %s selhalo", row["guild_id"])

    async def _resume(self, guild_id: int, snap: dict) -> None:
        guild = self.bot.get_guild(guild_id)
        if guild is None:
            return
        channel = guild.get_channel(int(snap["voice_channel_id"]))
        if not isinstance(channel, (discord.VoiceChannel, discord.StageChannel)):
            return
        if not [m for m in channel.members if not m.bot]:
            return  # nikdo neposlouchá – nevnucujeme se
        await self.connect(channel)
        player = self.get_or_create(guild, int(snap["text_channel_id"]))
        player.loop_mode = snap.get("loop", "off")
        tracks = [Track(**t) for t in snap.get("queue", []) if isinstance(t, dict) and t.get("url")]
        player.add(tracks)
        ch = player.text_channel
        if ch is not None:
            try:
                await ch.send(
                    embed=embed(None, f"🔄 Jsem zpátky a pokračuji v přehrávání ({plural(len(tracks), 'skladba', 'skladby', 'skladeb')}).",
                                Colors.MUSIC, footer=None),
                    delete_after=60,
                )
            except discord.HTTPException:
                pass
        log.info("Hudba: obnovena fronta na %s (%d skladeb)", guild.name, len(tracks))


async def setup(bot: JesusBot) -> None:
    await bot.add_cog(Music(bot))
