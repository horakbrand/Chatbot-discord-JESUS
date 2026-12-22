"""Hlídání startu: pozná, že bot minule spadl (nebo nenaběhl), a po naběhnutí to nahlásí správci.

Stav je v ``storage/state/boot.json``:
- ``running`` – proces běží (nastaví launcher při startu, smaže se při čistém vypnutí),
- ``failures`` – kolikrát za sebou skončil bez čistého vypnutí,
- ``last_error`` – poslední chyba, se kterou spadl.

Čisté vypnutí = restart bota, Ctrl+C nebo `systemctl stop` (SIGTERM, viz JesusBot.setup_hook).
Výpadek proudu bez chyby se pozná jen jako `failures` bez `last_error` – ten se hlásí až od 3×.
"""

from __future__ import annotations

import json
import logging
import pathlib
import time
from typing import Any, Dict, Optional

log = logging.getLogger("jesusbot.bootguard")

FILE_NAME = "boot.json"
REPORT_SILENT_FAILURES = 3  # pády bez zapsané chyby (třeba výpadek proudu) se hlásí až od tolika


def _path(state_dir: pathlib.Path) -> pathlib.Path:
    return pathlib.Path(state_dir) / FILE_NAME


def load(state_dir: pathlib.Path) -> Dict[str, Any]:
    try:
        data = json.loads(_path(state_dir).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(state_dir: pathlib.Path, data: Dict[str, Any]) -> None:
    try:
        path = _path(state_dir)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)
    except OSError:
        log.warning("Stav startu nejde zapsat do %s", state_dir, exc_info=True)


def mark_start(state_dir: pathlib.Path) -> Dict[str, Any]:
    data = load(state_dir)
    if data.get("running"):
        data["failures"] = int(data.get("failures") or 0) + 1
    data["running"] = True
    data["started_at"] = time.time()
    _save(state_dir, data)
    return data


def mark_crash(state_dir: pathlib.Path, error: str) -> None:
    data = load(state_dir)
    data["running"] = True  # další start to započítá jako pád
    data["last_error"] = error[:500]
    data["last_error_at"] = time.time()
    _save(state_dir, data)


def mark_stopped(state_dir: pathlib.Path) -> None:
    data = load(state_dir)
    data["running"] = False
    _save(state_dir, data)


def mark_ready(state_dir: pathlib.Path) -> Optional[Dict[str, Any]]:
    """Bot naběhl. Vrátí hlášení o předchozích pádech (nebo None) a vynuluje je."""
    data = load(state_dir)
    failures = int(data.get("failures") or 0)
    report = None
    if failures and (data.get("last_error") or failures >= REPORT_SILENT_FAILURES):
        report = {"failures": failures, "last_error": data.get("last_error"), "last_error_at": data.get("last_error_at")}
    _save(state_dir, {"running": True, "failures": 0, "started_at": data.get("started_at", time.time())})
    return report
