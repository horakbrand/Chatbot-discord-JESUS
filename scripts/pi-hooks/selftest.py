#!/usr/bin/env python3
"""Kontrola nové verze před nasazením na Pi (volá ji hook pre-receive).

Spustí start bota bez Discordu nad KOPIÍ skutečných dat z živé instalace:
načte obsah, převede bot_data.json / zmigruje databázi a načte všechny moduly
(stejně jako tests/test_bot.py). Na živá data ani na Discord nesahá.

Použití: python selftest.py <složka s novým kódem> <složka živé instalace>
Exit 0 = v pořádku, cokoli jiného = nenasazovat.
"""

from __future__ import annotations

import asyncio
import logging
import pathlib
import shutil
import sqlite3
import sys
import tempfile


def _live_paths(live: pathlib.Path):
    """Kde má živá instalace data (výchozí cesty, případně přebité v jejím .env)."""
    env = {}
    try:
        from dotenv import dotenv_values

        env = dotenv_values(live / ".env")
    except ImportError:
        pass

    def resolve(key: str, default: pathlib.Path) -> pathlib.Path:
        raw = (env.get(key) or "").strip()
        if not raw:
            return default
        p = pathlib.Path(raw).expanduser()
        return p if p.is_absolute() else live / p

    return resolve("DATA_DIR", live / "storage"), resolve("LEGACY_DATA_FILE", live / "bot_data.json")


def _copy_live_data(live: pathlib.Path, data_dir: pathlib.Path, legacy: pathlib.Path) -> None:
    live_data, live_legacy = _live_paths(live)
    for src in (live_legacy, live_legacy.with_name(live_legacy.stem + "_backup" + live_legacy.suffix)):
        if src.exists():
            shutil.copy2(src, legacy.with_name(src.name.replace(live_legacy.stem, legacy.stem, 1)))

    data_dir.mkdir(parents=True, exist_ok=True)
    db = live_data / "jesusbot.db"
    if db.exists():
        # backup API = konzistentní kopie i za běhu bota (WAL); živou DB jen čte
        src = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        dst = sqlite3.connect(str(data_dir / "jesusbot.db"))
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
    if (live_data / "content").is_dir():
        shutil.copytree(live_data / "content", data_dir / "content")


async def _run(code: pathlib.Path, live: pathlib.Path) -> int:
    sys.path.insert(0, str(code))
    from jesusbot import CODENAME, __version__
    from jesusbot.content import ContentError
    from jesusbot.core.bot import JesusBot
    from jesusbot.core.config import Config
    from jesusbot.core.legacy import LegacyImportError

    print(f"🔎 Kontrola v{__version__} „{CODENAME}“ nad kopií dat z {live}")
    with tempfile.TemporaryDirectory(prefix="jesusbot-selftest-") as tmp:
        tmp_path = pathlib.Path(tmp)
        cfg = Config(token="selftest", data_dir=tmp_path / "storage", legacy_data_file=tmp_path / "bot_data.json")
        _copy_live_data(live, cfg.data_dir, cfg.legacy_data_file)

        try:
            bot = JesusBot(cfg)
        except ContentError as e:
            print(f"❌ Obsah: {e}")
            return 3

        async def no_sync() -> None:  # bez Discordu
            return None

        bot._sync_commands = no_sync  # type: ignore[method-assign]
        try:
            await bot._async_setup_hook()
            await bot.setup_hook()
            loaded = len(bot.extensions)  # close() moduly zase odpojí
            commands = len(bot.tree.get_commands())
        except LegacyImportError as e:
            print(f"❌ Převod dat z v2 by selhal: {e}")
            return 4
        except Exception as e:
            print(f"❌ Start bota selhal: {type(e).__name__}: {e}")
            return 5
        finally:
            await bot.close()

        if bot.failed_extensions:
            for ext, err in bot.failed_extensions.items():
                print(f"❌ Modul {ext}: {err}")
            return 6

        if bot.legacy_report is not None:
            print(f"✅ Převod dat z v2 projde: {bot.legacy_report.summary()}")
        print(f"✅ Kontrola prošla: {loaded} modulů, {commands} příkazů")
    return 0


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    logging.basicConfig(level=logging.WARNING, format="   %(levelname)s %(name)s: %(message)s")
    code, live = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
    return asyncio.run(_run(code, live))


if __name__ == "__main__":
    raise SystemExit(main())
