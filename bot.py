#!/usr/bin/env python3
"""Ježíš Discord Bot – spouštěč.

Od v3 je celý bot v balíčku `jesusbot/` (cogs, služby, obsah, databáze).
Tenhle soubor zůstává kvůli kompatibilitě: systemd služba z install.sh spouští
právě `bot.py`, takže aktualizace z v2 nevyžaduje žádnou změnu konfigurace.

Spuštění:  python bot.py      (nebo: python -m jesusbot)
Původní v2 kód najdeš v gitu (větev main, tag v2.8.3).
"""

import os
import sys

# Spouštěj vždy z adresáře projektu (systemd i ruční spuštění odjinud).
ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
os.chdir(ROOT)

if __name__ == "__main__":
    from jesusbot.launcher import main

    raise SystemExit(main())
