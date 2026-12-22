#!/usr/bin/env python3
"""Export dat z v3 (SQLite) zpět do formátu bot_data.json z v2.8.3.

Pro případ, že by ses po vyzkoušení v3 chtěl vrátit na v2 a nepřijít o XP, série
a odehrané hodiny nasbírané mezitím.

    python tools/export_v2.py             → uloží export do storage/export/ (nic nepřepisuje)
    python tools/export_v2.py --replace   → přepíše bot_data.json (starý si nejdřív zazálohuje)

Databázi jen čte, bot může klidně běžet. Před `--replace` ale bota zastav,
ať se v2 spustí až s hotovým souborem.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import shutil
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from jesusbot.core import legacy  # noqa: E402
from jesusbot.core.config import load_config  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--replace", action="store_true", help="přepsat bot_data.json (se zálohou původního)")
    ap.add_argument("--out", type=pathlib.Path, help="vlastní cesta výstupního souboru")
    args = ap.parse_args(argv)

    cfg = load_config()
    if not cfg.db_path.is_file():
        print(f"❌ Databáze {cfg.db_path} neexistuje – v3 ještě neběžel, není co exportovat.")
        return 1

    # jen pro čtení – export nesmí nic změnit ani spustit migrace
    conn = sqlite3.connect(f"file:{cfg.db_path.as_posix()}?mode=ro", uri=True)
    try:
        data = legacy.export_v2(conn)
    finally:
        conn.close()

    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    if args.replace:
        target = cfg.legacy_data_file
        if target.exists():
            keep = target.with_name(f"{target.name}.pred-exportem-{stamp}")
            shutil.copy2(target, keep)
            print(f"💾 Původní {target.name} zazálohován jako {keep.name}")
    else:
        target = args.out or (cfg.data_dir / "export" / f"bot_data-v2-{stamp}.json")
    target.parent.mkdir(parents=True, exist_ok=True)

    tmp = target.with_name(target.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    json.loads(tmp.read_text(encoding="utf-8"))  # ověření, že jde načíst
    tmp.replace(target)

    print(
        f"✅ Exportováno do {target}: {len(data['user_xp'])} uživatelů, "
        f"{sum(len(v['games']) for v in data['game_activity'].values())} záznamů her."
    )
    if not args.replace:
        print("   Pro návrat na v2: zastav bota a spusť znovu s --replace (nebo soubor přejmenuj na bot_data.json).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
