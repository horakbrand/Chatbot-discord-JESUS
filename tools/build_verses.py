#!/usr/bin/env python3
"""Sestaví jesusbot/content/verses.json z PŘESNÉHO znění Bible kralické (1613, volné dílo).

Verše se nepíšou ručně (v2 jich měla část nepřesných/vymyšlených) – sem se zapíše jen
odkaz a téma, text se vytáhne ze zdroje.

Použití:
    curl -o bkr.json https://api.getbible.net/v2/bkr.json
    python tools/build_verses.py bkr.json

Přidání verše = přidej řádek do REFS níže a spusť skript znovu.
Formát: "<zkratka> <kapitola>:<verš>[-<verš>]"  +  témata oddělená čárkou.
"""

from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "jesusbot" / "content" / "verses.json"

# zkratka → (číslo knihy, zobrazované jméno)
BOOKS = {
    "Gn": (1, "Genesis"), "Ex": (2, "Exodus"), "Lv": (3, "Leviticus"), "Nu": (4, "Numeri"),
    "Dt": (5, "Deuteronomium"), "Joz": (6, "Jozue"), "Sd": (7, "Soudců"), "Rt": (8, "Rút"),
    "1S": (9, "1. Samuelova"), "2S": (10, "2. Samuelova"), "1Kr": (11, "1. Královská"),
    "2Kr": (12, "2. Královská"), "1Pa": (13, "1. Paralipomenon"), "2Pa": (14, "2. Paralipomenon"),
    "Ezd": (15, "Ezdráš"), "Neh": (16, "Nehemjáš"), "Est": (17, "Ester"), "Jb": (18, "Jób"),
    "Ž": (19, "Žalm"), "Př": (20, "Přísloví"), "Kaz": (21, "Kazatel"), "Pís": (22, "Píseň písní"),
    "Iz": (23, "Izajáš"), "Jr": (24, "Jeremjáš"), "Pl": (25, "Pláč"), "Ez": (26, "Ezechiel"),
    "Da": (27, "Daniel"), "Oz": (28, "Ozeáš"), "Jl": (29, "Jóel"), "Am": (30, "Ámos"),
    "Abd": (31, "Abdijáš"), "Jon": (32, "Jonáš"), "Mi": (33, "Micheáš"), "Na": (34, "Nahum"),
    "Abk": (35, "Abakuk"), "Sf": (36, "Sofonjáš"), "Ag": (37, "Ageus"), "Za": (38, "Zacharjáš"),
    "Mal": (39, "Malachiáš"), "Mt": (40, "Matouš"), "Mk": (41, "Marek"), "L": (42, "Lukáš"),
    "J": (43, "Jan"), "Sk": (44, "Skutky"), "Ř": (45, "Římanům"), "1K": (46, "1. Korintským"),
    "2K": (47, "2. Korintským"), "Ga": (48, "Galatským"), "Ef": (49, "Efezským"),
    "Fp": (50, "Filipským"), "Ko": (51, "Koloským"), "1Te": (52, "1. Tesalonickým"),
    "2Te": (53, "2. Tesalonickým"), "1Tm": (54, "1. Timoteovi"), "2Tm": (55, "2. Timoteovi"),
    "Tt": (56, "Titovi"), "Fm": (57, "Filemonovi"), "Žd": (58, "Židům"), "Jk": (59, "Jakubův"),
    "1P": (60, "1. Petrův"), "2P": (61, "2. Petrův"), "1J": (62, "1. Janův"), "2J": (63, "2. Janův"),
    "3J": (64, "3. Janův"), "Ju": (65, "Judův"), "Zj": (66, "Zjevení"),
}

