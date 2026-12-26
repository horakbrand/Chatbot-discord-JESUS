# 📜 CHANGELOG – Ježíš Discord Bot

Přehled vydaných verzí a změn v projektu.

---

## [Nevydáno]

- **Ochrana proti spamu** (`/nastaveni` → Kanály, ve výchozím stavu zapnutá). Bot pozná spam do
  více kanálů naráz (4 kanály za 20 s, u nováčků 3) a záplavu zpráv (10 zpráv za 15 s). Obsah zpráv
  nečte. Jasné případy vyřeší sám: spambota mezi nováčky zabanuje, jiného člena umlčí (den nebo
  10 minut) a spam rozeslaný do více kanálů smaže. Každý zásah nahlásí do 🛠️ Logu pro správce s tlačítky Zabanovat,
  Vyhodit, Zrušit umlčení a Zrušit ban. Hlásí i nápor nových členů (5 za 2 minuty) a účty mladší než týden.
- **Role moderátorů** v `/nastaveni` → Kanály: bot ji označí v logu, jen když ochrana zasáhne
  nebo přijde nápor. Členy s touto rolí ochrana nehlídá. Bot ji nikomu nepřiděluje.
- Kontrola v `/nastaveni` ukáže, jaká oprávnění ochraně chybí.
- **Požehnání ke hrám:** bot pozná hru, i když má člen spuštěnou ještě jinou aktivitu. Když se
  požehnání nepodaří poslat, nepočítá se do limitu.
- Opravy češtiny v textech bota.
- **Podmínky používání** rozšířené: kdo může bota používat, ochrana proti spamu a jak se ohradit
  proti zásahu, obsah od jiných, XP a statistiky, odpovědnost, vlastní kopie bota, rozhodné právo.
  **Zásady ochrany soukromí** doplněné o ochranu proti spamu. Obojí platí od 26. 12. 2026.
- Kontaktní e-mail je všude stejný: **matej@horakbrand.cz**.

---

## [v3.0.2] – 2026-12-22 – „Genesis“

- **Medal:** „Left 4 Dead 2 with Medal“ bot správně rozpozná jako Left 4 Dead 2. Požehnání se neposílá podruhé a
  hodiny se přičtou ke stejné hře. Vlastní detekce hry od Discordu má přednost, „ROBLOX“ a „Roblox“
  jsou stejná hra a samotný „Medal“ se jako hra nepočítá.
- Dříve uložené záznamy „… with Medal“ se při startu jednorázově sloučí s odpovídající hrou (nejdříve se vytvoří záloha
  `jesusbot-…-pre-medal.db`). Verze schématu databáze se nemění, takže se lze vrátit k verzi 3.0.1.

---

## [v3.0.1] – 2026-12-22 – „Genesis“

- **Odehrané hodiny a požehnání ke hrám platí pro všechny.** V `/soukromi` už nejde vypnout
  sledování her ani požehnání, zůstalo jen oznámení levelu. Požehnání řídí správce v `/nastaveni`
  (režim, denní limit, noční klid). Dříve uložené volby vypnutí se už nepoužívají.
- Uvítací karta používá jednotný, krátký text. V `/nastaveni` si ji lze prohlédnout v náhledu.
- Příkaz `/modlitba` byl odstraněn včetně modliteb a XP za jejich používání.

---

## [v3.0.0] – 2026-12-22 – „Genesis“

Bot byl kompletně přepracován: místo jednoho `bot.py` je balíček `jesusbot/`, data jsou v SQLite a
nastavení v panelu. Data z v2 se při prvním startu převedou samy, `bot_data.json` zůstává
beze změny. Bot běží na Raspberry Pi (Bookworm, Python 3.11).

### Pro členy

- **Požehnání ke hrám** 1× denně na hráče, denní limit na server, noční klid 22–8. Každý si
  ho může vypnout v `/soukromi` (stejně jako oznámení levelu).
- **Minihry** `/minihra vers | kniha | citat | sibenice`, i společně v kanálu (`skupina`).
  Každá hra je jedna zpráva s tlačítkem 🔁 Další. XP jen z prvních 3 výher denně.
- **`/squadup`** – karta „kdo jde hrát“ s tlačítky Jdu / Nejdu / Uzavřít, nikoho neoznačí,
  zavře se po zaplnění nebo po 2 h.
- **`/profile`** jako karta (avatar, level, ukazatel postupu, pořadí, nejhranější hry).
- **Hudba** `/play` (odkaz, playlist i hledání), ovládací panel s tlačítky, fronta přežije restart.
- **`/biblicquiz`** sám i ve skupině (jedna upravovaná zpráva).
- **`/serverstats`**: lidé, hráči, hry, tento týden, „dnes se hraje“; nedělní souhrn s hrami týdne.
- **Uvítací karta** a rozloučení, volitelná role pro nováčky (i s ověřením pravidel).
- **Liturgické barvy**: proužek zpráv podle církevního roku (advent fialová, Vánoce zlatá,
  mezidobí zelená, Letnice červená).
