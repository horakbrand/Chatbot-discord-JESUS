# 🥧 Instalace na Raspberry Pi

Ježíš Bot běží 24/7 na **Raspberry Pi** jako služba systemd. Na počítači probíhá vývoj a spouštějí se
testy (viz [README → Vývoj](../README.md#-vývoj)), bot tam neběží.

- [Požadavky](#-požadavky)
- [Discord aplikace a token](#-discord-aplikace-a-token)
- [Instalace skriptem](#-instalace-skriptem-doporučeno)
- [Ruční instalace](#-ruční-instalace)
- [Konfigurace `.env`](#️-konfigurace-env)
- [Nasazování nových verzí](#-nasazování-nových-verzí)
- [Přechod z v2](#-přechod-z-v2)
- [Údržba](#-údržba)

---

## 📋 Požadavky

| Co | Verze | Poznámka |
|---|---|---|
| Raspberry Pi OS | **Bookworm** (12) | 32bitová (armhf) i 64bitová verze. Pi 2/3/4/5, Pi Zero/1 jen s neoficiálním Node |
| Python | **3.11** (je v Bookwormu) | starší Python nové yt-dlp nepodporuje, `/diag` na to upozorní |
| FFmpeg, `libopus0` | z apt | přehrávání v hlasových kanálech |
| Node.js | **22+** | yt-dlp ho potřebuje na YouTube. Node 18 z apt **nestačí** → `scripts/install-node.sh` |
| Místo | ~1 GB | kód, venv, databáze a zálohy |

---

## 🔐 Discord aplikace a token

1. [Discord Developer Portal](https://discord.com/developers/applications) → **New Application**.
2. **Bot** → **Reset Token** → zkopíruj token (patří do `.env`, nikomu ho neukazuj).
3. Tamtéž **Privileged Gateway Intents**: zapni **Server Members** a **Presence**.
   *Message Content* není potřeba, bot zprávy nečte.
4. **OAuth2 → URL Generator**: scope `bot` + `applications.commands`, oprávnění:
   - *View Channels, Send Messages, Embed Links, Attach Files* (karty a uvítací obrázek),
   - *Connect, Speak* (hudba),
   - *Manage Roles* jen když chceš roli pro nováčky (role musí být pod rolí bota),
   - *Mention Everyone* jen když má bot u her zdarma označovat roli, kterou jinak zmínit nejde,
   - *Moderate Members, Manage Messages, Ban Members, Kick Members* pro ochranu proti spamu
     (umlčí, smaže spam, zabanuje spamboty). Role bota musí být nad rolemi členů, jinak bot jen
     hlásí do logu. Stav ukáže `/nastaveni` → Kontrola.

   Otevři vygenerovaný odkaz a přidej bota na svůj server.
5. Do **Privacy Policy URL** a **Terms of Service URL** v Developer Portalu (General Information) dej
   `https://github.com/horakbrand/Chatbot-discord-JESUS/blob/main/privacy-policy.md` a
   `https://github.com/horakbrand/Chatbot-discord-JESUS/blob/main/terms-of-service.md`.

Bez kroku 3 se bot nepřihlásí (v logu `PrivilegedIntentsRequired`, služba skončí kódem 2).

---

## ⚡ Instalace skriptem (doporučeno)

Na Pi pod uživatelem, který má `sudo`:

```bash
git clone https://github.com/horakbrand/Chatbot-discord-JESUS.git ~/jesusbot-install
cd ~/jesusbot-install
bash scripts/install.sh
```

Skript:

1. nainstaluje `python3-venv`, `ffmpeg`, `libopus0`, `git`, `curl`;
2. naklonuje repozitář do `/opt/discordbot` (jde změnit: `BOTDIR=/srv/bot bash scripts/install.sh`);
3. nainstaluje **Node.js 22** přes `scripts/install-node.sh` do `/opt/nodejs`;
4. vytvoří virtuální prostředí `.venv` a nainstaluje `config/requirements.txt`;
5. vytvoří `.env` z `.env.example` a počká, až do něj vložíš `DISCORD_TOKEN`;
6. vytvoří službu `discordbot` (autostart, restart po pádu, `RestartPreventExitStatus=2 3 4`) a spustí ji.

Pak v Discordu: `/help`, `/diag` (musí ukázat *JS runtime: node 22…*) a `/nastaveni`.

---

## 🔧 Ruční instalace

```bash
sudo apt update
sudo apt install -y python3-venv ffmpeg libopus0 git curl ca-certificates
sudo bash scripts/install-node.sh                 # Node.js 22 do /opt/nodejs

sudo mkdir -p /opt/discordbot && sudo chown $USER:$USER /opt/discordbot
git clone https://github.com/horakbrand/Chatbot-discord-JESUS.git /opt/discordbot
cd /opt/discordbot
python3 -m venv .venv
.venv/bin/pip install -U pip
.venv/bin/pip install -r config/requirements.txt

cp .env.example .env && nano .env && chmod 600 .env    # vlož DISCORD_TOKEN
.venv/bin/python bot.py                                # zkouška, Ctrl+C po „Bot je přihlášen“
```

Služba `/etc/systemd/system/discordbot.service` (nahraď `User=`):

```ini
[Unit]
Description=Ježíš Discord Bot (Raspberry Pi)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=pi
WorkingDirectory=/opt/discordbot
Environment="PYTHONUNBUFFERED=1"
Environment="PATH=/opt/discordbot/.venv/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=/opt/discordbot/.venv/bin/python3 /opt/discordbot/bot.py
Restart=on-failure
RestartSec=10
# 2 = špatný token/intenty, 3 = rozbitý obsah, 4 = selhal převod dat z v2 → restart nepomůže
RestartPreventExitStatus=2 3 4
SyslogIdentifier=discordbot

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now discordbot
journalctl -u discordbot -f
```

Bot se na `systemctl stop/restart` vypíná čistě: uloží frontu hudby (po startu pokračuje)
a zavře databázi.

---

## ⚙️ Konfigurace (`.env`)

Jediná povinná hodnota je `DISCORD_TOKEN`. Šablona s komentáři: [`.env.example`](../.env.example).

| Proměnná | Výchozí | K čemu |
|---|---|---|
| `DISCORD_TOKEN` | – | token bota |
| `OWNER_IDS` | vlastník aplikace | Discord ID správců bota (oddělená čárkou). Pokud není nastaven kanál pro provozní hlášení, dostávají je soukromou zprávou a tlačítko *Aktualizovat yt-dlp* v `/diag` |
| `DATA_DIR` | `storage/` | databáze, zálohy, stav |
| `LEGACY_DATA_FILE` | `bot_data.json` | data z v2, převedou se jednou při prvním startu (originál se nemění) |
| `TIMEZONE` | `Europe/Prague` | časy zpráv a noční klid |
| `LOG_LEVEL` | `INFO` | `DEBUG` / `INFO` / `WARNING` / `ERROR` |
| `LOG_FILE` | `false` | `true` = logy i do `storage/logs/` (na Pi stačí `journalctl`) |
| `MAX_PLAYLIST_TRACKS` | `100` | kolik skladeb se načte z playlistu (1–500) |
| `YTDLP_PLAYER_CLIENTS` | prázdné | nouzové vynucení klientů yt-dlp, běžně nech prázdné |
| `YTDLP_COOKIES_FILE` | prázdné | `cookies.txt` pro věkově omezená videa |
| `YTDLP_JS_RUNTIME` | prázdné | cesta k node/deno, když ho bot nenajde sám (hledá i `/opt/nodejs/bin/node`) |
| `AUTO_UPDATE_YTDLP` | `true` | samooprava: při chybách YouTube si bot aktualizuje yt-dlp a restartuje se, až nikdo neposlouchá |

Nastavení serverů (kanály, zprávy, role pro nováčky, hry zdarma…) se do `.env` nepíše. Je v
Discordu v `/nastaveni`.

---

## 🚀 Nasazování nových verzí

Kód se na Raspberry Pi nasazuje **z počítače přes `git push`**. Bot si změny sám nestahuje a samotný commit nic
nenasazuje.

Jednorázově na počítači (potřebuje SSH klíč k Pi, výchozí `~/.ssh/id_ed25519_raspberrypi`):

```bash
scripts/deploy-setup.sh      # bare repo na Pi + hooky, remote `pi`, alias `git deploy`
```

Poté spusť následující příkaz pro každý commit, který chceš nasadit:

```bash
scripts/deploy.sh            # nasadí aktuální commit (= git deploy)
scripts/deploy.sh v2.8.3     # nasadí cokoli jiného, i starší verzi (návrat zpět)
```

Na Pi se nová verze nejdřív **vyzkouší nad kopií živých dat** (`scripts/pi-hooks/selftest.py`).
Když neprojde, push se odmítne a nic se nezmění. Když projde, Pi ji nasadí, doinstaluje změněné
závislosti a restartuje bota. Změny, které nejsou součástí commitu, se na Raspberry Pi nenasadí.

Po startu nové verze bot pošle do kanálu pro provozní hlášení (nebo vlastníkovi soukromou zprávou) **„✅ Nasazena verze X“**
a do kanálu 📣 Novinky to, co je nového pro členy.

---

## 🔁 Přechod z v2

- Při prvním startu v3 se `bot_data.json` jednou převede do `storage/jesusbot.db` (předtím záloha).
  **Originál se nikdy nepřepisuje.**
- Kanály z v2 (`požehnání🙏`, `hry_zdarma💵`) bot najde podle názvu. V `/nastaveni` je vyber
  natrvalo, aby je bot našel i po přejmenování.
- Role, které v2 vytvářela za hraní (Gamer, No Lifer…), na serveru zůstanou. Bot je nijak neupravuje,
  smazat je můžeš ručně.
- Návrat na v2: `python tools/export_v2.py --replace` (data z v3 → `bot_data.json`) a
  `scripts/deploy.sh v2.8.3`.

---

## 🧰 Údržba

| Co | Příkaz |
|---|---|
| Stav / logy | `sudo systemctl status discordbot` · `journalctl -u discordbot -f` |
| Restart | `sudo systemctl restart discordbot` |
| Diagnostika | `/diag` v Discordu |
| Aktualizace yt-dlp | sama (`AUTO_UPDATE_YTDLP`), nebo tlačítko v `/diag`, nebo `.venv/bin/pip install -U "yt-dlp[default]"` + restart |
| Aktualizace Node.js 22 | `sudo bash scripts/install-node.sh` + restart |
| Zálohy | `storage/backups/` – denně ve 4:30, drží se 14; `*-pre-*` (před změnou dat) se nemažou |
| Ruční záloha | `sqlite3 storage/jesusbot.db ".backup /tmp/jesusbot.db"` |

### Kontrolní seznam

- [ ] Bookworm, `python3 --version` = 3.11, `/opt/nodejs/bin/node --version` = v22.x
- [ ] `.env` má `DISCORD_TOKEN`, intenty Server Members + Presence jsou zapnuté
- [ ] `systemctl is-enabled discordbot` = enabled, `is-active` = active
- [ ] `/diag`: JS runtime node 22, FFmpeg ✅, test YouTube ✅
- [ ] `/nastaveni`: vybrané kanály, Kontrola bez ⚠️

Něco nejde? → [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