TOPICS = {
    "laska": "❤️ Láska",
    "utecha": "🤍 Útěcha",
    "odvaha": "🦁 Odvaha",
    "nadeje": "🌅 Naděje",
    "vira": "✝️ Víra",
    "pokoj": "🕊️ Pokoj",
    "vdecnost": "🙌 Vděčnost",
    "odpusteni": "🤝 Odpuštění",
    "moudrost": "📜 Moudrost",
    "sila": "💪 Síla",
    "rano": "🌄 Ráno",
    "vecer": "🌙 Večer",
    "radost": "😊 Radost",
    "spolecenstvi": "👥 Přátelství a společenství",
    "jezis": "👑 Ježíš",
    "vanoce": "🎄 Vánoce",
    "velikonoce": "🌅 Velikonoce",
}

# (odkaz, témata)
REFS = """
1J 4:8 | laska
1J 4:16 | laska
1J 4:19 | laska
1J 3:18 | laska
J 3:16 | laska,jezis,vira
J 13:34 | laska,spolecenstvi
J 15:12 | laska,spolecenstvi
J 15:13 | laska,spolecenstvi
1K 13:4 | laska
1K 13:7 | laska
1K 13:13 | laska,vira,nadeje
1K 16:14 | laska
Ř 5:8 | laska,jezis
Ř 8:38-39 | laska,utecha
Ř 12:10 | laska,spolecenstvi
Ř 13:10 | laska
Ef 4:2 | laska,spolecenstvi
Ef 5:2 | laska
Ko 3:14 | laska
1P 4:8 | laska,odpusteni
Mt 22:37 | laska
Mt 22:39 | laska,spolecenstvi
Pís 8:7 | laska
Jr 31:3 | laska
Sf 3:17 | laska,radost
Př 10:12 | laska,odpusteni
Ř 13:8 | laska
Ž 23:1 | utecha,pokoj
Ž 23:4 | utecha,odvaha
Ž 34:18 | utecha
Ž 147:3 | utecha
Mt 5:4 | utecha
Mt 11:28 | utecha,pokoj,vecer
Mt 11:29-30 | utecha,pokoj
J 14:1 | utecha,vira
J 14:18 | utecha
J 14:27 | utecha,pokoj,vecer
J 16:33 | utecha,odvaha
2K 1:3-4 | utecha
Iz 41:10 | utecha,odvaha,sila
Iz 43:2 | utecha,odvaha
Iz 40:29 | utecha,sila
Iz 49:15 | utecha,laska
Iz 66:13 | utecha
Zj 21:4 | utecha,nadeje
Ž 55:22 | utecha
1P 5:7 | utecha
Ž 30:5 | utecha,rano
Ž 73:26 | utecha,sila
Pl 3:22-23 | utecha,rano,nadeje
Ž 121:1-2 | utecha,sila
Ž 121:7-8 | utecha,vecer
Ř 8:28 | utecha,vira
Ž 27:10 | utecha
Joz 1:9 | odvaha,sila
Dt 31:6 | odvaha
Iz 41:13 | odvaha
Ž 27:1 | odvaha,sila
Ž 27:14 | odvaha,nadeje
Ž 31:24 | odvaha,nadeje
2Tm 1:7 | odvaha,sila
1K 16:13 | odvaha,sila
Ef 6:10 | odvaha,sila
Ž 118:6 | odvaha
Ř 8:31 | odvaha,vira
Fp 4:13 | odvaha,sila
1K 15:58 | odvaha
Iz 40:31 | odvaha,sila,nadeje
Př 28:1 | odvaha
Mk 5:36 | odvaha,vira
Mt 14:27 | odvaha,jezis
Ž 46:1-2 | odvaha,sila,utecha
Ř 15:13 | nadeje,radost,pokoj
Jr 29:11 | nadeje
Ř 5:3-4 | nadeje,sila
Ř 12:12 | nadeje,radost
Žd 11:1 | nadeje,vira
Ž 42:5 | nadeje,utecha
Ž 62:5 | nadeje
Ž 130:5 | nadeje
Pl 3:24 | nadeje
1P 1:3 | nadeje,velikonoce
Př 23:18 | nadeje
Ř 8:24-25 | nadeje
Mi 7:7 | nadeje
Ž 33:22 | nadeje
Ž 39:7 | nadeje
Ž 71:5 | nadeje
Tt 2:13 | nadeje,jezis
Žd 11:6 | vira
Mk 9:23 | vira
Mk 11:24 | vira
Mt 17:20 | vira
Ř 10:17 | vira
Ef 2:8 | vira
Ga 2:20 | vira,jezis
J 11:25-26 | vira,jezis,velikonoce
J 20:29 | vira
Jk 2:17 | vira
2K 5:7 | vira
Ř 1:17 | vira
L 1:37 | vira
Mk 11:22 | vira
J 14:6 | vira,jezis
Př 3:5-6 | vira,moudrost
Ž 37:5 | vira
1J 5:4 | vira
Iz 26:3 | pokoj,vira
Fp 4:6-7 | pokoj
Ž 4:8 | pokoj,vecer
Mt 5:9 | pokoj,spolecenstvi
Ř 5:1 | pokoj,vira
Ř 12:18 | pokoj,spolecenstvi
Ko 3:15 | pokoj,vdecnost
2Te 3:16 | pokoj
Nu 6:24-26 | pokoj
Ž 29:11 | pokoj,sila
Iz 9:6 | pokoj,vanoce,jezis
Ž 46:10 | pokoj
Ž 119:165 | pokoj
Iz 32:17 | pokoj
Ga 5:22-23 | pokoj,radost,laska
Jk 3:18 | pokoj
1Te 5:18 | vdecnost
Ž 100:4 | vdecnost
Ž 107:1 | vdecnost
Ž 118:24 | vdecnost,radost,rano
Ž 136:1 | vdecnost
Ko 3:17 | vdecnost
Ef 5:20 | vdecnost
Ž 103:1-2 | vdecnost
Ž 9:1 | vdecnost
Ž 95:2 | vdecnost
Fp 4:4 | vdecnost,radost
1Te 5:16-18 | vdecnost,radost
Jk 1:17 | vdecnost
2K 9:15 | vdecnost
Ž 92:1-2 | vdecnost,rano,vecer
Ž 34:1 | vdecnost
Ž 28:7 | vdecnost,sila
Ž 30:12 | vdecnost
Žd 13:15 | vdecnost
1J 1:9 | odpusteni
Ef 4:32 | odpusteni,laska
Ko 3:13 | odpusteni
Mt 6:14 | odpusteni
Mt 18:21-22 | odpusteni
L 6:37 | odpusteni
Mk 11:25 | odpusteni
Ž 103:12 | odpusteni
Iz 1:18 | odpusteni
Iz 43:25 | odpusteni
Mi 7:18 | odpusteni
Ž 32:1 | odpusteni
Ž 51:10 | odpusteni
Ž 86:5 | odpusteni
L 23:34 | odpusteni,velikonoce,jezis
Ř 8:1 | odpusteni
2K 5:17 | odpusteni,nadeje
Ž 130:4 | odpusteni
Jk 1:5 | moudrost
Př 1:7 | moudrost
Př 4:23 | moudrost
Př 9:10 | moudrost
Př 16:3 | moudrost
Př 16:9 | moudrost
Př 15:1 | moudrost,pokoj
Př 17:17 | moudrost,spolecenstvi
Př 18:10 | moudrost,sila
Př 27:17 | moudrost,spolecenstvi
Př 19:21 | moudrost
Ž 90:12 | moudrost
Ž 119:105 | moudrost,vira
Kaz 3:1 | moudrost
Kaz 4:9-10 | moudrost,spolecenstvi
Jk 1:19 | moudrost
Mt 7:12 | moudrost,laska
Mt 7:7 | moudrost,vira
Ko 3:23 | moudrost
Ř 12:2 | moudrost
Fp 4:8 | moudrost
Mi 6:8 | moudrost
Ž 32:8 | moudrost
Př 2:6 | moudrost
Fp 4:19 | sila,vira
Ž 18:2 | sila
2K 12:9 | sila
Neh 8:10 | sila,radost
Iz 12:2 | sila,odvaha
Ex 15:2 | sila
Ž 118:14 | sila
Abk 3:19 | sila
Za 4:6 | sila
2Tm 4:7 | sila
1K 10:13 | sila
Ž 84:5 | sila
Ř 8:37 | sila,laska
Ž 5:3 | rano
Ž 59:16 | rano
Ž 90:14 | rano,radost
Ž 143:8 | rano
Iz 33:2 | rano
Mk 1:35 | rano
Iz 50:4 | rano
Mt 6:34 | rano,pokoj
Ž 19:1 | rano
Ž 113:3 | rano,vecer
Ž 139:9-10 | rano
Př 4:18 | rano
Ž 3:5 | vecer
Ž 121:3-4 | vecer
Ž 91:1-2 | vecer,utecha
Ž 91:5 | vecer
Ž 63:6 | vecer
Ž 16:7 | vecer
Ž 141:2 | vecer
Př 3:24 | vecer,pokoj
Ef 4:26 | vecer,odpusteni
Ž 139:11-12 | vecer
L 24:29 | vecer,jezis
Ž 127:2 | vecer
Ž 119:148 | vecer
Ž 16:11 | radost
J 15:11 | radost
J 16:22 | radost
Ž 126:3 | radost
Ž 30:11 | radost
Iz 12:3 | radost
Iz 61:10 | radost
Ž 100:1-2 | radost
Ž 37:4 | radost
L 2:10-11 | radost,vanoce,jezis
Jk 1:2-3 | radost,sila
1P 1:8 | radost
Př 17:22 | radost
Ž 32:11 | radost
Abk 3:17-18 | radost,vira
Př 18:24 | spolecenstvi
Př 27:9 | spolecenstvi
Kaz 4:12 | spolecenstvi
Ř 12:15 | spolecenstvi
Ga 6:2 | spolecenstvi
Žd 10:24-25 | spolecenstvi
1Te 5:11 | spolecenstvi
Ž 133:1 | spolecenstvi
Mt 18:20 | spolecenstvi
Fp 2:3-4 | spolecenstvi
1P 4:10 | spolecenstvi
Ef 4:3 | spolecenstvi,pokoj
Ko 3:16 | spolecenstvi
1K 12:26-27 | spolecenstvi
Ř 15:7 | spolecenstvi
Iz 7:14 | vanoce,jezis
Mt 1:21 | vanoce,jezis
Mt 1:23 | vanoce,jezis
L 2:7 | vanoce
L 2:14 | vanoce,pokoj
J 1:1 | jezis,vanoce
J 1:5 | jezis,nadeje
J 1:14 | jezis,vanoce
J 8:12 | jezis
J 10:11 | jezis
J 6:35 | jezis
J 15:5 | jezis,spolecenstvi
Mt 28:6 | velikonoce,jezis
Mt 28:20 | jezis,utecha
1K 15:3-4 | velikonoce,jezis
1K 15:55 | velikonoce
Ř 6:23 | velikonoce,jezis
Iz 53:5 | velikonoce,jezis
Fp 2:10-11 | jezis
Zj 22:13 | jezis
Žd 13:8 | jezis
Mk 10:45 | jezis
J 11:25 | velikonoce,jezis
Mt 2:10-11 | vanoce
"""