- **Hry zdarma** i z itch.io, „brzy zdarma“ z Epicu jako řádek v přehledu, každá hra jen jednou.
- **Novinky** o botovi do kanálu 📣 Novinky (bez označení).

### Pro správce

- Všechno nastavení v **`/nastaveni`** (Kanály, Zprávy, Požehnání ke hrám, Hry zdarma, Nováčci)
  s Kontrolou oprávnění. `/setchannel` a `/config` jsou pryč.
- Hry zdarma: výběr obchodů pro server a volitelná role k označení (bez výběru nikoho neoznačí).
- **Bot nerozdává role za hraní** (v2 vytvářela Gamer, No Lifer…). Staré role na serveru zůstanou,
  bot na ně nesahá.
- `/diag`: systém, YouTube (živý test), samooprava yt-dlp s tlačítkem pro vlastníka, verze.
- Hlášení do log kanálu (nebo DM vlastníkovi): nasazená verze, výsledek samoopravy yt-dlp,
  pád bota před posledním startem.

### Zrušené příkazy

`/verse` (i se sérií), `/bless`, menu 🙏 Požehnat, `/rollblessing`, `/versfight`, `/commands`
(zůstává `/help`), `/setchannel`, `/config`.

### Technické

- SQLite (WAL) místo JSONu, migrace se zálohou, denní záloha ve 4:30 (drží se 14).
- Jednorázový převod dat z v2 s následnou kontrolou, zpět do v2 jde `tools/export_v2.py`.
- Statistiky z v2 (skladby, XP, hodiny) se jednou připíšou jedinému serveru z v2.
- **Samooprava yt-dlp** (`AUTO_UPDATE_YTDLP=true`): při chybě YouTube nejvýš 1× za 6 h
  `pip install -U yt-dlp[default]`, případně nightly, restart až nikdo neposlouchá, pak zkušební
  video. Kód bota se tím nemění.
- **Node.js 22** pro yt-dlp: `sudo bash scripts/install-node.sh` (oficiální build, ověření SHA-256,
  `/opt/nodejs`). `install.sh` ho použije místo `apt install nodejs` (Node 18 nestačí).
- Nasazování z počítače přes `scripts/deploy.sh` (`git push` na Pi, kontrola nad kopií dat,
  restart). Bot si kód sám nestahuje.
- Čisté vypnutí na SIGTERM (`systemctl restart` uloží frontu hudby a zavře databázi).
- Hry zdarma přes `aiohttp` (v2 zamrzala na `requests`), Epic + GamerPower + PS Blog RSS.
- Opravené chyby v2: společné XP a žebříčky přes všechny servery, level se nepřepočítával,
  jedno rozbité video zastavilo frontu, po `/leave` nešla přidat stejná skladba, reconnect
  restartoval smyčky, opotřebení SD karty.
- CI (GitHub Actions): ruff + pytest na Pythonu 3.11 a 3.13.

---

## [v2.8.3] – 2026-09-07 – yt-dlp JS Runtime Fix

Pokračování hudební ságy z v2.8.1/v2.8.2. Po nasazení v2.8.2 na produkční Pi YouTube
přitvrdilo znovu: od ~2026.08 vyžaduje `yt-dlp` pro spolehlivou extrakci vyřešení JS
"challenge", což bez detekovaného JavaScript runtime (`deno`/`node`/`quickjs`/`bun`)
končí chybou **"Sign in to confirm you're not a bot"**. Ověřeno živě na produkčním
Raspberry Pi (armhf), ne jen teoreticky.

### 🐛 Bugfix – chybějící JS runtime pro yt-dlp

- `yt-dlp` si runtime umí najít sám v `PATH`, jenže `PATH` systemd služby neobsahuje
  uživatelsky instalované binárky (např. Deno v `~/.deno/bin`). Navíc Deno nemá `armhf`
  build, takže na 32bit userlandu Pi není použitelné vůbec.
- **Fix:** nový helper `_find_js_runtime()` v `bot.py`, který runtime dohledá sám
  (priorita dle doporučení yt-dlp: `deno` > `node` > `quickjs` > `bun`) a předá jeho
  cestu explicitně do `YDL_OPTS["js_runtimes"]`. Když nic nenajde, vypíše varování
  s návodem na instalaci.
- Poznámka k API: `yt_dlp` Python API očekává `js_runtimes` jako dict
  `{runtime: {"path": ...}}`, ne `"runtime:cesta"` string jako CLI `--js-runtimes` –
  zdokumentováno v komentáři u kódu.

### ⚙️ Nasazení

- Na produkčním Pi (armhf) nutné doinstalovat Node.js: `sudo apt-get install nodejs`
  (`/usr/bin/node`), pak nasadit `bot.py` a restartovat `discordbot.service`.
  Ověřeno s Node.js 18.20.4.
- Netestováno: reálné přehrání přes Discord hlasový kanál (ověřena jen extrakce,
  ne download/stream přes ffmpeg) – doporučeno ověřit přes `/play`.
---

## [v2.8.2] – 2026-08-26 – Voice & Player Client Hotfix

