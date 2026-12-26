"""yt-dlp: nastavení, detekce JS runtime a rozpoznání typu chyby.

Všechny funkce, které sahají na síť, jsou synchronní a volají se VÝHRADNĚ přes
``asyncio.to_thread`` (viz ``YtdlpService.extract`` / ``playlist``) – jinak by se
zasekl celý bot.
"""

from __future__ import annotations

import asyncio
import logging
import pathlib
import platform
import re
import shutil
import subprocess
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from ..core.config import Config

log = logging.getLogger(__name__)

try:  # yt-dlp je povinná závislost, ale bot má naběhnout i bez ní (hudba pak hlásí chybu)
    import yt_dlp
except Exception:  # pragma: no cover
    yt_dlp = None  # type: ignore[assignment]

URL_RE = re.compile(r"^https?://", re.I)
PLAYLIST_RE = re.compile(r"[?&]list=([\w-]+)")

# Minimální verze JS runtime, které aktuální yt-dlp podporuje (yt-dlp-ejs)
MIN_JS = {"node": (22, 0), "deno": (2, 3), "bun": (1, 0), "quickjs": (0, 0)}


# ──────────────────────────────────────────────────────────────────────────────
#  Chyby
# ──────────────────────────────────────────────────────────────────────────────
class ErrorKind:
    VIDEO = "video"  # problém konkrétního videa → přeskočit
    YOUTUBE = "youtube"  # YouTube něco změnil / blokuje → pomůže update yt-dlp
    NETWORK = "network"  # výpadek sítě → zkusit později
    SETUP = "setup"  # chybí ffmpeg / yt-dlp
    UNKNOWN = "unknown"


_PATTERNS: List[Tuple[str, Tuple[str, ...]]] = [
    (ErrorKind.VIDEO, (
        "video unavailable", "private video", "has been removed", "this video is not available",
        "members-only", "join this channel", "copyright", "not available in your country",
        "premieres in", "live event will begin", "confirm your age", "age-restricted", "inappropriate",
        "unsupported url", "is not a valid url", "no video results", "account associated with this video has been terminated",
        "video is no longer available", "playlist does not exist", "this playlist type is unviewable",
    )),
    (ErrorKind.YOUTUBE, (
        "sign in to confirm", "not a bot", "http error 403", "403: forbidden", "403 forbidden", "nsig",
        "signature", "requested format is not available", "unable to extract", "po token", "po_token",
        "js challenge", "n challenge", "jsc", "no supported javascript runtime", "player response",
        "stream bez zvuku", "precondition check failed", "http error 429", "too many requests",
        "failed to extract any player response", "only images are available",
        "not available on this app", "watch on the latest version of youtube",
    )),
    (ErrorKind.NETWORK, (
        "timed out", "timeout", "temporary failure in name resolution", "name or service not known",
        "connection reset", "network is unreachable", "getaddrinfo", "connection refused",
        "remote end closed connection", "ssl", "eof occurred",
    )),
]


def classify_error(error: BaseException | str) -> str:
    text = str(error).lower()
    for kind, needles in _PATTERNS:
        if any(n in text for n in needles):
            return kind
    if isinstance(error, (FileNotFoundError,)) or "ffmpeg" in text:
        return ErrorKind.SETUP
    return ErrorKind.UNKNOWN


def friendly_error(error: BaseException | str) -> str:
    """Krátké vysvětlení pro uživatele (bez stack trace)."""
    kind = classify_error(error)
    text = str(error)
    low = text.lower()
    if kind == ErrorKind.VIDEO:
        if "private" in low:
            return "video je soukromé"
        if "age" in low or "inappropriate" in low:
            return "video má věkové omezení"
        if "country" in low:
            return "video není dostupné v naší zemi"
        if "members" in low or "join this channel" in low:
            return "video je dostupné pouze členům kanálu"
        if "no video results" in low:
            return "nenašel jsem žádné odpovídající video"
        if "unsupported url" in low or "not a valid url" in low:
            return "tento odkaz nelze přehrát"
        return "video není dostupné"
    if kind == ErrorKind.YOUTUBE:
        return "YouTube zrovna blokuje přehrávání (pomáhá aktualizace yt-dlp)"
    if kind == ErrorKind.NETWORK:
        return "problém s připojením, zkus to za chvíli"
    if kind == ErrorKind.SETUP:
        return "na serveru chybí FFmpeg nebo yt-dlp"
    return (text.splitlines()[0] if text else "neznámá chyba")[:120]


# ──────────────────────────────────────────────────────────────────────────────
#  JS runtime
# ──────────────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class JsRuntime:
    name: str
    path: str
    version: Optional[Tuple[int, ...]]

    @property
    def version_str(self) -> str:
        return ".".join(map(str, self.version)) if self.version else "?"

    @property
    def ok(self) -> bool:
        need = MIN_JS.get(self.name, (0, 0))
        return self.version is None or self.version >= need

    @property
    def requirement(self) -> str:
        need = MIN_JS.get(self.name)
        return f"{self.name} ≥ {'.'.join(map(str, need))}" if need else self.name