_REF_RE = re.compile(r"^(?P<book>\S+)\s+(?P<ch>\d+):(?P<v1>\d+)(?:-(?P<v2>\d+))?$")


def parse_refs():
    merged = {}
    order = []
    for line in REFS.strip().splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        ref, _, topics = line.partition("|")
        ref = ref.strip()
        topics = [t.strip() for t in topics.split(",") if t.strip()]
        for t in topics:
            if t not in TOPICS:
                raise SystemExit(f"Neznámé téma '{t}' u {ref}")
        if ref not in merged:
            merged[ref] = []
            order.append(ref)
        for t in topics:
            if t not in merged[ref]:
                merged[ref].append(t)
    return [(r, merged[r]) for r in order]


_SUPERSCRIPTION_WORDS = ("žalm", "davidův", "davidova", "přednímu", "píseň", "kantor", "zpěvák", "chóre",
                         "asafův", "šalomounův", "mojžíšova", "modlitba")
_HEBREW_LETTERS = {"Alef", "Bet", "Gimel", "Dalet", "He", "Vau", "Zain", "Chet", "Tet", "Jod", "Kaf",
                   "Lamed", "Mem", "Nun", "Samech", "Ajin", "Pe", "Sadé", "Kof", "Reš", "Šin", "Tau"}