Přímé pokračování v2.8.1-beta – po nasazení na produkční Pi se ukázalo, že v2.8.1 hudbu
opravilo jen částečně (viz níže) a navíc odhalilo samostatný, staršího data problém
s voice spojením. Obojí ověřeno živě na produkčním Raspberry Pi, ne jen teoreticky.

### 🐛 Bugfix – yt-dlp vynucené player klienty teď škodí, ne pomáhají

- V2.8.1 přidalo vynucené `player_client: android_vr,web_safari,tv`, aby se obešla
  nutnost PO tokenu. Na produkci se ale ukázalo, že YouTube tuhle konkrétní kombinaci
  mezitím omezil: `yt-dlp` extrakce nahlásí úspěch a vrátí URL, ale stažení z něj skončí
  **HTTP 403 Forbidden** – ověřeno i přímo přes `yt-dlp` vlastní downloader (ne jen
  přes ffmpeg), takže to není otázka chybějících HTTP hlaviček. Bot proto píseň
  "přehraje" na 0 sekund a hned přeskočí na další.
- Default `YTDLP_PLAYER_CLIENTS` je teď **prázdný** – necháme volbu klienta na `yt-dlp`
  samotném, který si aktuálně (2025.06+) poradí spolehlivěji než naše vynucené přepsání.
  Env klíč zůstává jako nouzová záloha pro budoucí regrese.

### 🐛 Bugfix – voice spojení padalo s kódem 4017 ještě před yt-dlp

- Nezávisle na hudbě: bot se vůbec nedokázal připojit do voice kanálu –
  `WebSocket closed with 4017` opakovaně při handshake, dřív než se stihla spustit
  jakákoliv extrakce. RPi patch pro kód 4006 na tohle nereagoval (jiný kód).
- Příčina: Discord od produkčního nasazení vyžaduje pro voice spojení podporu DAVE
  (End-to-End Encrypted Voice) protokolu. `discord.py 2.6.4` ho neuměl vůbec –
  proto server spojení zabíjel nedokumentovaným kódem 4017.
- **Fix:** upgrade na `discord.py>=2.7.1` (podporuje DAVE) + instalace nové povinné
  závislosti `davey` (`pip install -U "discord.py[voice]"`, což zároveň srovná
  `PyNaCl` na `<1.6,>=1.5.0`, jak `davey` vyžaduje). Prebuilt wheely jsou na piwheels
  i pro ARM, žádná kompilace na Pi není potřeba.

### ⚙️ Nasazení

- Po tomto patchi je na produkčním Pi nutné (mimo obvyklé `bot.py` přes deploy hook):
  `pip install -U "discord.py[voice]"` ve venv + restart služby.

### 📚 Dokumentace – kompletní přehled

Dokumentace byla rozrostlá do 6+ vzájemně se překrývajících a částečně zastaralých
souborů (README.md, `ČTĚME_NEJDŘÍV.md`, `QUICK_START.md`, `RYCHLY_START.md`,
`INSTALACE.md`, `CHYBY.md` – některé odkazovaly na neexistující soubory a staré
prefixové příkazy jako `!play`). Sjednoceno do jasné struktury:

- **README.md** – přepsáno: stručný přehled, příkazy jako tabulky, odkazy dál
- **docs/INSTALL.md** (nový) – nahrazuje `INSTALACE.md` + `RYCHLY_START.md` (desktop i produkce v jednom místě)
- **docs/TROUBLESHOOTING.md** (nový) – nahrazuje `CHYBY.md`, doplněno o 4017/DAVE a aktuální yt-dlp guidance
- **docs/FREE_GAMES.md** – opraveno (rozbité odkazy, poškozené znaky, zastaralé zdroje)
- Odstraněno: `ČTĚME_NEJDŘÍV.md`, `QUICK_START.md`, `RYCHLY_START.md`, `INSTALACE.md`, `CHYBY.md`
- Aktualizovány odkazy v `scripts/install*.{sh,bat}` na nové soubory a slash příkazy

---

## [v2.8.1-beta] – 2026-08-26 – Music Fix Pack

Kompletní code review `bot.py` po hlášení, že přestalo fungovat přehrávání hudby z YouTube.
Provedeno vč. deep research aktuálního stavu YouTube anti-bot ochran a živého ověření proti
reálnému YouTube (ne jen teoreticky).

### 🐛 Bugfixy – YouTube / hudba

- **Bot mrzl při každém načítání skladby** – `ytdlp_extract()` (síťová, blokující funkce) se
  volala přímo z `async` kódu v `play_next()` a `/yt`, bez `asyncio.to_thread`. Ověřeno měřením:
  event loop nedostal jediný tik po dobu celé extrakce → zamrzlý bot na **všech** serverech,
  riziko odpojení od Discord gateway při delších timeoutech. Opraveno na 3 místech
  (`play_next`, `/yt`, `extract_playlist_tracks`).
- **Chybějící obrana proti YouTube PO token/SABR ochranám** (zavedeným 2024–2025) – `YDL_OPTS`
  teď obsahuje `extractor_args` s player klienty, které nepotřebují PO token
  (`android_vr,web_safari,tv` – nastavitelné přes nový `.env` klíč `YTDLP_PLAYER_CLIENTS`).
  Přidána i volitelná podpora `YTDLP_COOKIES_FILE` pro věkově omezená videa.