def _runtime_version(path: str) -> Optional[Tuple[int, ...]]:
    try:
        out = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", (out.stdout or "") + (out.stderr or ""))
    return tuple(int(x) for x in m.groups() if x is not None) if m else None


def find_js_runtime(override: str = "") -> Optional[JsRuntime]:
    """Najde deno/node/bun/quickjs. Systemd služba nemá v PATH ~/.deno ani nvm, proto i známé cesty."""
    candidates: List[Tuple[str, Optional[str]]] = []
    if override:
        if ":" in override and override[1:2] != ":":  # "node:/cesta" (ne „C:\…“)
            name, _, path = override.partition(":")
            candidates.append((name.strip(), path.strip()))
        elif "/" in override or "\\" in override:
            candidates.append((pathlib.Path(override).stem or "node", override))
        else:
            candidates.append((override, shutil.which(override)))
    home = pathlib.Path.home()
    candidates += [
        ("deno", shutil.which("deno") or str(home / ".deno" / "bin" / "deno")),
        ("node", shutil.which("node")),
        ("node", "/usr/local/bin/node"),
        ("node", "/opt/nodejs/bin/node"),
        ("node", "/usr/bin/node"),
        ("bun", shutil.which("bun") or str(home / ".bun" / "bin" / "bun")),
        ("quickjs", shutil.which("qjs") or shutil.which("quickjs")),
    ]
    found: List[JsRuntime] = []
    seen = set()
    for name, path in candidates:
        if not path or path in seen or not pathlib.Path(path).is_file():
            continue
        seen.add(path)
        rt = JsRuntime(name=name, path=path, version=_runtime_version(path))
        if rt.ok:
            return rt
        found.append(rt)
    return found[0] if found else None  # zastaralý runtime je lepší než žádný (aspoň diagnóza)


# ──────────────────────────────────────────────────────────────────────────────
#  Služba
# ──────────────────────────────────────────────────────────────────────────────
@dataclass
class StreamInfo:
    title: str
    stream_url: str
    webpage_url: str
    headers: Dict[str, str]
    duration: Optional[int]
    thumbnail: Optional[str]
    uploader: Optional[str]
    acodec: Optional[str]
    asr: Optional[int]

    @property
    def is_opus(self) -> bool:
        return (self.acodec or "").startswith("opus") and self.asr in (None, 48000)


@dataclass
class PlaylistEntry:
    url: str
    title: str
    duration: Optional[int]


def is_arm() -> bool:
    return platform.machine().lower().startswith(("arm", "aarch64"))


