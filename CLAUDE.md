# Ježíš Discord Bot – pokyny pro Clauda

Než začneš, přečti si **[docs/V3_PLAN.md](docs/V3_PLAN.md)**. Je tam stav přepracování na v3,
všechna rozhodnutí, architektura a co se dělá dál (sekce 0.3).

## Pravidla

- Komunikace česky, neformálně (tykání). Texty bota taky česky.
- **Necommituj a nepushuj.** Commity dělá uživatel sám; po dokončeném kroku ohlas, co je hotové,
  a navrhni commit zprávu.
- Práce na v3 jde do větve `v3-redesign`; `main` je v2.8.3.
- **Nasazování:** na počítači uživatele s připojením na Pi posílá post-commit hook kód na Pi po
  každém commitu (commit = nasazení). Na Pi není `git pull` a bot si kód sám nestahuje. Před
  prvním nasazením v3 zkontroluj hook podle sekce 4.1 plánu: musí poslat celý projekt a nesmí
  přepsat `storage/`, `.env`, `bot_data*.json` ani `.venv/`.
- Bot běží 24/7 na Raspberry Pi (32bit armhf, nejspíš Bookworm / Python 3.11). Kód musí jít na
  Pythonu 3.9+ (`from __future__ import annotations`, v příkazech `Optional[...]`, žádné `match`).
- Data uživatelů se nesmí rozbít: `bot_data.json` z v2 se nikdy nepřepisuje, změny schématu jen
  novou migrací v `jesusbot/core/db.py`, před migrací záloha.
- Bot nesmí rozdávat role kromě volitelné role pro nováčky z `/nastaveni`. Nesmí být otravný:
  limity, noční klid, ephemeral odpovědi, žádné zbytečné zmínky.
- Nastavení jen v panelech `/nastaveni` (správci) a `/soukromi` (členové), styl podle bota Šafáře.
- Nejdřív dodělat rozdělané, teprve pak další věci.

## Příkazy

```bash
pip install -r config/requirements-dev.txt
pytest -q                                            # bez sítě a tokenu
ruff check jesusbot tests tools/export_v2.py bot.py
python bot.py                                        # potřebuje .env s DISCORD_TOKEN
```

Na Windows nastav `PYTHONIOENCODING=utf-8`.