_KEEP_CAPITAL = ("Ježíš", "Bůh", "Boh", "Hospodin", "Kristus", "Krist", "Pán", "Duch", "Izrael")


def clean_text(book_nr: int, chapter: int, first_verse: int, parts: list) -> str:
    """Úklid pro samostatné zobrazení: bez nadpisů žalmů, plynulé spojení veršů, bez utnutí."""
    parts = [re.sub(r"\s+", " ", p).strip() for p in parts]
    if book_nr == 19 and first_verse == 1:  # nadpis žalmu je v této edici součástí verše 1
        head, sep, rest = parts[0].partition(". ")
        if sep and rest and any(w in head.lower() for w in _SUPERSCRIPTION_WORDS):
            parts[0] = rest
    if book_nr == 19 and chapter == 119:
        first, _, rest = parts[0].partition(" ")
        if first in _HEBREW_LETTERS and rest:
            parts[0] = rest[0].upper() + rest[1:]
    if book_nr == 35 and chapter == 3:  # Abk 3,19 končí hudební poznámkou
        parts[-1] = parts[-1].split(" Přednímu zpěváku")[0]
    if book_nr == 19 and chapter == 46 and parts[0].startswith("Mluvě: "):
        parts[0] = parts[0][len("Mluvě: "):]
    text = parts[0]
    for nxt in parts[1:]:
        if not text.endswith((".", "!", "?")) and nxt and not nxt.startswith(_KEEP_CAPITAL):
            nxt = nxt[0].lower() + nxt[1:]
        text = f"{text} {nxt}"
    text = text.strip()
    if text.endswith(", řka:"):
        text = text[: -len(", řka:")] + "."
    if text and text[-1] in ",;:":
        text = text[:-1].rstrip() + "…"
    return text


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    bible = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    books = {b["nr"]: b for b in bible["books"]}

    verses = []
    for ref, topics in parse_refs():
        m = _REF_RE.match(ref)
        if not m:
            raise SystemExit(f"Neplatný odkaz: {ref}")
        abbr = m.group("book")
        if abbr not in BOOKS:
            raise SystemExit(f"Neznámá kniha: {abbr} ({ref})")
        nr, name = BOOKS[abbr]
        ch = int(m.group("ch"))
        v1 = int(m.group("v1"))
        v2 = int(m.group("v2") or v1)
        chapter = next((c for c in books[nr]["chapters"] if c["chapter"] == ch), None)
        if chapter is None:
            raise SystemExit(f"Kapitola nenalezena: {ref}")
        parts = [v["text"].strip() for v in chapter["verses"] if v1 <= v["verse"] <= v2]
        if len(parts) != v2 - v1 + 1:
            raise SystemExit(f"Verš nenalezen: {ref}")
        text = clean_text(nr, ch, v1, parts)
        display = f"{name} {ch},{v1}" + (f"–{v2}" if v2 != v1 else "")
        verses.append({"ref": display, "text": text, "topics": topics})

    payload = {
        "translation": "Bible kralická (1613)",
        "license": "Public Domain",
        "source": "https://api.getbible.net/v2/bkr.json",
        "topics": TOPICS,
        "verses": verses,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Zapsáno {len(verses)} veršů do {OUT}")


if __name__ == "__main__":
    main()
