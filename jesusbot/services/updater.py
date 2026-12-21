"""Samooprava yt-dlp: když YouTube přestane jít, bot si aktualizuje balíček yt-dlp přes pip.

Aktualizuje se JEN yt-dlp (YouTube se mění často), nikdy kód bota – ten se nasazuje z počítače
přes scripts/deploy.sh. Nová verze se načte až po restartu, proto se verze zjišťuje
v novém procesu Pythonu, ne z už naimportovaného modulu.
"""

from __future__ import annotations

import asyncio
import logging
import sys
from dataclasses import dataclass
from typing import Awaitable, Callable, List, Tuple

log = logging.getLogger(__name__)

PIP_TIMEOUT = 600  # s – na Pi se instalace s kompilací může vléct
VERSION_TIMEOUT = 60
VERSION_CMD = [sys.executable, "-c", "import yt_dlp.version as v; print(v.__version__)"]

Runner = Callable[[List[str], float], Awaitable[Tuple[int, str]]]


def pip_command(pre: bool) -> List[str]:
    cmd = [sys.executable, "-m", "pip", "install", "--upgrade", "--disable-pip-version-check", "--no-input"]
    if pre:
        cmd.append("--pre")  # nightly sestavení yt-dlp jsou na PyPI jako pre-release
    cmd.append("yt-dlp[default]")
    return cmd


async def run_command(cmd: List[str], timeout: float) -> Tuple[int, str]:
    """Spustí příkaz bez shellu. Vrátí (návratový kód, výstup); -1 = vypršel čas."""
    proc = await asyncio.create_subprocess_exec(
        *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
    )
    try:
        out, _ = await asyncio.wait_for(proc.communicate(), timeout)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
        return -1, f"vypršel čas ({timeout:.0f} s)"
    return proc.returncode or 0, (out or b"").decode("utf-8", errors="replace")


@dataclass(frozen=True)
class UpdateResult:
    before: str
    after: str
    channel: str  # stable | nightly
    ok: bool  # pip doběhl bez chyby
    output: str  # konec výstupu pipu (do logu a /diag)

    @property
    def changed(self) -> bool:
        return self.ok and self.after not in ("", "?") and self.after != self.before

    def summary(self) -> str:
        if self.changed:
            return f"yt-dlp {self.before} → {self.after} ({self.channel})"
        if not self.ok:
            return f"pip selhal ({self.channel}): {self.output.strip().splitlines()[-1] if self.output.strip() else '?'}"
        return f"yt-dlp {self.after} – novější verze není ({self.channel})"


class YtdlpUpdater:
    def __init__(self, runner: Runner = run_command) -> None:
        self.runner = runner

    async def installed_version(self) -> str:
        code, out = await self.runner(VERSION_CMD, VERSION_TIMEOUT)
        lines = out.strip().splitlines()
        return lines[-1].strip() if code == 0 and lines else "?"

    async def update(self, pre: bool = False) -> UpdateResult:
        before = await self.installed_version()
        log.info("yt-dlp: aktualizuji (%s), teď %s", "nightly" if pre else "stable", before)
        code, out = await self.runner(pip_command(pre), PIP_TIMEOUT)
        after = await self.installed_version()
        result = UpdateResult(before, after, "nightly" if pre else "stable", code == 0, out[-1500:])
        (log.info if result.ok else log.warning)("yt-dlp: %s", result.summary())
        return result


__all__ = ["UpdateResult", "YtdlpUpdater", "pip_command", "run_command"]
