# ✝️ Ježíš Discord Bot

![Version](https://img.shields.io/github/v/tag/horakbrand/Chatbot-discord-JESUS?sort=semver&label=version&color=blue)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Platform](https://img.shields.io/badge/platform-Raspberry%20Pi-c51a4a)
![CI](https://github.com/horakbrand/Chatbot-discord-JESUS/actions/workflows/ci.yml/badge.svg)
![License](https://img.shields.io/badge/license-Custom%20Non--Commercial-lightgrey)

Český Discord bot s křesťanskou tematikou a trochou herního sarkasmu. Přehrává hudbu z YouTube, posílá biblické verše, žehná hráčům, nabízí minihry, sleduje statistiky serveru a upozorňuje na hry zdarma. Nikoho zbytečně neoznačuje,
respektuje noční klid a nastavení máš pohromadě v jednom panelu.

Běží 24/7 na **Raspberry Pi** (Raspberry Pi OS Bookworm, Python 3.11). Verze **3.0.2 „Genesis“**.

---

## 🎯 Co bot umí

- 🎵 **Hudba z YouTube**: přes `/play` přehraješ skladbu či playlist z odkazu nebo podle názvu. Přehrávání ovládáš tlačítky a fronta
  přežije restart. Při problémech s YouTube si bot sám zkusí aktualizovat yt-dlp.
- 🙏 **Víra**: ranní verš dne, večerní verš na dobrou noc, sváteční přání. Verše jsou z Bible kralické.
- 🎮 **Požehnání ke hrám**: když někdo spustí hru, bot mu popřeje. Četnost i noční klid lze nastavit.
- 🎲 **Minihry**: `/minihra` (doplňování veršů, poznávání biblických knih a citátů, šibenice) a `/biblicquiz`,
  sám nebo s ostatními.
- 👥 **`/squadup`**: svoláš spoluhráče pomocí karty s tlačítky Jdu a Nejdu. Bez upozornění pro ostatní.
- 📊 **Statistiky**: `/profile` (karta s levelem a hrami), `/leaderboard`, `/serverstats`,
  nedělní souhrn týdne.
- 🎁 **Hry zdarma**: Epic Games, Steam, GOG, itch.io a PlayStation Plus. Bot posílá nové nabídky her
  bez opakování; obchody si vybereš v nastavení serveru.
- 👋 **Nováčci**: uvítací karta, rozloučení, volitelná role pro nováčky.
- 🛡️ **Ochrana proti spamu**: pozná spam do více kanálů naráz a záplavu zpráv. Jasné případy vyřeší
  sám (umlčí, smaže spam, spamboty zabanuje), vše nahlásí do logu a označí roli moderátorů.
  Hlásí i nápor nových členů a čerstvě založené účty.
- 📣 **Novinky**: po aktualizaci bot sám pošle přehled změn, aniž by někoho označil.
- 🎨 **Liturgické barvy**: barvy zpráv se mění podle liturgického období.

Bot přiděluje pouze **volitelnou roli pro nováčky**, kterou vybere
správce. Chyby a nastavení vidí jen ten, kdo příkaz zadal. Obsah zpráv bot nečte, ochrana proti
spamu sleduje jen to, kolik zpráv kdo posílá a do kolika kanálů.

---

## ⌨️ Příkazy

| Příkaz | Co dělá |
|---|---|
| `/help` | přehled příkazů |
| `/play <odkaz nebo název>` (`/yt`) | přidá skladbu nebo playlist do fronty |
| `/skip` `/pause` `/resume` `/stop` `/leave` | ovládání hudby (nebo tlačítky pod přehrávačem) |
| `/queue` `/np` `/shuffle` `/remove` `/loop` | fronta a opakování |
| `/voicetest` | třísekundový testovací tón (ověří hlasové připojení a FFmpeg) |
| `/biblicquiz [obtiznost] [pocet] [skupina]` | biblický kvíz |
| `/minihra vers` · `kniha` · `citat` · `sibenice` | krátké minihry, s `skupina` pro celý kanál |
| `/squadup <hra> [pocet] [kdy]` | pomůže ti najít spoluhráče |
| `/profile [uzivatel]` | karta profilu (také pravým kliknutím → Aplikace → 👤 Profil) |
| `/leaderboard [podle]` | žebříček serveru: XP, hodiny, hodiny tento týden |
| `/serverstats` · `/weeklysummary` | statistiky serveru a týdne |
| `/freegames` | aktuální hry zdarma |
| `/soukromi` | osobní nastavení oznámení o nových levelech |
| `/nastaveni` | **správci:** kanály, zprávy, požehnání, hry zdarma, nováčci |
| `/diag` | **správci:** diagnostika (YouTube, yt-dlp, verze) |
| `/version` | verze bota a odkazy |

---

## ⏰ Automatické zprávy (Europe/Prague)

| Čas | Co | Kam |
|---|---|---|
| 9:00 | ranní pozdrav a verš dne (o svátcích sváteční přání) | 🙏 Požehnání a zprávy |
| 20:10 | nové hry zdarma (jen ty, které tu ještě nebyly) | 🎁 Hry zdarma |
| 22:00 | večerní verš (+ souhrn her v režimu „jen souhrn“) | 🙏 Požehnání a zprávy |
| neděle 19:00 | týdenní souhrn | 🙏 Požehnání a zprávy |
| po aktualizaci | novinky o botovi (ne v noci) | 📣 Novinky |

Automatické zprávy můžeš vypnout přes `/nastaveni` → Zprávy. Na stejném místě vybereš i kanály.

---

## 🥧 Instalace na Raspberry Pi

Podrobný návod: **[docs/INSTALL.md](docs/INSTALL.md)**. Zkráceně:

```bash
git clone https://github.com/horakbrand/Chatbot-discord-JESUS.git
cd Chatbot-discord-JESUS
bash scripts/install.sh          # balíčky, Node.js 22, venv, .env, systemd služba
```

Co budeš potřebovat: Raspberry Pi OS **Bookworm** (Python 3.11), FFmpeg, Node.js 22 (`scripts/install-node.sh`)
a token bota s intenty **Server Members** a **Presence**. Jediná povinná hodnota v `.env` je
`DISCORD_TOKEN`, ostatní popisuje [`.env.example`](.env.example).

**Aktualizace kódu** se z počítače nasazují přes `git push` na Pi (`scripts/deploy.sh`). Pi novou verzi
nejdřív vyzkouší nad kopií dat, teprve pak ji nasadí. Viz [docs/INSTALL.md](docs/INSTALL.md#-nasazování-nových-verzí).

---

## 🧑‍💻 Vývoj

Produkční verze bota běží na Raspberry Pi. Pro lokální vývoj stačí spustit testy (bez připojení k síti a bez tokenu):

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r config/requirements-dev.txt
pytest -q
ruff check jesusbot tests tools/export_v2.py bot.py
```

Na Windows nastav `PYTHONIOENCODING=utf-8`. Kód je v `jesusbot/` (jádro v `core/`, funkce v `cogs/`),
historie změn v [docs/CHANGELOG.md](docs/CHANGELOG.md).

---

## 📚 Dokumentace

| Dokument | Obsah |
|---|---|
| [docs/INSTALL.md](docs/INSTALL.md) | instalace na Raspberry Pi, `.env`, služba, nasazování |
| [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | řešení problémů s hudbou, hlasovým připojením nebo spuštěním |
| [docs/FREE_GAMES.md](docs/FREE_GAMES.md) | jak fungují hry zdarma |
| [docs/CHANGELOG.md](docs/CHANGELOG.md) | historie verzí |
| [privacy-policy.md](privacy-policy.md) | ochrana soukromí – jaká data bot ukládá a jak požádat o jejich smazání |
| [terms-of-service.md](terms-of-service.md) | podmínky používání |

---

## 📄 Licence a autor

Autor: **Matěj Horák** ([horakbrand](https://github.com/horakbrand)) · kontakt **matej@horakbrand.cz**

**Custom Non-Commercial License**: kód můžeš kopírovat, upravovat a nekomerčně sdílet, autora
je třeba uvést a licenci zachovat. Komerční využití je možné pouze se souhlasem autora. Plný text: [LICENSE](LICENSE).

## 🙌 Poděkování

Tým a komunita `discord.py` · autoři `yt-dlp` a `FFmpeg` · Bible kralická · zdroje her zdarma:
Epic Games, GamerPower, PlayStation Blog

Ať se daří ve hře i mimo ni. 🙏
