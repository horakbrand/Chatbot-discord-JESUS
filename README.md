# ✝️ Ježíš Discord Bot

![Version](https://img.shields.io/github/v/tag/horakbrand/Chatbot-discord-JESUS?sort=semver&label=version&color=blue)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Platform](https://img.shields.io/badge/platform-Raspberry%20Pi-c51a4a)
![CI](https://github.com/horakbrand/Chatbot-discord-JESUS/actions/workflows/ci.yml/badge.svg)
![License](https://img.shields.io/badge/license-Custom%20Non--Commercial-lightgrey)

Český Discord bot pro křesťanskou a herní komunitu: hudba z YouTube, verše a modlitby,
požehnání ke hrám, minihry, statistiky serveru a hry zdarma. Nikoho zbytečně neoznačuje,
v noci mlčí a všechno se nastavuje v jednom panelu.

Běží 24/7 na **Raspberry Pi** (Raspberry Pi OS Bookworm, Python 3.11). Verze **3.0.0 „Genesis“**.

---

## 🎯 Co bot umí

- 🎵 **Hudba z YouTube**: `/play` pustí odkaz, playlist i hledání, ovládá se tlačítky a fronta
  přežije restart. yt-dlp si bot při problémech s YouTube aktualizuje sám.
- 🙏 **Víra**: `/modlitba` (Otče náš, ranní, před zkouškou, za nemocné…), ranní verš dne,
  večerní verš, sváteční přání. Verše jsou z Bible kralické.
- 🎮 **Požehnání ke hrám**: když někdo začne hrát, bot mu popřeje (1× denně, s limitem a nočním klidem).
- 🎲 **Minihry**: `/minihra` (doplň verš, ze které knihy, kdo to řekl, šibenice) a `/biblicquiz`,
  sám nebo s ostatními.
- 👥 **`/squadup`**: karta „kdo jde hrát“ s tlačítky Jdu / Nejdu, nikoho neoznačí.
- 📊 **Statistiky**: `/profile` (karta s levelem a hrami), `/leaderboard`, `/serverstats`,
  nedělní souhrn týdne.
- 🎁 **Hry zdarma**: Epic Games, Steam, GOG, itch.io a PlayStation Plus. Každá hra přijde jen
  jednou, obchody si server vybere.
- 👋 **Nováčci**: uvítací karta, rozloučení, volitelná role pro nováčky.
- 📣 **Novinky**: po aktualizaci bot sám napíše, co je nového (bez označení).
- 🎨 **Liturgické barvy**: proužek zpráv podle církevního roku.

Bot **nerozdává žádné role**. Jedinou výjimkou je volitelná role pro nováčky, kterou vybere
správce. Chyby a nastavení vidí jen ten, kdo příkaz zadal.

---

## ⌨️ Příkazy

| Příkaz | Co dělá |
|---|---|
| `/help` | přehled příkazů |
| `/modlitba [název] [soukrome]` | modlitba, s našeptávačem |
| `/play <odkaz nebo název>` (`/yt`) | přidá skladbu nebo playlist do fronty |
| `/skip` `/pause` `/resume` `/stop` `/leave` | ovládání hudby (taky tlačítky pod přehrávačem) |
| `/queue` `/np` `/shuffle` `/remove` `/loop` | fronta a opakování |
| `/voicetest` | 3s testovací tón (ověří voice a FFmpeg) |
| `/biblicquiz [obtiznost] [pocet] [skupina]` | biblický kvíz |
| `/minihra vers` · `kniha` · `citat` · `sibenice` | krátké minihry, s `skupina` pro celý kanál |
| `/squadup <hra> [pocet] [kdy]` | sežene partu na hraní |
| `/profile [uzivatel]` | karta profilu (taky pravým klikem → Aplikace → 👤 Profil) |
| `/leaderboard [podle]` | žebříček serveru: XP, hodiny, hodiny tento týden |
| `/serverstats` · `/weeklysummary` | statistiky serveru a týdne |
| `/freegames` | aktuální hry zdarma |
| `/soukromi` | tvoje soukromí: požehnání ke hrám, sledování her, oznámení levelu |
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

Všechno jde vypnout v `/nastaveni` → Zprávy. Kanály se vybírají tamtéž.

---

## 🥧 Instalace na Raspberry Pi

Podrobný návod: **[docs/INSTALL.md](docs/INSTALL.md)**. Zkráceně:

```bash
git clone https://github.com/horakbrand/Chatbot-discord-JESUS.git
cd Chatbot-discord-JESUS
bash scripts/install.sh          # balíčky, Node.js 22, venv, .env, systemd služba
```

Potřeba: Raspberry Pi OS **Bookworm** (Python 3.11), FFmpeg, Node.js 22 (`scripts/install-node.sh`)
a token bota s intenty **Server Members** a **Presence**. Jediná povinná hodnota v `.env` je
`DISCORD_TOKEN`, ostatní popisuje [`.env.example`](.env.example).

**Aktualizace kódu** jdou z počítače přes `git push` na Pi (`scripts/deploy.sh`). Pi novou verzi
nejdřív vyzkouší nad kopií dat, teprve pak ji nasadí. Viz [docs/INSTALL.md](docs/INSTALL.md#-nasazování-nových-verzí).

---

## 🧑‍💻 Vývoj

Bot běží jen na Pi. Na počítači se pouští testy (bez sítě a bez tokenu):

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r config/requirements-dev.txt
pytest -q
ruff check jesusbot tests tools/export_v2.py bot.py
```

Na Windows nastav `PYTHONIOENCODING=utf-8`. Struktura kódu, rozhodnutí a stav jsou v
[docs/V3_PLAN.md](docs/V3_PLAN.md).

---

## 📚 Dokumentace

| Dokument | Obsah |
|---|---|
| [docs/INSTALL.md](docs/INSTALL.md) | instalace na Raspberry Pi, `.env`, služba, nasazování |
| [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | když něco nejde (hudba, voice, start) |
| [docs/FREE_GAMES.md](docs/FREE_GAMES.md) | jak fungují hry zdarma |
| [docs/CHANGELOG.md](docs/CHANGELOG.md) | historie verzí |
| [docs/V3_PLAN.md](docs/V3_PLAN.md) | plán a architektura v3 (pro vývoj) |
| [privacy-policy.md](privacy-policy.md) | ochrana soukromí – co bot ukládá a jak to smazat |
| [terms-of-service.md](terms-of-service.md) | podmínky používání |

---

## 📄 Licence a autor

Autor: **Matěj Horák** ([horakbrand](https://github.com/horakbrand)) · kontakt **horakmat@email.cz**

**Custom Non-Commercial License**: kód můžeš kopírovat, upravovat a nekomerčně sdílet, autora
je třeba uvést a licenci zachovat. Komerční využití jen se souhlasem autora. Plný text: [LICENSE](LICENSE).

## 🙌 Poděkování

Tým a komunita `discord.py` · autoři `yt-dlp` a `FFmpeg` · Bible kralická · zdroje her zdarma:
Epic Games, GamerPower, PlayStation Blog

Šťastné hraní a požehnaný den! 🎵📖🎮