- **Tiché selhání beze zvuku** – reprodukováno se starou verzí yt-dlp: extrakce „uspěje", ale
  vrátí neplatný `mhtml` stream místo audia (bot by hlásil přehrávání, ale bylo by ticho).
  Přidán guard v `ytdlp_extract()`, který takový stav detekuje a vrátí čitelnou chybu.
- **`song_durations` bug** – `ytdlp_extract()` nikdy nevracel `duration`, takže odhad délky
  fronty u `/yt` byl vždy fallback 180s/skladbu. Teď vrací skutečnou délku z yt-dlp.
- **`requirements.txt`** – spodní hranice `yt-dlp>=2023.11.0` byla 2+ roky zastaralá a nic
  nenutilo instalaci se aktualizovat (YouTube extrakci láme průběžně). Zvýšeno + okomentováno.

### 🐛 Bugfixy – ostatní

- **`/voicetest` byl vždy rozbitý** – volal `discord.FFmpegOpusAudio(..., stdin=True, ...)`,
  ale tento parametr v discord.py neexistuje → `TypeError` při každém spuštění. Navíc i po
  opravě konstruktoru přehrával `anullsrc` (ticho), ne tón – i „úspěšný" test by nic neřekl.
  Opraveno na `sine=frequency=440...` (skutečný slyšitelný 440Hz tón) bez neplatného parametru.
- **Neexistující příkazy v nápovědě** – `/commands`, `/version` a část dokumentace odkazovaly
  na `/myactivity` a `/xp`, které v kódu neexistují (aktuální název je `/profile`). Opraveno
  všude včetně README.md, QUICK_START.md, RYCHLY_START.md.
- Odstraněn mrtvý duplicitní `except` blok v `/np`.

### 🩺 Diagnostika

- **`/diag`** – nové pole se **živým self-testem** yt-dlp (verze + reálná zkušební extrakce),
  takže regrese v YouTube přehrávání jde ověřit jedním příkazem místo ručního debugování.

### ⚙️ Konfigurace

- Nové (volitelné) `.env` klíče: `YTDLP_PLAYER_CLIENTS`, `YTDLP_COOKIES_FILE` – viz
  `.env.example` / `config/.env.example`.

### ⏸️ Odloženo

- **Spotify integrace dočasně odebrána z `bot.py`** (`/spauth`, `/spcode`, `/sp`, `/spqueue`,
  `/spclear` a všechny `_spotify_*` helper funkce) a přesunuta v Roadmapě z v2.8 na plánovanou
  v2.9 – priorita šla na opravu YouTube přehrávání. Kód zůstává dohledatelný v historii gitu
  (commit `v2.8.0-alfa` a starší). `SPOTIFY_CLIENT_ID/SECRET/REDIRECT_URI` odstraněny
  z `.env.example`.

### 🗑️ Úklid

- Odstraněn `UPDATES_v2.8.md` (redundantní s tímto changelogem).

---

## [v2.8] – 2026-02-15

### ✨ Nové funkce

- **Spotify Web API support** – `/sp <spotify_url>` přidá skladbu nebo playlist do fronty
- **Spotify Connect playback** – Bot ovládá tvou Spotify aplikaci přes Spotify Connect (legitimní streaming)
- **Premium account required** – Vyžaduje Spotify Premium pro programmatic playback
- **OAuth authentication** – Uživatel se autentifikuje přes Spotify OAuth na začátku
- **Duplikát blocking** – Spotify skladby jsou chráněny proti duplicitám jako YouTube
- **Queue duration estimation** – Odhad času i pro Spotify skladby
- **Error handling** – Bez vlivu na YouTube přehrávání (`/yt`), oddělené systémy

---

## [v2.7.1] – 2026-01-04

### ✨ Nové funkce

#### 📊 Global Statistics Tracking – Kompletní systém statistik
- **Persistent counter** pro všechny metriky uložený v `bot_data.json`
- ✅ **All-time metrics** (celoživotní sledování):
  - `songs_played_total` – Počet všech přehraných skladeb
  - `xp_total` – Agregované XP všech hráčů (all-time)
  - `game_hours_total` – Součet všech herních hodin (all-time)
- ✅ **Weekly metrics** (resetují se každý týden):
  - `weekly_songs_played` – Skladby přehrané v aktuálním týdnu
  - `weekly_xp_gained` – XP získané v aktuálním týdnu
  - `weekly_game_hours` – Herní hodiny v aktuálním týdnu
  - `last_weekly_reset` – Timestamp posledního resetu

#### 🎵 Přesný počet přehraných skladeb
- ❌ Zrušen odhad na základě XP (nepřesný, XP pochází z mnoha zdrojů)
- ✅ Přidán přesný counter, který se inkrementuje v `play_next()`
- ✅ Uloženo v `stats_data["songs_played_total"]`
- ✅ `/serverstats` nyní zobrazuje skutečný počet skladeb (ne odhad)

