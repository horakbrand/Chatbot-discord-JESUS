"""Konfigurace z prostředí (.env). Jediná povinná hodnota je DISCORD_TOKEN."""

from __future__ import annotations

import os
import pathlib
from dataclasses import dataclass, field
from typing import List, Optional

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def _env_bool(name: str, default: bool) -> bool:
    raw = _env(name)
    if not raw:
        return default
    return raw.lower() in ("1", "true", "yes", "ano", "on")


def _env_int_list(name: str) -> List[int]:
    out: List[int] = []
    for part in _env(name).replace(";", ",").split(","):
        part = part.strip()
        if part.isdigit():
            out.append(int(part))
    return out


@dataclass
class Config:
    token: str
    data_dir: pathlib.Path
    legacy_data_file: pathlib.Path
    timezone: str = "Europe/Prague"
    log_level: str = "INFO"
    log_file: bool = False
    owner_ids: List[int] = field(default_factory=list)

    # yt-dlp / YouTube
    ytdlp_player_clients: List[str] = field(default_factory=list)
    ytdlp_cookies_file: str = ""
    ytdlp_js_runtime: str = ""
    max_playlist_tracks: int = 100

    # Aktualizace
    auto_update_ytdlp: bool = True
    bot_update_mode: str = "notify"  # off | notify | auto
    update_branch: str = ""  # prázdné = aktuální větev repa

    @property
    def state_dir(self) -> pathlib.Path:
        return self.data_dir / "state"

    @property
    def backup_dir(self) -> pathlib.Path:
        return self.data_dir / "backups"

    @property
    def db_path(self) -> pathlib.Path:
        return self.data_dir / "jesusbot.db"

    @property
    def log_dir(self) -> pathlib.Path:
        return self.data_dir / "logs"

    def ensure_dirs(self) -> None:
        for d in (self.data_dir, self.state_dir, self.backup_dir):
            d.mkdir(parents=True, exist_ok=True)
        if self.log_file:
            self.log_dir.mkdir(parents=True, exist_ok=True)


def _resolve(path: str, default: pathlib.Path) -> pathlib.Path:
    if not path:
        return default
    p = pathlib.Path(path).expanduser()
    return p if p.is_absolute() else (PROJECT_ROOT / p)


def load_config(env_file: Optional[pathlib.Path] = None) -> Config:
    """Načte .env (z kořene projektu) a vrátí Config. Token se nevaliduje tady."""
    try:
        from dotenv import load_dotenv

        load_dotenv(env_file or PROJECT_ROOT / ".env")
    except ImportError:  # python-dotenv je v requirements, ale ať start nespadne
        pass

    mode = _env("BOT_UPDATE_MODE", "notify").lower()
    if mode not in ("off", "notify", "auto"):
        mode = "notify"

    try:
        max_pl = int(_env("MAX_PLAYLIST_TRACKS", "100"))
    except ValueError:
        max_pl = 100

    return Config(
        token=_env("DISCORD_TOKEN"),
        data_dir=_resolve(_env("DATA_DIR"), PROJECT_ROOT / "storage"),
        legacy_data_file=_resolve(_env("LEGACY_DATA_FILE"), PROJECT_ROOT / "bot_data.json"),
        timezone=_env("TIMEZONE", "Europe/Prague") or "Europe/Prague",
        log_level=(_env("LOG_LEVEL", "INFO") or "INFO").upper(),
        log_file=_env_bool("LOG_FILE", False),
        owner_ids=_env_int_list("OWNER_IDS"),
        ytdlp_player_clients=[c.strip() for c in _env("YTDLP_PLAYER_CLIENTS").split(",") if c.strip()],
        ytdlp_cookies_file=_env("YTDLP_COOKIES_FILE"),
        ytdlp_js_runtime=_env("YTDLP_JS_RUNTIME"),
        max_playlist_tracks=max(1, min(max_pl, 500)),
        auto_update_ytdlp=_env_bool("AUTO_UPDATE_YTDLP", True),
        bot_update_mode=mode,
        update_branch=_env("UPDATE_BRANCH"),
    )
