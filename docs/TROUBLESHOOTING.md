# 🩺 Řešení problémů

Pokud jsi správce serveru, začni příkazem **`/diag`** na Discordu. Zobrazí údaje o systému, odezvu a výsledek testu YouTube, JS runtime, FFmpeg, stav automatické aktualizace yt-dlp, nasazenou verzi, nenačtené moduly a poslední varování.

Na Raspberry Pi si můžeš zobrazit také provozní logy:

```bash
journalctl -u discordbot -f              # živě
journalctl -u discordbot -n 200          # posledních 200 řádků
journalctl -u discordbot -p warning      # jen varování a chyby
```

---

## 🎥 Přehrávání z YouTube nefunguje

Bot se nejprve pokusí problém vyřešit automaticky. Při chybě typu „YouTube blokuje“ si (nejvýš 1× za 6 h) aktualizuje yt-dlp, zkusí i nightly a restartuje se, až nikdo neposlouchá. Výsledek pošle do kanálu pro provozní hlášení
(nebo vlastníkovi soukromou zprávou). Ručně: tlačítko **🔧 Aktualizovat yt-dlp** v `/diag` (jen vlastník).

Když to nepomůže:

1. **JS runtime.** `/diag` musí ukazovat *JS runtime: node 22.x*. Když chybí nebo je starý
   (Node 18 z apt), nainstaluj Node 22: `sudo bash scripts/install-node.sh` a restartuj bota.
   Bot hledá `/opt/nodejs/bin/node` sám. Když je node jinde, nastav `YTDLP_JS_RUNTIME` v `.env`.
2. **Python.** Novější verze yt-dlp vyžadují Python 3.11 nebo vyšší. Na starším systému (Bullseye) hudba časem přestane
   jít úplně, pomůže jen přechod na Bookworm.
3. **„Sign in to confirm you're not a bot“ i s aktuálním yt-dlp:** zkus `YTDLP_COOKIES_FILE`
   (cookies.txt z prohlížeče přihlášeného na YouTube). Případně dočasně `YTDLP_PLAYER_CLIENTS`
   (třeba `tv,web_safari`), normálně ho nech prázdný.
4. Ruční aktualizace: `/opt/discordbot/.venv/bin/pip install -U "yt-dlp[default]"` a restart.

Jedno nedostupné video (soukromé, věkově omezené, smazané) bot přeskočí s upozorněním a hraje dál.

---

## 🎙️ Hlasové kanály

| Problém | Co zkusit |
|---|---|
| Bot se nepřipojí, v logu 4017 | chybí DAVE: `.venv/bin/pip install -U "discord.py[voice]"` (musí být ≥ 2.7.1) a restart |
| 4006 / timeout při připojení | bot to zkusí 3×. Zkontroluj oprávnění **Connect** a **Speak**, zkus jiný kanál |
| Hraje se, ale není nic slyšet | `/voicetest` (třísekundový tón). Když je ticho, chybí FFmpeg nebo Opus: `sudo apt install ffmpeg libopus0` |
| Hudbu nejde ovládat | ovládat smí jen ten, kdo je s botem ve stejném hlasovém kanálu (správci vždy) |

UDP buffery na Pi (při sekání zvuku):

```bash
echo "net.core.rmem_default=1048576" | sudo tee -a /etc/sysctl.conf && sudo sysctl -p
```

Podrobnější diagnostika sítě a hlasového připojení: `python tools/rpi_voice_diagnostics.py` přímo na Pi.

---

## 🚀 Bot se nespustí

Služba skončí s kódem, podle kterého systemd pozná, že restart nepomůže (`RestartPreventExitStatus=2 3 4`):