#### 📈 Weekly Tracking – Sledování aktivit za týden
- ✅ **Inkrementace all-time metrics:**
  - `increment_songs_played()` – Volá se v `play_next()` po přehrání skladby
  - `increment_xp_stats(xp_amount)` – Volá se v `add_xp_to_user()` po přidělení XP
  - `increment_game_hours(hours)` – Volá se v `track_user_activity()` při sledování her
- ✅ **Reset weekly metrics v send_weekly_summary():**
  - `reset_weekly_stats()` – Resetuje všechny weekly metriky po odeslání summary
  - Automaticky se volá po zobrazení týdenního shrnutí
  - Uloží timestamp resetu pro audit trail

#### 📅 Vylepšená Weekly Summary
- ✅ Zobrazuje teď 3 klíčové metriky:
  - ⏱️ **Čas hrání** – Celkový čas ze `game_activity` (poslední 7 dní)
  - ⭐ **XP v týdnu** – `weekly_xp_gained` (nové)
  - 🎵 **Skladby** – `weekly_songs_played` (nově přesný counter)
- ✅ Reset všech weekly stats po odeslání
- ✅ Print debug info: zobrazuje all-time stats po resetu

#### 💾 JSON Persistence
- ✅ `load_stats_from_storage()` – Načítá statistiky z `bot_data.json` v `on_ready()`
- ✅ `save_stats_to_storage()` – Asynchronně ukládá po každé změně
- ✅ Struktura: `db["stats"]` s 8 klíči (all-time + weekly + reset timestamp)
- ✅ Bezpečné načtení s fallback default hodnotami (0 nebo None)

### 🔧 Technické vylepšení

#### Thread-safety & Race Conditions
- ✅ Všechny `increment_*` funkce jsou synchronní (bez async)
- ✅ Ukládání do JSON se provádí asynchronně (`asyncio.create_task()`)
- ✅ Všechny funkce mají `global stats_data` deklaraci
- ✅ Bez conflicts s ostatními systémy (`game_activity`, `user_xp`)

#### Optimization
- ✅ Minimální overhead – inkrementace je O(1) operace
- ✅ Asynchronní I/O neblokuje hlavní loop
- ✅ Weekly summary task má `@before_loop` pro správný startup

#### Code Quality
- ✅ Žádné zdvojení dat – všechny funkce se volají jen jednou
- ✅ Zálohy v print debug statements pro audit trail
- ✅ Správná error handling se try/except bloky

### 📝 Změny v příkazech

#### `/serverstats` – Aktualizace
- ✅ Zobrazuje teď skutečný počet skladeb z `stats_data["songs_played_total"]`
- ❌ Zrušen odhad na základě XP (proporcí 1-2 XP)
- ✅ Stejné formáty a emojis jako dříve

#### `send_weekly_summary()` task – Rozšíření
- ✅ Zobrazuje 3 metriky místo 2
- ✅ Uloží weekly stats PŘED resetem do lokálních proměnných
- ✅ Reset se provede PO odeslání všech zpráv (důležité!)
- ✅ Debug print s all-time stats

### ✅ Testování

- ✅ Bez syntax errors – kompletní kontrola kódu
- ✅ `/profile` příkaz není ovlivněn – používá jiné datové zdroje
- ✅ Všechny increment funkce jsou volány správně a jen jednou
- ✅ Persistence otestována – správné ukládání do JSON

---

## [v2.7] – 2026-01-04

### ✨ Nové funkce

#### Server Analytics & Summary – kompletní přehled aktivit 📊
- **4 nové slash commands** pro analytiku a statistiky serveru (v2.7)
  
##### `/serverstats` – Přehled serverových aktivit
- 👥 Celkový počet uživatelů a aktivních hráčů
- ⭐ Agregované Experience Points na serveru
- 🎵 Počet skladeb v běžných hudebních frontách
- 🏆 Top 5 nejhranějších her na serveru

##### `/leaderboard` – Leaderboard Top 10
- 🏆 Seřazení hráčů podle Experience Points (XP)
- 📊 Zobrazení levelu pro každého hráče
- 🔥 Verse streak (počet dní modlitby) pro top hráče
- 🎖️ Vizuální pořadí s pozicemi

##### `/myactivity` – Osobní profil & dosažení
- ⭐ Tvoje aktuální XP a level
- 🔥 Tvůj verse streak (počet dní v řadě)
- 🎯 Top 5 tvých nejhranějších her s dobou hrání
- 🏅 Automatické dosažení (Achievements):
  - 🌟 Veterán (100+ XP)
  - 👑 Mistr (500+ XP)
  - 🔥 Věrný (7+ dnů streaku)
  - 🎮 Hráč (3+ různých her)

##### `/weeklysummary` – Týdenní trend analýza
- 📅 Analýza poslední 7 dnů
- ⏱️ Celkový čas strávený hráním na serveru
- 👥 Počet aktivních hráčů v týdnu
- 🏆 Top 5 hráčů týdne podle hrané doby

#### Agregace dat z multiple zdrojů 📈
- **XP systém**: Sledování experience z hudby, miniher, interakcí
- **Game activity**: Agregace všech her hraných všemi uživateli
- **Verse streak**: Kombinace modlitební aktivity s leaderboardem
- **Music history**: Sledování skladeb v hudbě frontách