class YtdlpService:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.js_runtime: Optional[JsRuntime] = find_js_runtime(config.ytdlp_js_runtime)
        self.last_success: Optional[float] = None
        self.last_error: Optional[str] = None
        self.last_error_kind: Optional[str] = None
        if self.js_runtime is None:
            log.warning("yt-dlp: nenalezen žádný JS runtime (Node ≥ 22 / Deno ≥ 2.3) – YouTube může selhávat.")
        elif not self.js_runtime.ok:
            log.warning(
                "yt-dlp: %s %s je zastaralý (potřeba %s) – YouTube může selhávat.",
                self.js_runtime.name, self.js_runtime.version_str, self.js_runtime.requirement,
            )
        else:
            log.info("yt-dlp: JS runtime %s %s (%s)", self.js_runtime.name, self.js_runtime.version_str, self.js_runtime.path)

    # ── info ──
    @staticmethod
    def version() -> str:
        if yt_dlp is None:
            return "nenainstalováno"
        try:
            return yt_dlp.version.__version__
        except Exception:
            return "?"

    @staticmethod
    def has_ffmpeg() -> bool:
        return shutil.which("ffmpeg") is not None

    def status(self) -> Dict[str, Any]:
        rt = self.js_runtime
        return {
            "yt_dlp": self.version(),
            "ffmpeg": self.has_ffmpeg(),
            "js_runtime": f"{rt.name} {rt.version_str}" if rt else None,
            "js_ok": bool(rt and rt.ok),
            "js_requirement": rt.requirement if rt else "node ≥ 22 nebo deno ≥ 2.3",
            "last_success": self.last_success,
            "last_error": self.last_error,
            "last_error_kind": self.last_error_kind,
        }

    # ── volby ──
    def base_opts(self) -> Dict[str, Any]:
        opts: Dict[str, Any] = {
            "format": "bestaudio[acodec=opus]/bestaudio/best",
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "noprogress": True,
            "socket_timeout": 20,
            "retries": 2,
            "source_address": "0.0.0.0",
            "default_search": "ytsearch",
            "cachedir": str(self.config.state_dir / "yt-dlp-cache"),
        }
        if self.config.ytdlp_player_clients:
            opts["extractor_args"] = {"youtube": {"player_client": list(self.config.ytdlp_player_clients)}}
        cookies = self.config.ytdlp_cookies_file
        if cookies:
            if pathlib.Path(cookies).is_file():
                opts["cookiefile"] = cookies
            else:
                log.warning("YTDLP_COOKIES_FILE=%s neexistuje – ignoruji", cookies)
        if self.js_runtime:
            # Python API chce dict {runtime: {"path": …}}, ne CLI tvar „node:/cesta“
            opts["js_runtimes"] = {self.js_runtime.name: {"path": self.js_runtime.path}}
        return opts

    # ── synchronní jádro (jen přes to_thread!) ──
    def _extract_sync(self, query: str) -> StreamInfo:
        if yt_dlp is None:
            raise RuntimeError("yt-dlp není nainstalované")
        target = query if URL_RE.match(query) else f"ytsearch1:{query}"
        with yt_dlp.YoutubeDL(self.base_opts()) as ydl:
            info = ydl.extract_info(target, download=False)
        if info and info.get("entries") is not None:
            entries = [e for e in info["entries"] if e]
            if not entries:
                raise ValueError("No video results")
            info = entries[0]
        if not info or not info.get("url"):
            raise ValueError("Unable to extract: yt-dlp nevrátil adresu streamu")
        if info.get("ext") == "mhtml" or info.get("acodec") in (None, "none") and info.get("vcodec") not in (None, "none"):
            raise ValueError("yt-dlp vrátil stream bez zvuku (stream bez zvuku) – zastaralé yt-dlp?")
        return StreamInfo(
            title=str(info.get("title") or "Neznámá skladba")[:200],
            stream_url=info["url"],
            webpage_url=info.get("webpage_url") or info.get("original_url") or query,
            headers=dict(info.get("http_headers") or {}),
            duration=int(info["duration"]) if info.get("duration") else None,
            thumbnail=info.get("thumbnail"),
            uploader=info.get("uploader") or info.get("channel"),
            acodec=info.get("acodec"),
            asr=info.get("asr"),
        )

    def _playlist_sync(self, url: str, limit: int) -> Tuple[str, List[PlaylistEntry]]:
        if yt_dlp is None:
            raise RuntimeError("yt-dlp není nainstalované")
        opts = self.base_opts()
        opts.update({"extract_flat": "in_playlist", "noplaylist": False, "playlistend": limit})
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
        out: List[PlaylistEntry] = []
        for e in (info or {}).get("entries") or []:
            if not e or not e.get("id"):
                continue
            link = e.get("url") if URL_RE.match(str(e.get("url") or "")) else f"https://www.youtube.com/watch?v={e['id']}"
            out.append(PlaylistEntry(url=link, title=str(e.get("title") or "Neznámá skladba")[:200],
                                     duration=int(e["duration"]) if e.get("duration") else None))
            if len(out) >= limit:
                break
        return str((info or {}).get("title") or "Playlist"), out

    # ── async API ──
    async def extract(self, query: str) -> StreamInfo:
        try:
            info = await asyncio.to_thread(self._extract_sync, query)
        except Exception as e:
            self._record_error(e)
            raise
        self.last_success = time.time()
        return info

    async def playlist(self, url: str, limit: Optional[int] = None) -> Tuple[str, List[PlaylistEntry]]:
        try:
            return await asyncio.to_thread(self._playlist_sync, url, limit or self.config.max_playlist_tracks)
        except Exception as e:
            self._record_error(e)
            raise

    def _record_error(self, e: BaseException) -> None:
        self.last_error = str(e).splitlines()[0][:300] if str(e) else type(e).__name__
        self.last_error_kind = classify_error(e)

    # ── FFmpeg ──
    @staticmethod
    def ffmpeg_before_options(info: StreamInfo) -> str:
        parts = ["-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5 -rw_timeout 15000000 -nostdin"]
        if info.headers:
            hdr = "".join(f"{k}: {v}\r\n" for k, v in info.headers.items())
            parts.append('-headers "' + hdr.replace('"', r"\"") + '"')
        return " ".join(parts)

    @staticmethod
    def bitrate() -> int:
        return 96 if is_arm() else 128


def is_url(text: str) -> bool:
    return bool(URL_RE.match(text.strip()))


def is_playlist_url(text: str) -> bool:
    t = text.strip()
    if not is_url(t):
        return False
    if "/playlist" in t:
        return True
    m = PLAYLIST_RE.search(t)
    # Automatické mixy YouTube (list=RD…) jsou nekonečné → hraj jen to jedno video
    return bool(m) and not m.group(1).startswith("RD")


__all__ = [
    "ErrorKind", "JsRuntime", "PlaylistEntry", "StreamInfo", "YtdlpService", "classify_error",
    "find_js_runtime", "friendly_error", "is_arm", "is_playlist_url", "is_url",
]
