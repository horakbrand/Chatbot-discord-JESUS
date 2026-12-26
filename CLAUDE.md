# Ježíš Discord Bot – pokyny pro Clauda

Přehled funkcí je v [README.md](README.md), co se změnilo v [docs/CHANGELOG.md](docs/CHANGELOG.md).
Plán přepracování na v3 (rozhodnutí, architektura) je splněný a smazaný, najdeš ho v historii:
`git show e6e3cf6:docs/V3_PLAN.md`.

## Pravidla

- Komunikace česky, neformálně (tykání). Texty bota taky česky.
- **Necommituj a nepushuj.** Commity dělá uživatel sám; po dokončeném kroku ohlas, co je hotové,
  a navrhni commit zprávu.
- v3 je od 22. 12. 2026 v `main` (tag `v3.0.0`), práce jde do `main`.
- **Nasazování:** `scripts/deploy.sh [commit]` (nebo `git deploy`) pošle commit přes `git push` do
  repa na Pi (větev `live`). Pi ho nejdřív zkontroluje nad kopií dat, pak nasadí a restartuje bota
  ([docs/INSTALL.md](docs/INSTALL.md)). Commit sám nic nenasazuje, necommitnuté změny na Pi nedojdou. Bot si kód sám
  nestahuje. Nasazení = zásah do produkce, dělej ho jen když o to uživatel požádá.
- Bot běží **jen** na Raspberry Pi, 24/7 (Bookworm, 32bit armhf na 64bit jádře, Python 3.11, Node 22
  v `/opt/discordbot/nodejs` přes `YTDLP_JS_RUNTIME` v `.env`). Na počítači se nespouští, tam jen testy. Kód musí jít na Pythonu 3.9+
  (`from __future__ import annotations`, v příkazech `Optional[...]`, žádné `match`).
- Data uživatelů se nesmí rozbít: `bot_data.json` z v2 se nikdy nepřepisuje, změny schématu jen
  novou migrací v `jesusbot/core/db.py`, před migrací záloha.
- Bot nesmí rozdávat role kromě volitelné role pro nováčky z `/nastaveni`. Nesmí být otravný:
  limity, noční klid, ephemeral odpovědi, žádné zbytečné zmínky.
- Nastavení jen v panelech `/nastaveni` (správci) a `/soukromi` (členové), styl podle bota Šafáře.
- **Novinky:** s každou změnou, kterou uvidí členové, přidej záznam na začátek `NEWS` v
  `jesusbot/news.py` (nadpis + pár odrážek, krátce a bez technických slov, `id` se už nemění).
  Bot ho po nasazení pošle sám do kanálu 📣 Novinky, nikoho neoznačí.
- Nejdřív dodělat rozdělané, teprve pak další věci.

## Příkazy

```bash
pip install -r config/requirements-dev.txt
pytest -q                                            # bez sítě a tokenu
ruff check jesusbot tests tools/export_v2.py bot.py
```

Totéž pouští CI (`.github/workflows/ci.yml`, Python 3.11 a 3.13). Na Windows nastav
`PYTHONIOENCODING=utf-8`. Vzor `.env` je `.env.example` v kořeni repa.