| Kód / hláška | Příčina a řešení |
|---|---|
| **2** `Chybí DISCORD_TOKEN` / `Discord odmítl token` | zkontroluj `.env`, případně Reset Token v Developer Portalu |
| **2** `PrivilegedIntentsRequired` | v Developer Portalu → Bot zapni **Server Members** a **Presence** |
| **3** `Chyby v obsahu bota` | neplatný JSON v `jesusbot/content/` – v logu je soubor a položka |
| **4** `Převod starých dat selhal` | `bot_data.json` z v2 je poškozený. Originál zůstal beze změny, chybu pošli autorovi |
| `ModuleNotFoundError` | `.venv/bin/pip install -r config/requirements.txt` |
| `Databáze má schéma vN, ale tahle verze zná jen…` | starší verze bota pracuje s databází novější verze – nasaď novější verzi, nebo obnov zálohu |

Když bot spadne nečekaně, po dalším naběhnutí pošle do kanálu pro provozní hlášení **„⚠️ Bot nebyl naposledy řádně ukončen“**
i s poslední chybou.

Odmítlo se nasazení přes `scripts/deploy.sh`? Výpis z Pi ukáže, která kontrola neprošla
(selftest nad kopií dat, zakázané soubory v commitu). Na Pi se v tu chvíli nic nezměnilo.

---

## ⚙️ Nastavení a zprávy

| Problém | Co zkusit |
|---|---|
| Nechodí ranní/večerní zprávy | `/nastaveni` → Kanály: vybraný 🙏 Požehnání a zprávy, Zprávy: zapnuté. Sekce **Kontrola** dole ukáže, co chybí |
| Nechodí hry zdarma | `/nastaveni` → 🎁 Hry zdarma: kanál, denní přehled zapnutý, vybrané obchody. Posílají se jen **nové** hry ve 20:10 |
| Bot neoznačuje roli u her zdarma | role musí mít „Povolit všem @zmínit tuto roli“, nebo bot oprávnění Zmínit @everyone (Kontrola na to upozorní) |
| Nováček nedostal roli | role musí být v seznamu rolí **pod** rolí bota a bot potřebuje Spravovat role. Při ověření pravidel ji dostane až po odsouhlasení |
| Nechodí novinky | vyber kanál 📣 Novinky. V noci (22–8) bot počká do rána |
| Požehnání chodí moc často | `/nastaveni` → Požehnání ke hrám: režim *1× denně*, denní limit, noční klid. |
| Příkazy se v Discordu neukazují | po nasazení se synchronizují samy (jen při změně). Discord je někdy ukáže až po restartu aplikace (Ctrl+R) |

---

## 🥧 Raspberry Pi

```bash
vcgencmd measure_temp                    # pod 60 °C je v pohodě
free -h                                  # aspoň 300 MB volné paměti
df -h /opt                               # místo na SD kartě
sudo systemctl is-enabled discordbot     # enabled = autostart po rebootu
```

Databáze je v `storage/jesusbot.db` (SQLite). Zálohy jsou v `storage/backups/`. Obnova zálohy:
zastav bota, zkopíruj zálohu na místo `jesusbot.db` (staré soubory `-wal` a `-shm` smaž), spusť bota.

---

## 📝 Užitečné hlášky v logu

| Hláška | Význam |
|---|---|
| `✅ Bot je přihlášen jako … (v3.0.0 – Genesis)` | bot je online |
| `yt-dlp: JS runtime node 22.… (/opt/nodejs/bin/node)` | JS runtime nalezen |
| `yt-dlp: nenalezen žádný JS runtime` / `je zastaralý` | nainstaluj Node 22 (`scripts/install-node.sh`) |
| `yt-dlp: yt-dlp X → Y (stable)` | samooprava aktualizovala yt-dlp, následuje restart |
| `🔄 Restart bota: …` | plánovaný restart (po aktualizaci yt-dlp) |
| `SIGTERM – vypínám bota` | čisté vypnutí (`systemctl stop/restart`, nasazení) |
| `Hudba: obnovena fronta na …` | po restartu hudba pokračuje |
| `✅ Stará data importována z bot_data.json` | proběhl převod z v2 (jen jednou) |
| `Slash příkazy beze změny – sync přeskočen` | příkazy se nezměnily, synchronizace nebyla potřeba |

Pořád nic? Napiš do [GitHub Issues](https://github.com/horakbrand/Chatbot-discord-JESUS/issues)
a přilož výpis z `/diag` a z `journalctl`.
