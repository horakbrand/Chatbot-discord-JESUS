"""Spuštění bota: načte .env, nastaví logování, spustí bota a případně ho restartuje.

Restart (po aktualizaci yt-dlp apod.) proběhne nahrazením procesu (os.execv), takže
systemd ani nepozná, že se něco dělo – a běží pořád pod stejným PID.
"""

from __future__ import annotations

import logging
import os
import subprocess
import sys

log = logging.getLogger("jesusbot.launcher")

MIN_PYTHON = (3, 9)
RECOMMENDED_PYTHON = (3, 11)


def _restart() -> None:
    args = [sys.executable] + sys.argv
    log.info("🔄 Restartuji proces: %s", " ".join(args))
    logging.shutdown()
    if os.name == "posix":
        os.execv(sys.executable, args)
    # Windows: execv neumí nahradit proces čistě → spusť nový a skonči
    subprocess.Popen(args, close_fds=True)
    sys.exit(0)


def main() -> int:
    if sys.version_info < MIN_PYTHON:
        print(f"❌ Ježíš Bot potřebuje Python {'.'.join(map(str, MIN_PYTHON))}+ (máš {sys.version.split()[0]}).")
        return 1

    from .core.config import load_config
    from .core.logs import setup_logging

    config = load_config()
    setup_logging(config)

    from . import CODENAME, __version__

    log.info("✝️ Ježíš Bot v%s „%s“ – startuji (Python %s)", __version__, CODENAME, sys.version.split()[0])
    if sys.version_info < RECOMMENDED_PYTHON:
        log.warning(
            "⚠️ Python %s: nové verze yt-dlp potřebují Python 3.11+. Hudba může přestat fungovat, "
            "dokud nepřejdeš na novější systém (Raspberry Pi OS Bookworm má 3.11).",
            sys.version.split()[0],
        )
    if not config.token or config.token.startswith("your_"):
        log.error("❌ Chybí DISCORD_TOKEN – zkopíruj .env.example na .env a vlož token bota.")
        return 2

    import discord

    from .content import ContentError
    from .core import bootguard
    from .core.bot import JesusBot
    from .core.legacy import LegacyImportError

    bootguard.mark_start(config.state_dir)

    try:
        bot = JesusBot(config)
    except ContentError as e:
        log.error("❌ %s", e)
        bootguard.mark_stopped(config.state_dir)
        return 3

    try:
        bot.run(config.token, log_handler=None)
    except discord.LoginFailure:
        log.error("❌ Discord odmítl token – zkontroluj DISCORD_TOKEN v .env.")
        bootguard.mark_stopped(config.state_dir)
        return 2
    except discord.PrivilegedIntentsRequired:
        log.error(
            "❌ Bot potřebuje zapnuté intenty SERVER MEMBERS a PRESENCE v Discord Developer Portalu "
            "(Bot → Privileged Gateway Intents)."
        )
        bootguard.mark_stopped(config.state_dir)
        return 2
    except LegacyImportError as e:
        log.error("❌ Převod starých dat selhal – bot se raději nespustí, aby nic nepoškodil: %s", e)
        log.error("   Původní bot_data.json zůstal beze změny. Pošli prosím tuhle chybu správci.")
        bootguard.mark_stopped(config.state_dir)
        return 4
    except Exception as e:  # neočekávaný pád – zapíše se, po dalším naběhnutí ho bot nahlásí správci
        bootguard.mark_crash(config.state_dir, f"{type(e).__name__}: {e}")
        raise
    bootguard.mark_stopped(config.state_dir)

    if bot.restart_reason:
        _restart()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