### 🎯 Vylepšení UX

- Barevné embedy s logickými sekcemi pro přehlednost
- Emojis pro jasnou identifikaci údajů
- Anti-cheat ochrana proti falšování dat
- Fallback error handling pro chybějící data

### 📝 Dokumentace

- Aktualizován README.md – přidány v2.7 commands
- Aktualizován header bot.py na v2.7
- Aktualizován /version command s novým popisem

---

## [v2.6.7] – 2025-12-18

### 🔧 Bugfixy & Optimalizace

#### Oprava datetime importu v Epic Games sekci 🐛
- **Problém:** `from datetime import datetime` v Epic Games sekci přepsal globální `datetime` modul
- **Vliv:** Způsoboval `TypeError: type object 'datetime.datetime' has no attribute...` v STEAM sekci
- **Řešení:** Změněno na `from datetime import datetime as dt_class`
- **Výsledek:** Steam Reddit hry se nyní správně parsují a posílají

#### Zlepšení popisků polí u Steam her 📝
- **Změna:** `⏰ Free Until:` → `⏰ Posted:` (specificko pro Steam Reddit, kde máme "Posted Xd/Xh/Xm ago")
- **Logika:** Podmíněné zobrazování dle zdroje: Steam = "Posted", ostatní = "Free Until"
- **Aplikace:** Obě místa - `/freegames` command a `send_free_games()` task (20:10 CET)

#### Vylepšení logo URL adres 🎯
- **Starý problém:** Imgur links byly zablokované/neplatné
- **Řešení:** Nahrazeny oficiálními CDN URL z epicgames.com, steampowered.com, playstation.com
- **Fallback:** Emoji loga v titulu (🟣 Epic, 🎮 Steam, atd.) - vždy viditelná

### ✨ Vylepšení UX

- Debug output v logu pro lepší diagnostiku STEAM sekce
- Čitelnější chybové zprávy při parsování Reddit postů
- Lepší viditelnost emoji log v embedu titulu

---

## [v2.6.6] – 2025-01-23

### ✨ Nové funkce

#### Steam Limited-Time Giveaways přes Reddit API 🎮
- **Zdroj:** `/r/FreeGameFindings` subreddit – veřejné Reddit API bez autentifikace
- **Filtrování:** Pouze příspěvky s `[Steam]` tagem, automatické vynechání `[psa]`, `[question]`, `[other]`, `[expired]`, `[ended]`
- **Engagement metrika:** Zobrazení upvotes a počtu komentářů (`👍 {upvotes} | 💬 {comments}`)
- **Limit:** Maximum 5 giveaways per výzva (anti-spam ochrana)
- **Časový údaj:** "Posted Xd/Xh/Xm ago" format

#### Filtrování Reviews u Steam Reddit 🔍
- **Skrytí Reviews pole** pro Steam Reddit zdroj (relevantní pouze pro Epic Games s % slevou a PS+ status)
- Podmíněné zobrazování: `if "reddit" not in source.lower()`

### 🔧 Bugfixy & Optimalizace

- Synchronizace Reviews pole across `/freegames` a `send_free_games()` task (20:10 CET)
- Konsistentní formátování cen přes všechny 3 zdroje
- Test utility `tools/test_steam_reddit.py` pro validaci Reddit integrace

### 📚 Dokumentace

- Aktualizováno: `README.md`, `FREE_GAMES.md`, verze pole v headeru
- Nový Steam Reddit zdroj zdokumentován v FREE_GAMES.md

---

## [v2.6.5] – 2025-01-22

### ✨ Nové funkce

#### Jednotný design embeda her zdarma 🎨
- **Synchronizace `/freegames` a automatického posílání** – Obě metody nyní používají identický formát
- **Lepší čitelnost polí:**
  - Price a Release Date **vedle sebe** (inline)
  - Reviews a Free Until **vedle sebe** (inline)
  - Obrázek umístěn **dolů** (full-width na konci)
- **PlayStation Plus články** – Všechny články v **jednom embedu** se seznamem odkazů
- **Odstraněno:** Supported Platforms pole (zbytečná informace)

### 🎯 Vylepšení

- Konzistentní vzhled napříč `/freegames` příkazem a automatickým odesílání (20:10 CET)
- Lepší organizace informací v embedech
- Čitelnější formátování pro Discord uživatele

---

## [v2.6.3] – 2025-01-22

### ✨ Nové funkce

#### Konsolidované zdroje her zdarma 🎮
- **Fokus na 3 stabilní zdroje:** Epic Games, Steam, PlayStation Plus
- Obrázky pro každou hru (Epic z keyImages API, Steam z header.jpg)
- Spolehlivost nad množstvím

#### Nový tool: `tools/free_games.py` 🛠️
- Komplexní nástroj pro testování platforem
- Detailní hlášení stavu jednotlivých zdrojů
- Export výsledků do JSON

### ❌ Odstraněno

