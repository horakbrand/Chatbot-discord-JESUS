"""Logování – stdout (journald na Pi si ho vezme sám) + volitelně rotující soubor.

Posledních pár varování/chyb se drží v paměti, aby je šlo ukázat přes /admin status
bez lezení do journalctl.
"""

from __future__ import annotations

import collections
import logging
import logging.handlers
import sys
from typing import Deque, List, Optional

from .config import Config

_RECENT: Deque[str] = collections.deque(maxlen=50)


class _RecentHandler(logging.Handler):
    def emit(self, record: logging.LogRecord) -> None:  # pragma: no cover - triviální
        try:
            _RECENT.append(self.format(record))
        except Exception:
            pass


def recent_problems(limit: int = 15) -> List[str]:
    return list(_RECENT)[-limit:]


def setup_logging(config: Optional[Config] = None) -> None:
    level = getattr(logging, (config.log_level if config else "INFO"), logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(levelname)-7s [%(name)s] %(message)s", "%Y-%m-%d %H:%M:%S")

    root = logging.getLogger()
    root.setLevel(level)
    for h in list(root.handlers):
        root.removeHandler(h)

    stream = logging.StreamHandler(sys.stdout)
    stream.setFormatter(fmt)
    root.addHandler(stream)

    recent = _RecentHandler(logging.WARNING)
    recent.setFormatter(logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s", "%d.%m. %H:%M"))
    root.addHandler(recent)

    if config and config.log_file:
        config.log_dir.mkdir(parents=True, exist_ok=True)
        fh = logging.handlers.RotatingFileHandler(
            config.log_dir / "bot.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8"
        )
        fh.setFormatter(fmt)
        root.addHandler(fh)

    # discord.py je ukecaný – stačí varování (gateway reconnecty apod.)
    logging.getLogger("discord").setLevel(logging.WARNING)
    logging.getLogger("discord.gateway").setLevel(logging.WARNING)

    # Windows konzole: ať české znaky v logu nespadnou na UnicodeEncodeError
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(errors="replace")  # type: ignore[attr-defined]
        except Exception:
            pass