- **GOG API** – Ztratila data (0 produktů), nepoužívat
- **Prime Gaming** – HTTP 404, Amazon endpoint není dostupný
- **Reddit r/FreeGames** – HTTP 403 Forbidden, anti-bot ochrana
- **IsThereAnyDeal** – HTTP 404, API endpoint byl odebrán

### 🔧 Bugfixy & Optimalizace

- Steam regex s DOTALL flag pro správné parsování nových řádků
- Odebráno 17 testovacích souborů
- source_status dict obsahuje jen 3 klíče: epic, steam, playstation
- Zmenšena bot.py o 152 řádků kódu

---

## [v2.6.2] – 2025-12-15

### ✨ Nové funkce

#### Free Games UI & Interactive Controls 🎮
- **Nový design her:** Každá hra má svůj embed s:
  - Obrázkem hry (z platformy API)
  - Tlačítky pro interakci (♥️ Wishlist, 📤 Share, 🔗 Otevřít)
  - Detaily: Cena, sleva do, platforma s logem
  - Barevné embedy dle zdroje (🟣 Epic, 🎮 Steam, 🎯 PlayStation, ⭐ GOG, 🔶 Prime Gaming)

- **Tlačítka na "🎵 Přehrávám":**
  - ⏭️ **Skip** – Přeskoč na další skladbu
  - ⏸️ **Pause/Resume** – Pozastavit/Obnovit přehrávání
  - 🔀 **Shuffle** – Zamíchat frontu skladeb

#### Prime Gaming Scraping ✅
- Implementován scraping Amazon Prime Gaming
- Fallback na Reddit r/FreeGames při selhání (detekce "One Gun Guy" atd.)
- Spolehlivé mapování na 🔶 Prime Gaming logo

#### Steam Free Games Filtr 🎮
- Vylepšený regex na vyhledávání skutečně bezplatných her
- Detekce ceny: `0,00 Kč`, `-100%`, `Free`, nebo prázdná (Steam skryje cenu)
- Automatické stažení obrázku z AppID: `https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{APP_ID}/header.jpg`

#### Auto-Send Free Games v 20:10 CET 📱
- Automatické odeslání až 12 her do kanálu
- Jednotlivé embedy s tlačítky (ne seznam v jednom embedu)
- Informativnější footer s detaily

### 🔧 Bugfixy & Optimalizace

- Epic Games parser teď sbírá: keyImage, originalPrice, effectiveDate
- Steam parser teď sbírá: obrázek z AppID
- Inteligentní mapování zdrojů (case-insensitive)
- Lepší error handling v bottonech (ephemeral responses)

### 📚 Dokumentace

- **NOVÝ SOUBOR:** `docs/FREE_GAMES.md` – Kompletní dokumentace Hry Zdarma
- Aktualizován README.md s v2.6.2 features

---

## [v2.6.1] – 2025-12-12

### ✨ Nové funkce

#### XP & Leveling Systém 🎮
- Nový command `/xp` pro zobrazení aktuální úrovně a XP
- XP odměny za hudební příkazy:
  - `/yt`, `/skip`, `/pause`, `/resume`, `/shuffle` – 1-2 XP s 20s cooldownem
- XP odměny za hlasovou aktivitu:
  - Automatické XP při vstupu do voice kanálu – 2-5 XP s 60s cooldownem
  - Bot musí aktivně přehrávat hudbu (anti-cheat ochrana)
- Persistent storage v `bot_data.json` – data přežívají restart
- Anti-cheat mechanismy:
  - Randomizované XP částky (nelze předpovídat farming)
  - Per-user cooldowny (brání spamování)
  - Ověření aktivní hudby (brání afk exploits)

#### Free Games Engine 3.0 – Opravy zdrojů 🎁
- ❌ **Odstraněno:** Ubisoft+ (bez veřejného API se strukturovanými daty)
- ❌ **Odstraněno:** Amazon Prime Gaming (vyžaduje autentizaci, nespolehlivé regex)
- ✅ **Přidáno:** IsThereAnyDeal API (spolehlivý agregátor s FREE filtrem)
- ✅ **Přidáno:** Reddit r/FreeGames feed (community-verified submissions, filtruje [F2P] permanentní hry)
- Výsledek: 4+ spolehlivé zdroje bez nutnosti autentizace

#### Anglické Příkazy 🌐
- Všechny slash commands převedeny na angličtinu pro universalitu:
  - `/yt`, `/skip`, `/pause`, `/resume`, `/stop`, `/leave`, `/queue`, `/shuffle`, `/voicetest`
  - `/verse`, `/bless`, `/biblicquiz`
  - `/xp`, `/freegames`, `/commands`, `/version`, `/diag`
  - `/setchannel`, `/config`
- Help texty a chybové zprávy zůstávají v **češtině**

### 🔧 Bugfixy & Optimalizace

- Opraveno XP storage – žádné duplikáty v bot_data.json
- Optimalizace voice event detekce – 1s delay pro ověření bot status
- Lepší error handling v `/freegames` – každý zdroj má vlastní try/except blok
- Cooldown tracking je efektivnější (per-user dictionary)

### 📚 Dokumentace

- Aktualizován README.md s v2.6.1 features
- Přidán CHANGELOG.md pro trackování verzí
- Zjednodušena dokumentace (odstraněny zastaralé verze)

### ⚠️ Breaking Changes

- Všechny příkazy nyní v angličtině – uživatelé musí aktualizovat `/yt` místo `/yt` (případně)
- Free games `/freegames` nyní bez Ubisoft+ a Prime Gaming
- Změna úložiště XP: všichni uživatelé začínají s 0 XP

### 🔄 Backward Compatibility

- Starý `bot_data.json` je automaticky migrován (XP data se resetují)
- Všechny starší konfigurace kanálů zůstávají funkční
- Bible verše a požehnání zůstávají v češtině

---

## [v2.6] – 2025-12-01

### ✨ Nové funkce

- Rozšířeno na 6 zdrojů free her (Epic, Steam, PlayStation, GOG, Ubisoft+, Prime Gaming)
- Per-source status reporting v `/freegames` embed (✅/❌)
- Robustnější error handling pro každý zdroj

### 🔧 Bugfixy

- Opraveno selhání `get_free_games()` když jeden zdroj selže
- Zlepšena cache validace (6 hodin TTL)

---

## [v2.5] – 2025-11-15

### ✨ Nové funkce

- `/setchannel <typ> <kanál>` – per-guild konfigurace kanálů
- `/config` – zobrazení aktuální konfigurace serveru
- Persistent config storage v `bot_data.json`

### 🔧 Bugfixy

- Opraveno hledání `požehnání🙏` a `hry_zdarma💵` kanálů
- Validace admin oprávnění v config příkazech

---

## [v2.4.1] – 2025-10-20

### ✨ Nové funkce

- YouTube playlist support – `/yt <playlist_url>` přidá všechny skladby
- `/shuffle` – náhodně zamíchá pořadí skladeb ve frontě
- Odhad času playlistu – zobrazuje celkový čas před přidáním
- Batch progress feedback – "⏳ Přidávám: 5/24 skladeb..."

### 🔧 Bugfixy

- Duplikát blocking na playlistech
- Zlepšena duplikát detekce v `/yt`

---

## [v2.4] – 2025-09-10

### ✨ Nové funkce

- Blokace duplikátních skladeb v frontě
- Odhad času fronty – `/queue` a `/yt` zobrazují zbývající čas
- Cachování doby trvání skladeb
- Rozšíření biblické kviz databáze na 32 otázek

### 🔧 Bugfixy

- Automatické čištění URL setu po přehrání
- Zlepšeno error handling v hudebních příkazech

---

## [v2.3.2] – 2025-08-05

### ✨ Nové funkce

- Multi-server thread-safety – guild-level locks
- Real-time herní statistiky bez race conditions
- `/profile [@user]` – zobrazení XP, TOP 5 her, rankingu
- Personalizovaná požehnání pro 54+ her
- Auto-role: 🎮 Gamer, 🌙 Night Warrior, ⛪ Weekend Crusader
- XP systém: 8 úrovní (🔰 Učedník → 👑 Apoštol)

### 🔧 Bugfixy

- Opraveno race condition v periodickém game tracking
- Zlepšeno error handling s JSON storage

---

## [v2.2] – 2025-06-15

### ✨ Nové funkce

- Herní tracking – bot sleduje co hráči hrají
- Automatické role při detekci herní aktivity
- Minihry: `/biblickykviz`, `/versfight`, `/rollblessing`

---

## [v2.1] – 2025-04-20

### ✨ Nové funkce

- Slash commands na `/yt`, `/verse`, `/bless` apod.
- Automatické ranní/večerní zprávy s biblickými verši
- Požehnání pro hráče (reaguje na `on_member_update` game status)

---

## [v2.0] – 2025-02-10

### ✨ Nové funkce

- Základní hudební přehrávání z YouTube (yt-dlp)
- Voice kanál support (FFmpeg)
- Bible verses API integraci
- Emoji reactions na různé akce

---

## [v1.0] – 2024-12-01

### ✨ Nové funkce

- Počáteční vydání
- Základní Discord bot s prefix commands
- Jednoduchá hudba a verše

---

## 📝 Vydavatelské poznámky

### v2.6.1 – Co se chystá?

Tato verze se zaměřuje na:
- ✅ Spolehlivost free games engine (oprava nesprávných API)
- ✅ Přidání XP systému pro engagement
- ✅ Internacionalizace příkazů (English commands)

### Jak přispět?

Máte bug report nebo nápad? Napište do [GitHub Issues](https://github.com/horakbrand/Chatbot-discord-JESUS/issues) nebo mrkněte do [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

### Kompatibilita (v3)

- **Python:** 3.11+ (Raspberry Pi OS Bookworm; nové yt-dlp starší Python nepodporuje)
- **discord.py:** 2.7.1+ (`discord.py[voice]`)
- **Node.js:** 22+ (pro yt-dlp)
- **Systém:** Raspberry Pi OS / Linux (produkce). Na Windows/macOS jen vývoj a testy.

---

**Poslední aktualizace:** 2026-12-22
**Maintainer:** Matěj Horák (horakbrand)
