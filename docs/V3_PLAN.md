# ✝️ Ježíš Bot v3 „Genesis" – plán, stav a předávací dokument

Tenhle dokument je **jediný zdroj pravdy** o přepracování z v2.8.3 na v3.0.0. Je napsaný tak,
aby šlo navázat na jiném počítači (nebo v nové konverzaci s Claudem) bez jakéhokoli dalšího
kontextu. Když se něco rozhodne nebo dodělá, zapiš to sem.

**Stav k 26. 12. 2026: v3 je v `main` (PR #1, tag `v3.0.0`), na Pi běží 3.0.2 (`2c5e93a`). Rozdělané: jazyková revize a oprava detekce her u požehnání, necommitnuté.**

- **Fáze 1 běží na Raspberry Pi** od 21. 12. a uživatel ji otestoval (sekce 8.5).
- Commity uživatele: úklid příkazů `ca30d96`, uvítací karta `fdda26e`, statistiky a novinky `96e1f1e`.
- **Od 22. 12. večer se pracuje v `main`** (uživatel: „už do main“), `v3-redesign` je hotová.
- **3.0.2 (`2c5e93a`, nasazené na Pi):** stav z Medalu („Left 4 Dead 2 with Medal“) je pořád stejná hra: žádné
  druhé požehnání, hodiny ke stejné hře, staré záznamy se při startu jednou sloučí (rozhodnutí 22. 12.).
- **3.0.1 (`eaaf700`, `3d03ef2`, nasazené na Pi):** odehrané hodiny a požehnání ke hrám platí pro **všechny**, přepínače
  🎮 Sledování her a 🙏 Požehnání z `/soukromi` zmizely, zůstalo oznámení levelu
  (uživatel: „na to soukromí ser… chci, aby to počítalo všechny“, „myslel jsem i požehnání“).
- **Nasazené na Pi (5ccc92c), v Discordu zatím nevyzkoušené:**
  - fáze 4: **karta profilu** a **liturgické barvy** (11.2);
  - fáze 3: **`/minihra`** (vers, kniha, citat, sibenice) a **`/squadup`** (10.1, 10.2);
  - fáze 2: **samooprava yt-dlp**, hlášení nasazené verze a pádů, čisté vypnutí na SIGTERM,
    **`scripts/install-node.sh`**, `/diag` (9.1–9.5);
  - fáze 5: **hry zdarma v2** (obchody, role k označení, itch.io, „brzy zdarma“), CI, dokumentace
    včetně zásad soukromí a podmínek, `__version__ = "3.0.0"` (12.3).
- **Zrušené:** zeď modliteb (`/prosba`), **`/mojedata`** (uživatel: „moje data… nechci“) a
  **`/modlitba`** (uživatel: „modlitba je zbytečná“). Text uvítání se nenastavuje, je pevný.
  O data a jejich smazání se žádá e-mailem (privacy-policy.md).
- **Bot běží jen na Raspberry Pi**, na počítači se jen pouštějí testy (uživatel: „je to hlavně
  nutný, aby to bylo na raspberry pi, nejede to na kompu“).
- Nasazování je přes **`git push` na Pi** (`scripts/deploy.sh`), ne po každém commitu (sekce 4.1).
- **26. 12. (necommitnuté):** jazyková revize textů bota a dokumentace (deník v sekci 3), bez záznamu v novinkách. Oprava detekce her u požehnání (`presence.py`).
- Testy: **250 prošlo** (`pytest`), lint čistý (`ruff`).

---

## 0. Jak navázat (na jiném počítači)

### 0.1 Kód

```bash
git fetch origin
git checkout main                 # v3 je od 22. 12. v main (v3-redesign je hotová)
git log --oneline -5              # poslední commity v3 (viz stav nahoře)
```

Když poslední commit v3 chybí, uživatel ho ještě nepushnul z původního počítače.

### 0.2 Vývojové prostředí (Windows/Linux/macOS, Python 3.9+; vyvíjeno na 3.13)

```bash
python -m venv .venv
.venv/Scripts/activate            # Windows (Git Bash: source .venv/Scripts/activate)
source .venv/bin/activate         # Linux/macOS
pip install -r config/requirements-dev.txt
pytest -q                         # musí projít všech 250 testů
ruff check jesusbot tests tools/export_v2.py bot.py
```

- Testy nepotřebují síť ani Discord token.
- Na Windows nastav `PYTHONIOENCODING=utf-8`, jinak konzole cp1250 padá na české znaky
  a emoji (UnicodeEncodeError).

### 0.3 Kde jsme skončili a co dál

1. ~~Fáze 1 – commit, nasazení, ověření v Discordu~~ ✅ 21. 12.
2. ~~Úklid příkazů~~ ✅ `ca30d96` · ~~uvítací karta~~ ✅ `fdda26e` · ~~statistiky a novinky~~ ✅ `96e1f1e`.
3. ~~Zbytek fází 2–5~~ ✅ napsané 22. 12. večer (stav nahoře).
4. ~~Commit a nasazení 3.0.2~~ ✅ (`2c5e93a`, na Pi běží, záloha `pre-medal` z 22. 12.).
   **Teď (26. 12.):** uživatel commitne jazykovou revizi a opravu požehnání (návrhy zpráv v konverzaci).
   - Po startu v logu: „Medal: sloučeno N záznamů“ (jen když v DB „… with Medal“ bylo), záloha
     `jesusbot-…-pre-medal.db`. V 📣 Novinky přijde záznam `2026-12-22-medal`.
   - ✅ **Node.js 22** na Pi je v `/opt/discordbot/nodejs` (bez sudo, `NODE_PREFIX`), bot ho bere
     z `YTDLP_JS_RUNTIME` v `.env` (9.3).
   - Volitelně do unit souboru na Pi `RestartPreventExitStatus=2 3 4` (8.4).
5. **Ověřit v Discordu** podle seznamů 11.1, 11.2, 10.3, 12.1, 12.2, 12.4 a 9.6.
6. ✅ **Vydání:** v3 je v `main` (PR #1), tag `v3.0.0`. Zbývá v Developer Portalu doplnit URL
   zásad a podmínek (docs/INSTALL.md, krok 5).
7. Otevřené (nic nehoří): bezpečnější nasazení přes `releases/<sha>/` (9.2), kontrola drsných hlášek
   uživatelem (10), staré role z v2 na serveru smaže správce ručně.

---

## 1. Pravidla spolupráce

- **Jazyk:** česky, neformálně (tykání). Texty bota taky česky.
- **Commity dělá uživatel sám.** Claude necommituje ani nepushuje. Po dokončení fáze nebo většího
  kroku jen ohlásí, co je hotové, a navrhne commit zprávu (končí řádkem `Co-Authored-By`).
- **Větev:** od 22. 12. všechno do `main` (předtím `v3-redesign`, sloučená v PR #1).
- **Nasazování:** `scripts/deploy.sh` (nebo `git deploy`) pošle commit přes `git push` do repa na Pi,
  to ho zkontroluje a nasadí (sekce 4.1). **Commit sám nic nenasazuje.** Bot si kód sám nestahuje.
- **Data se nesmí rozbít** (viz sekce 5).
- **Bot běží jen na Raspberry Pi** (sekce 4). Na počítači se jen vyvíjí a pouštějí testy. Všechno
  musí jít na Pi: Bookworm, 32bit armhf, Python 3.11, bez sudo pro uživatele `discordbot`.
- **Postupovat po krocích:** nejdřív dodělat rozdělané, teprve pak další věci.
- **Bot nesmí být otravný:**
  - automatické zprávy mají limity, noční klid a jdou vypnout;
  - chyby a nastavení vidí jen ten, kdo příkaz zadal (ephemeral);
  - nikoho zbytečně nezmiňuje.
- **Role:** bot **nesmí rozdávat žádné role** kromě volitelné role pro nováčky z `/nastaveni`
  (rozhodnutí uživatele 21. 12. 2026). Role nevytváří.
- **Nastavení** se dělá v panelu jako u bota Šafáře (sekce 6.8). Žádné příkazy s desítkou parametrů.
- **Novinky:** s každou změnou, kterou členové uvidí, přidá Claude záznam **na začátek**
  `NEWS` v `jesusbot/news.py` (nadpis + pár odrážek, bez technických slov, `id` se už nemění).
  Bot ho po nasazení pošle sám (12.2). Do vydání v3 se doplňuje jediný záznam `2026-12-22-v3`
  (poprvé se na server posílá jen nejnovější záznam, druhý by přehled v3 schoval).
- Testy nesmí sahat na síť. Parsery se testují na vzorcích (`tests/test_services.py`).

---

## 2. Stav fází

| Fáze | Obsah | Stav |
|---|---|---|
| 1 | Základ: struktura, SQLite + převod dat, logy, opravy #1–#8, panel nastavení, role pro nováčky | ✅ hotovo, běží a ověřeno na Pi |
| 2 | Hudba a samooprava: přehrávač, samooprava yt-dlp na Pi, Node 22, kontrola před nasazením | ✅ napsané (9), nevyzkoušené na Pi |
| 3 | Obsah víry: verše, požehnání, katalog her, kvíz v2, minihry, `/squadup` (`/modlitba` zrušená) | ✅ napsané (10), minihry nevyzkoušené |
| 4 | Vzhled: uvítací karta, karta profilu, liturgické barvy (zeď modliteb zrušená) | ✅ napsané (11), nevyzkoušené |
| 5 | Dokončení: hry zdarma v2, statistiky, novinky, dokumentace, CI, vydání v3.0.0 (`/mojedata` zrušené) | ✅ v `main` (PR #1), tag `v3.0.0` |

---

## 3. Rozhodnutí (deník)

| Datum | Rozhodnutí | Proč / poznámka |
|---|---|---|
| 21. 12. | Všechno do větve `v3-redesign` | zadání uživatele |
| 21. 12. | Po krocích, data se nesmí rozbít, musí běžet na Pi | zadání uživatele |
| 21. 12. | Commity dělá uživatel | zadání uživatele |
| 21. 12. | Bible kralická (BKR) | volné dílo; výchozí volba, uživatel neodporoval |
| 21. 12. | Tón hlášek: `cisty` / `drsny`, výchozí `drsny` | drsný = chování v2; `cisty` bere jen slušné hlášky, `drsny` obojí |
| 21. 12. | Požehnání ke hrám 1× denně na hráče, limit 15/den/server, noční klid 22–8 | proti otravování; mění se v `/nastaveni` |
| 21. 12. | yt-dlp se na Pi aktualizuje sám (pip), `AUTO_UPDATE_YTDLP=true` | YouTube se mění často, bez toho hudba časem přestane jít |
| 21. 12. | Kód bota na Pi posílá **post-commit hook z počítače uživatele**, bot si kód nestahuje. Klíče `BOT_UPDATE_MODE` a `UPDATE_BRANCH` zrušené. | uživatel: „není to vázané na git. I když by v budoucnu mohlo, ale teď to tak není" |
| 21. 12. | XP globální na uživatele, žebříčky filtrované na členy serveru | jako v2, bez rozdělení dat |
| 21. 12. | Hry zdarma po upgradu bez předplnění „už posláno" | 1 duplicitní zpráva po přechodu je OK |
| 21. 12. | Svátky jmen vynechány | málo užitku, hodně dat |
| 21. 12. | Uživatelovy hlášky ke hrám (46 her + KCD-MP) doslova v `games.json` | zadání uživatele |
| 21. 12. | **Žádné role za hraní.** Bot nevytváří ani nepřiděluje role (v2 vytvářela Gamer, Hardcore Gamer, No Lifer, Collector, Night Warrior, Weekend Crusader). Jediná výjimka: volitelná role pro nováčky. | zadání uživatele; existující role z v2 na serverech zůstanou, bot na ně nesahá |
| 21. 12. | Nastavení serveru jen v panelu `/nastaveni` (jako bot Šafář); `/config` a `/setchannel` z v2 zrušené; osobní nastavení je `/soukromi` | zadání uživatele „nastavení chci jako v discordbot-KCDII-RP" |
| 21. 12. | Hudba má teď nízkou prioritu | uživatel: „jestli hudba přestane jít, tak bych si na to teď vykašlal" |
| 21. 12. | **Nasazování přes `git push` do bare repa na Pi** (větev `live`, `scripts/deploy.sh`) místo post-commit hooku. Starý hook vypnutý. | uživatel: „jak chceš, co bude lepší“. Commit ≠ nasazení, kontrola nad kopií dat před nasazením, na Pi historie nasazení a návrat jedním příkazem. Pi nepotřebuje přístup na GitHub. |
| 21. 12. | **Zrušené příkazy:** `/verse` (i se sérií veršů), `/bless`, menu 🙏 Požehnat, `/rollblessing`, `/versfight`. Z dvojice `/help` × `/commands` zůstává **`/help`**. | uživatel: „smazat zbytečné commandy/funkce“. `/help` je název, který lidi zkusí první. Požehnání ke hrám (automatické) zůstává. Série z v2 zůstává v DB (`users.streak_*`) kvůli exportu do v2, bot ji nezobrazuje. Test `test_removed_v2_commands_stay_removed` hlídá, že se nevrátí. |
| 22. 12. | **Uvítací karta** přijde ve stejnou chvíli jako role pro nováčky (při ověření pravidel až po odsouhlasení), max. 10 uvítání a 10 rozloučení za 10 min na server | kdo pravidla neodsouhlasí, toho bot nevítá ani se s ním neloučí; limit proti nájezdům |
| 22. 12. | Obrázky ze Šafáře (`vitej.jpg`) se nepoužijí – jsou s motivem Nebákova. Karta jde bez obrázku, vlastní se dá přidat do `jesusbot/assets/` | Claude rozhodl; uživatel může dodat vlastní obrázek |
| 22. 12. | **Zeď modliteb (`/prosba`) se nedělá.** Kód zahozený před commitem, tabulky `prayer_*` zůstávají prázdné ve schématu v1, klíč `channel.prayer` smazaný | uživatel: „to je blbost, na to se vykašli… to nikdo nepoužije, udělej jen server stats“ |
| 22. 12. | Statistiky z v2 (skladby, XP, hodiny) se jednou připíšou **jedinému** serveru z v2; s víc servery nebo změněným `bot_data.json` ne | v2 měla čísla jen společná; na Pi byl ve v2 1 server. Globální čísla i export do v2 beze změny |
| 22. 12. | **Novinky** jako u Šafáře (`jesusbot/news.py`), ale **nikoho neoznačí** a v nočním klidu počkají do rána | uživatel: „novinky… stejně jako šafář, klidně bez označení“ |
| 22. 12. | „Dodělej vše“: minihry a `/squadup` se dělají (otevřená otázka z fáze 3 tím uzavřená) | uživatel: „Dodělej vše a pak kompletně aktualizuj dokumentaci“ |
| 22. 12. | **Hodiny a požehnání pro všechny.** Klíče `tracking` a `blessings` z `USER_DEFAULTS` pryč, `presence.py` je nečte, `/soukromi` má jen oznámení levelu. Požehnání řídí jen správce (`blessings.mode`, limit, noční klid). Dřív uložené `false` zůstanou v `user_settings` bez účinku. Kdo nechce, nesdílí hru v Discordu (zásady soukromí). Verze 3.0.1 | uživatel: „na to soukromí ser… chci, aby to počítalo všechny“, „myslel jsem i požehnání“ |
| 22. 12. | **`/modlitba` zrušená** i s `prayers.json` a XP za modlitbu (v gitu zůstává). Na ranní a večerní verš to nemá vliv | uživatel: „modlitba je zbytečná“ |
| 22. 12. | **Text uvítání je pevný**, v panelu se nenastavuje (zmizelo ✏️ Upravit text). Jen nadpis a krátký pozdrav (delší verze s tipy a veršem byla „moc dlouhá“). Starý klíč `welcome.message` se už nečte; kdyby ho někdo stihl uložit, zůstane v DB bez účinku | uživatel: „text uvítání není potřeba nastavovat, bude to fixní“, „ne tak dlouhý… stačí první odstavec“ |
| 22. 12. | **`/mojedata` se nedělá** (napsané a hned smazané). Přístup k datům a smazání jen na požádání e-mailem | uživatel: „moje data… nechci“ |
| 22. 12. | **Bot běží jen na Raspberry Pi**, dokumentace je psaná pro Pi, počítač jen na testy | uživatel: „je to hlavně nutný, aby to bylo na raspberry pi, nejede to na kompu“ |
| 22. 12. | Repo je **`horakbrand/Chatbot-discord-JESUS`** (`Braska-botmaker/…` na něj jen přesměrovává). `REPO_URL`, README i odkazy sjednocené; autor Matěj Horák (horakbrand), kontakt `horakmat@email.cz` (už byl v repu) | ověřeno přes GitHub API; uživatel: „mysli na informace, které máš o mně – horakbrand“. Soukromý e-mail z účtu se nikam nepíše |
| 22. 12. | Minihry: jedna skupina `/minihra`, každá hra = jedna upravovaná zpráva s 🔁 Další, `skupina` pro celý kanál, XP jen z prvních 3 výher denně. Šibenice: 24 písmen bez diakritiky (A odkryje i Á) + „Celé slovo“ = 25 tlačítek | limit 25 tlačítek na zprávu; Q a W v obsahu nejsou |
| 22. 12. | `/squadup`: stav v `meta.squad:<zpráva>`, tlačítka jako DynamicItem (fungují po restartu), 1 otevřená parta na člověka a server, zavře se po zaplnění nebo po 2 h, nikoho neoznačí | pravidlo „žádné zbytečné zmínky“ |
| 22. 12. | Hry zdarma: roli k označení vybírá správce (bez výběru nikoho neoznačí), bot ji nikomu nedává; „brzy zdarma“ jen jako řádek v přehledu | plán 12.3; pravidlo o rolích a otravování |
| 22. 12. | Samooprava yt-dlp: stable → nightly, restart až nikdo neposlouchá (max. 2 h), po restartu zkušební video; jen balíček yt-dlp, nikdy kód bota | plán 9.1 |
| 22. 12. | CI na Pythonu **3.11 a 3.13** (ne 3.9): nové yt-dlp na 3.9/3.10 nejde nainstalovat | `requires-python` zůstává 3.9 (kód je kompatibilní), závislosti chtějí 3.11 |
| 22. 12. | `__version__ = "3.0.0"`, `RELEASE_DATE = "2026-12-22"` ještě před testem na Pi | uživatel: „dodělej vše“. Opravy po testu půjdou jako 3.0.1 |
| 22. 12. | **Medal (3.0.2):** „X with Medal“ = hra X. Vlastní detekce Discordu má přednost, samotný „Medal“ není hra, „Medal of Honor“ zůstává. Staré „… with Medal“ v `game_hours` a `daily_games` se při startu jednou sloučí (záloha `pre-medal`), bez nové migrace, schéma v1 → jde vrátit 3.0.1 | Medal přepisuje stav hry, bot pak dával druhé požehnání a hodiny zvlášť |
| 26. 12. | Jazyková revize textů (`JESUS-jazykova-revize.md`, 484 z 499 návrhů): příkazy, panely, hlášky, kvíz, dokumentace, instalátory. Bez nového záznamu v `NEWS` a bez přepisu starých novinek | uživatel: „do novinek dnes nic nepiš“, dnes jen opravy a malé změny; staré novinky už odešly |
| 26. 12. | **Požehnání ke hrám:** bot bere všechny současné aktivity „hraje“ (`playing_games`), nově spuštěná hra se neschová za VS Code/Blender; hodiny jdou naposled spuštěné hře. Cooldown a denní počítadlo se zapíšou až po odeslání zprávy | data z Pi: všech 18 nepožehnaných her bylo v nočním klidu (uživatel ho na serveru vypnul); tyhle dvě chyby šly najít jen v kódu |

---

## 4. Raspberry Pi

- **Produkce (ověřeno 21. 12. 2026):**
  - Raspbian GNU/Linux 12 (**Bookworm**), jádro `aarch64`, ale **32bit userland (armhf)**
    (`getconf LONG_BIT` = 32), 3,7 GB RAM, SD karta 29 GB (45 % plná);
  - **Python 3.11.2**, Node.js **18.20.4** (`/usr/bin/node`), FFmpeg 5.1.9, git 2.39.5;
  - od 22. 12. i **Node.js 22** v `/opt/discordbot/nodejs`, bot ho bere z `YTDLP_JS_RUNTIME` v `.env`;
  - uživatel `discordbot` (domov `/opt/discordbot`), sudo bez hesla **jen** na
    `systemctl restart discordbot` a `journalctl -u discordbot*`. Cokoli dalšího se sudo chce heslo.
- **Služba na Pi** (jiná než z `scripts/install.sh`!):
  - kód i data v **`/opt/discordbot/app/`** (`bot.py`, `.env`, `bot_data.json`, `storage/`);
  - venv `/opt/discordbot/.venv/`;
  - `ExecStart=/opt/discordbot/.venv/bin/python /opt/discordbot/app/bot.py`, `Restart=on-failure`,
    `RestartSec=5`, `ProtectSystem=full`, `ProtectHome=true`;
  - `RestartPreventExitStatus` zatím **není** (potřebuje sudo s heslem, viz 8.4).
- **Pozůstatky na Pi** (nevadí, jen pro přehled): `app/.git` a `/opt/discordbot/.git` jsou prázdné
  repozitáře bez commitů, `app/bot.py.bak_*`, `app/requirements.txt` (v2), `app/quick_rpi_diag.py`,
  složky `venv/` a `venvsource/`. Záloha v2 před přechodem: `/opt/discordbot/pred-v3-20261221-233533/`.
- **Python:**
  - minimum bota je 3.9;
  - nové yt-dlp potřebuje 3.11+, `/diag` na starší verzi upozorní;
  - kód nesmí používat nic novějšího než 3.9: všude `from __future__ import annotations`,
    v signaturách příkazů `Optional[...]` (discord.py anotace vyhodnocuje), žádné `match`.
- **JS runtime pro yt-dlp:**
  - aktuální yt-dlp chce Node 22+ nebo Deno 2.3+;
  - Node 18 bot pořád předá yt-dlp (lepší starý runtime než žádný) a `/diag` ukáže varování;
  - Deno pro armhf neexistuje;
  - Node 22 má oficiální build `linux-armv7l` (Pi 2/3/4/5); Pi 1 a Zero (ARMv6) mají jen
    neoficiální buildy na unofficial-builds.nodejs.org;
  - náhradní možnost je QuickJS (`qjs`), bot ho umí najít.
- **SD karta:** zápisy jdou do SQLite (WAL) po dávkách. Hodiny her se zapisují 1× za 5 min
  jednou transakcí a nastavení se drží v paměti.
- **SQLite na Bookworm** je 3.40 (UPSERT potřebuje ≥ 3.24, OK).
- **Instalace balíčků na armhf:** `yt-dlp[default]` tahá i `brotli` a `pycryptodomex`. Raspberry
  Pi OS bere hotové balíčky z piwheels; jinak se kompilují (pomalé, ale jednorázové).

### 4.1 Jak se kód dostane na Pi (`git push`)

**Dřív (v2):** post-commit hook v `.git/hooks/post-commit` na počítači uživatele. Po commitu, ve kterém
se změnil `bot.py` (v jakékoli větvi), ho poslal `scp` do `/opt/discordbot/app/bot.py` a restartoval
službu. Nic nemazal, `pip install` nespouštěl. Pro v3 by nefungoval (poslal by jen spouštěč bez
`jesusbot/`) a commit v `main` by na Pi vrátil v2 nad daty z v3. **Je vypnutý**
(`.git/hooks/post-commit.v2-vypnuto`).

**Teď:** na Pi je bare repo `/opt/discordbot/repo.git`. Nasazuje se větev **`live`** – ukazuje vždy
na to, co na Pi běží.

```bash
scripts/deploy.sh            # nasadí aktuální commit (HEAD); totéž: git deploy
scripts/deploy.sh v2.8.3     # nasadí jakoukoli větev / tag / commit – i starší (návrat zpět)
```

Skript udělá `git push --force pi <commit>:live`. Na Pi pak proběhne:

1. **`pre-receive`** (kontrola – když selže, push se odmítne a na Pi se **nic nezmění**):
   - commit nesmí obsahovat `.env`, `bot_data*.json`, `cookies.txt`, `storage/`, `.venv/`;
   - kód se rozbalí do dočasné složky (`git archive`);
   - když se změnil `config/requirements.txt` od posledního úspěšného `pip install`
     (`/opt/discordbot/.deploy/requirements.sha256`), spustí se `pip install -r`;
   - **`selftest.py`**: start bota bez Discordu nad **kopií živých dat** – načte obsah, převede /
     zmigruje kopii databáze, načte všechny moduly (jako `tests/test_bot.py`);
   - verze bez `jesusbot/` (v2): jen kontrola syntaxe, a odmítne se, když jsou v
     `storage/jesusbot.db` novější data než v `bot_data.json` (nejdřív `tools/export_v2.py --replace`).
2. **`post-receive`** (nasazení):
   - `git checkout -f live` do `/opt/discordbot/app` – přepíše a smaže jen soubory, které jsou
     v gitu; data (v `.gitignore`) zůstanou;
   - zápis do `/opt/discordbot/.deploy/history.log`;
   - `sudo systemctl restart discordbot` a čekání až 2 min na „Bot je přihlášen“; vypíše log startu.
     Když se bot nepřihlásí, vypíše příkaz pro návrat na předchozí verzi. **Sám nic nevrací.**

Hooky jsou v repu ve `scripts/pi-hooks/`. Na Pi je nahraje **`scripts/deploy-setup.sh`**
(jednorázově, a znovu po každé změně hooků). Ten zároveň přidá remote `pi`
(`discordbot@raspberrypi.local:/opt/discordbot/repo.git`), `core.sshCommand` s klíčem
`~/.ssh/id_ed25519_raspberrypi`, alias `git deploy` a vypne starý post-commit hook.
Na jiném počítači stačí mít ten SSH klíč a spustit `scripts/deploy-setup.sh`.

- Nasazuje se **jen commitnutý kód** – necommitnuté změny na Pi nedojdou (skript na ně upozorní).
- Co běží: `git ls-remote pi live`, historie: `cat /opt/discordbot/.deploy/history.log` na Pi.
- `selftest.py` sahá na vnitřní API bota (`JesusBot`, `setup_hook`, `failed_extensions`,
  `_async_setup_hook` z discord.py). Když se změní, uprav ho a spusť znovu `deploy-setup.sh`.

Další možná vylepšení (fáze 2, sekce 9.2): nasazení do `releases/<sha>/` s přepnutím odkazu,
hlášení nové verze do log kanálu, boot guard.

---

## 5. Bezpečnost dat (platí pro všechny fáze)

1. **`bot_data.json` z v2 se nikdy nepřepisuje ani nemaže.**
   - Při prvním startu v3 se jednou převede do `storage/jesusbot.db` v jediné transakci
     (`core/legacy.py: ensure_imported`).
   - Po převodu se výsledek porovná s originálem. Když nesedí, transakce se vrátí a bot se
     **nespustí** (exit 4) – radši nic, než poškozená data.
   - Úspěšný převod si bot poznamená v `meta.legacy_import`, takže proběhne jen jednou.
2. Když je `bot_data.json` poškozený, použije se `bot_data_backup.json` (záloha z v2). Když jsou
   rozbité oba, bot se nespustí.
3. Vadné položky (rozbitá XP, nesmyslné ID) se přeskočí a vypíšou do logu i do `/diag`.
4. **Zálohy databáze** v `storage/backups/`:
   - před každou migrací schématu `jesusbot-…-pre-…db` – ty se nikdy nemažou;
   - denní ve 4:30;
   - po startu, pokud dnešní chybí (Pi bývá vypnutý);
   - drží se 14 běžných záloh.

   Kopie původního JSON je v `storage/backups/legacy/`.
5. Týdenní statistiky se před nulováním archivují do `meta.weekly_archive:<týden>` (26 týdnů).
6. **Cesta zpět na v2:**
   - `python tools/export_v2.py` uloží export do `storage/export/`;
   - `--replace` přepíše `bot_data.json` a původní si předtím zazálohuje.

   Formát je přesně v2.8.3 včetně jmen levelů.
7. Databáze má verzi schématu (`PRAGMA user_version`). Starší kód odmítne novější databázi
   (exit 4) místo toho, aby ji poškodil.

---

## 6. Architektura

### 6.1 Soubory

```
bot.py                     spouštěč (jen stdlib) → jesusbot.launcher.main(); systemd volá tenhle soubor
jesusbot/
  __init__.py              __version__ ("3.0.0"), CODENAME, RELEASE_DATE, AUTHOR, REPO_URL – jediné místo s verzí
  __main__.py              python -m jesusbot
  launcher.py              .env → logování → JesusBot → run; exit kódy; restart přes os.execv; bootguard
  core/
    config.py              Config z .env (DATA_DIR, TIMEZONE, OWNER_IDS, YTDLP_*, AUTO_UPDATE_YTDLP…)
    logs.py                formát logů, rotované soubory (LOG_FILE), recent_problems() pro /diag
    db.py                  SQLite: migrace, zálohy, Database (async obal, jedno vlákno), meta/counters/cooldowns
    legacy.py              převod z bot_data.json (import + ověření) a export zpět do v2
    settings.py            GUILD_DEFAULTS, USER_DEFAULTS, Settings (cache v paměti + zápis do DB)
    permissions.py         kontroly oprávnění kanálů a bezpečnosti role pro nováčky
    xp.py                  levely (25·n·(n+1) XP), REWARDS + cooldowny podle zdroje XP
    calendar.py            časová zóna, Velikonoce, advent, liturgická období a barvy (liturgical_color), svátky, noční klid
    ui.py                  barvy, season_color(), embed(), respond(), progress_bar, fmt_*, plural (česká množná čísla)
    bootguard.py           storage/state/boot.json – pozná pád před naběhnutím, po startu ho nahlásí
    bot.py                 JesusBot: setup_hook, sync příkazů, SIGTERM, award_xp, bump, guild_channel, notify_admins, restart
  cogs/
    admin.py               /help /version /diag (+ tlačítko Aktualizovat yt-dlp pro vlastníka), denní záloha, XP za příkazy
    setup_panel.py         /nastaveni (panel správce), /soukromi (panel člena)
    welcome.py             role pro nováčky, uvítací karta, rozloučení (po připojení / po odsouhlasení pravidel)
    music.py               přehrávač, fronta, panel s tlačítky, obnova po restartu
    faith.py               ranní a večerní zprávy s veršem
    presence.py            požehnání při spuštění hry, měření hodin, XP za voice, rotace statusu
    games.py               /biblicquiz
    minigames.py           /minihra vers | kniha | citat | sibenice (RoundMaker, Hangman – čisté funkce)
    squad.py               /squadup – parta na hraní (DynamicItem tlačítka, stav v meta)
    stats.py               /profile (karta profile_view) /leaderboard /serverstats /weeklysummary, nedělní souhrn, levely
    freegames.py           /freegames, denní přehled (obchody a role podle serveru)
    news.py                novinky o botovi do kanálu 📣 Novinky (obsah v jesusbot/news.py)
    maintenance.py         samooprava yt-dlp, hlášení nasazené verze a pádů (po startu)
  news.py                  NEWS – novinky pro členy, nejnovější nahoře (rozesílá cogs/news.py)
  assets/                  vitej.jpg / vitej-zima.jpg pro uvítací kartu (nepovinné, README.md)
  services/
    ytdlp.py               yt-dlp: hledání JS runtime, volby, třídění chyb, české hlášky
    freegames.py           Epic API, GamerPower (Steam, GOG, itch.io), PS blog RSS – čisté parsery + aiohttp služba
    updater.py             pip install -U yt-dlp[default] (stable / nightly) v podprocesu, zjištění verze
  content/
    __init__.py            načítání a validace obsahu (ContentError = bot se nespustí, exit 3), hledání her
    *.json                 verses, blessings, games, quiz, quotes, words
tests/                     pytest (conftest.py má vzorová v2 data LEGACY_SAMPLE)
tools/
  build_verses.py          generátor verses.json z BKR
  export_v2.py             export dat zpět do bot_data.json
  rpi_voice_diagnostics.py diagnostika voice na Pi (z v2)
scripts/                   install.sh (nová instalace na Pi), install-node.sh (Node 22), deploy.sh, deploy-setup.sh, pi-hooks/
.github/workflows/ci.yml   ruff + pytest na Pythonu 3.11 a 3.13
storage/                   (v .gitignore) jesusbot.db, backups/, state/ (boot.json, yt-dlp cache), logs/, content/, export/
```

### 6.2 Start bota

1. `bot.py` → `launcher.main()`:
   - kontrola Pythonu, `load_config()`, `setup_logging()`;
   - bez tokenu skončí s exit 2.
2. `JesusBot(config)` načte obsah. Rozbitý JSON znamená `ContentError` a exit 3.
3. `bot.run()` → `setup_hook()`:
   1. `ensure_dirs`;
   2. `db.connect()` (migrace plus záloha před migrací);
   3. `legacy.ensure_imported`;
   4. `settings.load`;
   5. načtení `EXTENSIONS` – rozbitý cog nespadne celý bot, chyba se uloží do
      `bot.failed_extensions` a ukáže v `/diag`;
   6. `_sync_commands` – sync na Discord jen při změně, hash v `meta.command_hash`;
   7. obsluha SIGTERM → `close()` (čisté vypnutí při `systemctl stop/restart`, jen na Linuxu).
4. `on_ready` proběhne jen poprvé, další jsou reconnecty. Vyšle událost `jesus_ready`:
   hudba obnoví frontu, `maintenance` nahlásí pád před startem (`bootguard.mark_ready`), novou
   verzi (`meta.last_version` + výňatek z CHANGELOGu) a výsledek aktualizace yt-dlp.
   Launcher předtím volá `bootguard.mark_start`, po čistém konci `mark_stopped`, při výjimce `mark_crash`.
5. Restart: `bot.request_restart(důvod)`:
   - `close()` nejdřív odpojí cogy, hudba si v `cog_unload` uloží frontu;
   - pak se zavře databáze;
   - launcher nakonec proces nahradí přes `os.execv`, takže systemd vidí pořád stejné PID.

**Exit kódy:**

- 0 = konec;
- 1 = starý Python;
- 2 = token nebo intenty;
- 3 = obsah;
- 4 = převod dat nebo novější databáze.

Systemd unit z nového `install.sh` má `RestartPreventExitStatus=2 3 4`.

### 6.3 Konvence v kódu

- Do DB jen přes `bot.db` (async, jedno vlákno):
  - `execute`, `fetchone`, `fetchall`, `fetchval`;
  - `transaction(fn)` – víc zápisů atomicky;
  - `run(fn)`;
  - `meta_get/set`, `counter_add/get`, `cooldown_left/set`.
- Nastavení jen přes `bot.settings`:
  - čtení `guild(gid, key)`, `user(uid, key)`, `channel_id(gid, kind)`, `role_id(gid, key)`;
  - zápis `set_guild`, `set_user` – hodnota `None` smaže klíč a platí zase výchozí.
- XP jen přes `bot.award_xp(user_id, reason, amount=?, guild=?)`. Při novém levelu vyšle událost
  `jesus_levelup` a oznámí ho `stats.py`.
- Statistiky přes `bot.bump(guild_id, key)` (globálně i za server).
- Kanál podle typu: `bot.guild_channel(guild, kind)`. Bere nastavený kanál, jinak dohledá kanál
  podle jména z v2 (`požehnání🙏`, `hry_zdarma💵`).
- Odpovědi:
  - `core/ui.respond()`;
  - chyby `respond_error()` (vždy ephemeral);
  - embed přes `embed(title, desc, color)`, patička `✝️ Ježíš Bot`.
- Panely nastavení používají **Components V2** (`discord.ui.LayoutView`, `Container`, `Section`,
  `TextDisplay`, `Separator`, `ActionRow`). Pozor:
  - limit je 40 komponent a 4000 znaků na zprávu;
  - nejde kombinovat s embedem ani obyčejným textem.
- Plánované úlohy (`tasks.loop(time=…)`) mají časy s časovou zónou z `calendar.local_time()`,
  takže přechod na letní čas sedí. Startují v `cog_load` a ruší se v `cog_unload`.
- Každá automatická zpráva má pojistku proti dvojímu odeslání v `meta`
  (`morning_last`, `evening_last`, `freegames_last`, `weekly_last_reset`, `news_last:<server>`).

### 6.4 Plánované úlohy

| Čas | Co | Kde |
|---|---|---|
| každých 5 min | odehrané hodiny (game_hours, weekly_hours, counters) | presence.track |
| každých 10 min | rotace statusu bota (o svátcích sváteční) | presence.rotate_status |
| každých 5 min | zavření part starších 2 h, smazání uzavřených po dni | squad.sweep |
| každých 30 min (ne 22–8) | neoznámené novinky do 📣 Novinky | news.check |
| při chybě YouTube (max. 1× za 6 h) | aktualizace yt-dlp, restart až nikdo neposlouchá | maintenance.repair |
| 4:30 | záloha databáze | admin.backup_task |
| 9:00 | ranní zpráva: svátek nebo pozdrav + verš dne | faith.morning |
| 20:10 (+ 20:40, 21:30 při selhání) | hry zdarma | freegames.daily |
| 22:00 | večerní verš (+ souhrn her v režimu „digest") | faith.evening |
| neděle 19:00 | týdenní souhrn, archiv a vynulování týdne, úklid | stats.weekly |

### 6.5 Databáze (schéma v1, `core/db.py: MIGRATIONS`)

| Tabulka | Obsah |
|---|---|
| `meta(key, value)` | `legacy_import`, `legacy_guild_stats`, `command_hash`, `*_last`, `news_last:<server>`, `weekly_last_reset`, `weekly_last_reset_at`, `weekly_archive:<týden>`, `weekly_last_reset_legacy`, `squad:<id zprávy>`, `last_version`, `ytdlp_update_last` / `_status` / `_pending` |
| `guild_settings(guild_id, key, value)` | nastavení serveru (JSON hodnoty), klíče v 6.6 |
| `user_settings(user_id, key, value)` | soukromí člena |
| `users(user_id, xp, streak_count, streak_last, streak_best, created_at)` | XP (globální); série veršů jen z v2 – `/verse` je zrušený, série se nezobrazuje, zůstává kvůli exportu do v2 |
| `game_hours(user_id, game, hours, last_played)` | odehrané hodiny |
| `weekly_hours(user_id, hours)` | hodiny za aktuální týden |
| `counters(scope, key, value)` | statistiky; scope `global`, `guild:<id>` (mj. `quizzes`, `minigames`, `squads`), `daily` (`quizruns:…`, `minigames:<uživatel>:<den>`) |
| `cooldowns(key, until)` | cooldowny (požehnání ke hrám `gb:…`), `until` je unix čas REAL |
| `posted_items(guild_id, kind, item_key, posted_at)` | co už bylo posláno (hry zdarma), čistí se po 120 dnech |
| `daily_games(guild_id, user_id, game, day)` | kdo dnes co hrál (večerní souhrn), drží se 14 dní |
| `prayer_requests`, `prayer_supporters` | nepoužité a prázdné – zeď modliteb je zrušená (3); smazat by chtělo migraci, nevadí |
| `music_resume(guild_id, voice_channel_id, text_channel_id, queue, saved_at)` | fronta uložená při restartu |

Nová tabulka nebo sloupec = nový klíč v `MIGRATIONS` (2, 3, …), nikdy nepřepisovat starou
migraci. Test `test_legacy.py` hlídá, že starší kód novou DB odmítne.

### 6.6 Klíče nastavení

**Server (`GUILD_DEFAULTS`):**

| Klíč | Výchozí | Mění se v |
|---|---|---|
| `channel.blessing` / `channel.news` / `channel.log` | None | `/nastaveni` → Kanály |
| `channel.freegames`, `freegames.enabled` (True) | None | → Hry zdarma |
| `freegames.platforms` | None = všechny (`epic`, `steam`, `gog`, `itchio`, `playstation`) | → Hry zdarma |
| `freegames.role` | None (ID role k označení u nových her) | → Hry zdarma |
| `channel.welcome` / `channel.rules` | None | → Nováčci |
| `morning.enabled` / `evening.enabled` / `weekly.enabled` / `seasonal.enabled` | True | → Zprávy |
| `blessings.mode` | `daily` (`off`/`daily`/`every`/`digest`) | → Požehnání ke hrám |
| `blessings.daily_cap` | 15 (0 = bez limitu) | → Požehnání ke hrám |
| `blessings.quiet_hours` | True (22–8) | → Požehnání ke hrám |
| `tone` | `drsny` | → Požehnání ke hrám |
| `roles.join` | None (ID role) | → Nováčci |
| `welcome.enabled` / `welcome.goodbye` | False / False | → Nováčci (text uvítání je pevný) |
| `legacy` | False | nastaví převod z v2 (server existoval ve v2) |

**Uživatel (`USER_DEFAULTS`, platí na všech serverech):**

- `levelup` – výchozí True (`tracking` a `blessings` zrušené 22. 12., platí pro všechny);
- mění se v `/soukromi`.

### 6.7 XP a obsah

- **Level n** potřebuje celkem `25·n·(n+1)` XP. Level se počítá z XP, neukládá se.
- **XP za zdroj** (`core/xp.py: REWARDS`, min–max a cooldown v s):

  | Zdroj | XP | Cooldown |
  |---|---|---|
  | music | 1–2 | 20 |
  | voice | 2–5 | 60 |
  | command | 1–3 | 30 |

  Kvíz dává XP podle obtížnosti (2/3/5 za správnou odpověď), jen z prvních 3 kvízů za den
  (důvod `game`). Minihry: 3 XP (vers, kniha, citat), 5 XP (šibenice), jen z prvních 3 výher za den.
- **Obsah** (`jesusbot/content/`, kontrolují ho testy):
  - 276 veršů BKR v 17 tématech;
  - požehnání (`blessings.json`): jen `obecne` a `hrani` – `hrani` je poslední záchrana u neznámé
    hry, `obecne` výchozí kategorie. Kategorie škola, práce, zdraví, Vánoce, Velikonoce a rarity
    patřily k `/bless` a `/rollblessing` a jsou smazané (zůstaly v gitu, commit `0b3a097`);
  - **243 her** ve 24 žánrech, všech 65 her z v2 a uživatelovy hlášky;
  - 184 otázek kvízu ve 3 úrovních;
  - 48 citátů „kdo to řekl";
  - 90 slov na šibenici.
- **Vlastní doplňky správce:** `storage/content/games.json` se přimíchá k vestavěnému katalogu
  a aktualizace ho nepřepíše. Formát je stejný jako `jesusbot/content/games.json`. Chyby v něm
  jdou jen do logu.
- **Hledání hry** (`Content.match_game`), v tomto pořadí:
  1. přesný název (normalizace bez diakritiky);
  2. název bez závorek;
  3. před „ - " nebo „: ";
  4. bez přípon (demo, remastered…);
  5. nejdelší známý začátek názvu;
  6. klíčové slovo žánru;
  7. obecné požehnání ke hraní.

### 6.8 Panel nastavení (vzor: bot Šafář)

Vzorem je soukromé repo uživatele `horakbrand/discordbot-KCDII-RP` (TypeScript, discord.js).
Jde stáhnout přes `gh api repos/horakbrand/discordbot-KCDII-RP/contents/<cesta> -H "Accept: application/vnd.github.raw"`.

Užitečné soubory:

- `src/ui/setupView.ts` – vzhled panelu, stránky;
- `src/handlers/setup.ts` – ukládání po výběru;
- `src/services/permissions.ts` – sekce Kontrola;
- `src/ui/kit.ts` – karty (Components V2);
- `src/ui/welcome.ts`, `src/handlers/welcome.ts`, `src/services/welcomeBanner.ts` – uvítání, vzor pro fázi 4.

**Co je převzaté** (`cogs/setup_panel.py`):

- `/nastaveni` vidí jen správci (`default_permissions(manage_guild)`) a oprávnění se kontroluje
  **při každém kliknutí** (`interaction_check`);
- jedna ephemeral karta se zlatým proužkem (panel liturgické barvy nemá, je to „nástroj“);
- nahoře nadpis a „Změny se ukládají hned po výběru. Tuto zprávu vidíš jen ty.";
- stránky tlačítky: **📺 Kanály · 🔔 Zprávy · 🎮 Požehnání ke hrám · 🎁 Hry zdarma · 👋 Nováčci** (5 = plná řada tlačítek);
- výběr kanálu nebo role přes ChannelSelect / RoleSelect, uloží se hned a karta se překreslí
  s potvrzením „✅ Uloženo…";
- zapnutí a vypnutí je řádek s popisem a tlačítkem vpravo („Zapnuto" zeleně, „Vypnuto" šedě);
- dole **Kontrola** (`setup_checks`):
  - nevybraný nebo smazaný kanál (jen když se kanál k něčemu používá);
  - kanál nalezený jen podle jména z v2;
  - chybějící oprávnění bota v kanálu (vidět, psát, vkládat odkazy, číst historii);
  - problém s rolí pro nováčky;
  - role k označení u her zdarma, která neexistuje nebo nejde označit.

**Role pro nováčky** (`cogs/welcome.py` + `core/permissions.py`):

- nepovinná; bot ji dá každému novému člověku (ne botům);
- když má server ověření pravidel (`member.pending`), dá ji až po jejich odsouhlasení
  (`on_member_update`);
- **nikdy nedá roli**, která:
  - je @everyone;
  - patří integraci;
  - má nebezpečné oprávnění (správce, spravovat server/role/kanály/zprávy/přezdívky/webhooky,
    vyhazovat, banovat, umlčet, zmínit @everyone, ztlumit, ohlušit, přesouvat…).

  Takovou roli panel ani neuloží;
- když je role výš než role bota nebo bot nemá Spravovat role, panel to ukáže v Kontrole
  a do logu jde varování max. 1× denně;
- stávajícím členům se role nepřidává, jen novým.

**Uvítací karta a rozloučení** – popis v sekci 11.1.

**`/soukromi`** – stejný styl, jeden přepínač: oznámení levelu.

Sledování her a požehnání ke hrám se nevypínají, platí pro všechny (rozhodnutí 22. 12.).

Platí na všech serverech.

**Omezení:**

- panel neběží přes restart. Po restartu bota tlačítka na otevřeném panelu přestanou reagovat,
  stačí znovu `/nastaveni`. Dá se zlepšit přes `discord.ui.DynamicItem`, zatím není potřeba;
- ephemeral zprávu jde upravovat jen 15 min, panel má timeout 14 min.

---

## 7. Příkazy (27 slash, z toho 1 skupina se 4 podpříkazy, + 1 kontextové menu)

| Modul | Příkazy |
|---|---|
| admin | `/help`, `/version`, `/diag` (správci) |
| setup_panel | `/nastaveni` (správci), `/soukromi` |
| music | `/play`, `/yt`, `/skip`, `/pause`, `/resume`, `/stop`, `/leave`, `/np`, `/queue`, `/shuffle`, `/remove`, `/loop`, `/voicetest` |
| games | `/biblicquiz [obtiznost] [pocet] [skupina]` |
| minigames | `/minihra vers` · `kniha` · `citat` · `sibenice` (vše `[skupina]`) |
| squad | `/squadup <hra> [pocet] [kdy]` |
| stats | `/profile`, `/leaderboard [podle]` (XP / hodiny / hodiny tento týden), `/serverstats`, `/weeklysummary`, menu **👤 Profil** |
| freegames | `/freegames` |

- **Proti v2:**
  - zůstalo 18 z 25 příkazů;
  - **zrušené:**
    - `/config` a `/setchannel` – nahrazuje je `/nastaveni`;
    - `/verse`, `/bless`, `/rollblessing`, `/versfight`, `/commands` (= `/help`) – rozhodnutí
      21. 12., sekce 3. Spolu s nimi zmizela série veršů v `/profile` a `/leaderboard`
      a počet duelů v `/serverstats`;
  - **nové** jsou `/help`, `/play`, `/loop`, `/remove`, `/minihra`, `/squadup`,
    `/nastaveni`, `/soukromi` a menu 👤 Profil.
- Zrušené příkazy z Discordu zmizí samy při dalším startu (sync podle hashe, 6.2).
- Seznam pro `/help` je v `admin.py: HELP_SECTIONS`. Test hlídá, že zmiňuje jen existující příkazy.
- Limity Discordu (délky popisů, počty voleb, 4000 znaků na příkaz) hlídá
  `tests/test_bot.py::test_commands_fit_discord_limits`.

---

## 8. Fáze 1 – Základ ✅ (běží na Pi, ověřeno 21. 12.)

### 8.1 Hotovo

- Struktura z 6.1; `bot.py` je jen spouštěč, takže služba na Pi se nemění.
- SQLite s migracemi, převod dat z v2 s ověřením, zálohy, export zpět.
- Logy, `/diag`:
  - systém;
  - Python;
  - databáze;
  - yt-dlp, JS runtime, FFmpeg + živý test videa;
  - nenačtené moduly;
  - zpráva o převodu dat;
  - poslední varování.
- Nový přehrávač hudby:
  - jedna fronta na server, jeden živý panel s tlačítky;
  - přednačítání, `codec=copy` u opus;
  - rozbité video přeskočí; při výpadku YouTube frontu podrží a nahlásí správci (max. 1× za 6 h);
  - fronta přežije restart (obnoví se do 15 min);
  - odchod po 60 s o samotě, po 180 s bez hudby.
- Pravidla proti otravování (6.6), panel `/nastaveni`, `/soukromi`, role pro nováčky.
- Odstraněné role za hraní (rozhodnutí 21. 12.).
- Hry zdarma asynchronně (Epic API, GamerPower pro Steam a GOG, PS blog RSS), bez duplicit.
- Obsah fáze 3 (6.7).
- Requirements: bez `requests` a `pytz`, `yt-dlp[default]`, `tzdata` jen pro Windows.
- `.env.example` (kořen i `config/`, jsou stejné) se všemi klíči.
- Testy (174):
  - převod dat;
  - obsah;
  - kalendář;
  - XP;
  - parsery her zdarma;
  - třídění chyb yt-dlp;
  - start celého bota bez Discordu;
  - limity příkazů a panelů;
  - bezpečnost role.

### 8.2 Opravené chyby z v2

| # | Chyba ve v2 | Oprava |
|---|---|---|
| 1 | Hry zdarma blokovaly celého bota (synchronní `requests`) | `aiohttp`, cache 30 min |
| 2 | Jedno rozbité video zastavilo frontu | přeskočí se s upozorněním; výpadek YouTube = podržení fronty + hlášení |
| 3 | XP, žebříčky a souhrn sdílené přes všechny servery | žebříčky jen členové serveru, statistiky i za server |
| 4 | Level se nikdy nepřepočítal | level se počítá z XP |
| 5 | Společný cooldown XP polykal XP z kvízu | cooldown zvlášť pro každý zdroj |
| 6 | Reconnect restartoval smyčky (RuntimeError) a znovu synchronizoval příkazy | smyčky jen v `cog_load`, sync jen při změně |
| 7 | Opotřebení SD karty (celý JSON při každém XP, čtení disku při každé presence) | SQLite, dávky co 5 min, nastavení v paměti |
| 8 | Po `/leave` nešla přidat stejná skladba | fronta se po odpojení zahodí celá |
| 9 | yt-dlp chce Node 22+, Pi má 18 | **fáze 2** (instalace Node 22) |

### 8.3 Změny chování proti v2, které si všimnou lidé

- Požehnání ke hrám chodí nejvýš 1× denně na hráče a ne v noci. Dřív chodilo při každém spuštění.
- Bot už nedává role za hraní.
- `/config` a `/setchannel` jsou pryč, místo nich `/nastaveni`.
- `/verse` (se sérií), `/bless`, `/rollblessing`, `/versfight` a `/commands` jsou pryč (sekce 7).
- Odpovědi s chybami a nastavení vidí jen autor.

### 8.4 Nasazení na Pi (první přechod v2 → v3) ✅ 21. 12. 2026

Proběhlo takhle (pro záznam; teď už se nasazuje jen `scripts/deploy.sh`, sekce 4.1):

1. záloha v2 na Pi do `/opt/discordbot/pred-v3-20261221-233533/` (`bot_data*.json`, `bot.py`, `.env`);
2. `scripts/deploy-setup.sh` (hooky na Pi, remote `pi`, vypnutý post-commit);
3. `scripts/deploy.sh` → `pip install` (doinstaloval extras `yt-dlp[default]`), kontrola nad kopií dat
   prošla, převod dat, přihlášení. Celé to trvalo asi minutu.

Původní postup:

1. **Na Pi** (ssh) si udělej pojistku navíc. Bot si zálohu dělá i sám.

   ```bash
   cd /opt/discordbot                                  # skutečnou cestu ukáže `systemctl cat discordbot`
   cp bot_data.json ~/bot_data.json.pred-v3
   ```

2. **Na počítači** zkontroluj a případně uprav hook podle sekce 4.1. Musí poslat celý projekt
   a nesmí sáhnout na `storage/`, `.env`, `bot_data*.json` ani `.venv/`.
3. **Nasaď v3** commitem ve větvi `v3-redesign`, nebo spusť hook ručně.
4. **Na Pi** doinstaluj nové balíčky a restartuj. Na armhf to může trvat (piwheels / kompilace).

   ```bash
   cd /opt/discordbot && source .venv/bin/activate
   pip install -r config/requirements.txt
   sudo systemctl restart discordbot
   journalctl -u discordbot -f                         # čekej „Stará data importována" a „Bot je přihlášen"
   ```

   - v3 naběhne i před `pip install`, protože všechno z v2 už v `.venv` je. Bez `yt-dlp[default]`
     ale může dočasně zlobit hudba.
   - `.env` není potřeba měnit, nové klíče jsou volitelné. Přehled je v `.env.example` v kořeni repa.

Volitelně do stávající služby přidat ochranu proti nekonečným restartům (**zatím neuděláno** –
potřebuje sudo s heslem, uživatel musí sám: `ssh -t discordbot@raspberrypi.local sudo systemctl edit discordbot`):

```bash
sudo systemctl edit discordbot    # vložit:
# [Service]
# RestartPreventExitStatus=2 3 4
```

### 8.5 Kontrolní seznam na Pi

Klikání v Discordu ověřil uživatel 21. 12. („fáze 1 otestováno“). Otevřená zůstává jen kontrola
ranní a večerní zprávy, ta se ukáže sama během dne.

- [x] výpis z 4. sekce (architektura, OS, Python, Node) zapsaný sem
- [x] v logu `✅ Stará data importována …`: 6 uživatelů s XP (součet 987), 1 série, 753 záznamů her
      (9412,2 h), 6 týdenních, 1 server s nastavením, 6 statistik. Top XP sedí s `bot_data.json`,
      `playlists` a `spotify` byly ve v2 prázdné.
- [x] v logu `✅ Bot je přihlášen jako Ježíš#4405 … na 1 serverech`, všech 9 modulů, 32 příkazů
      synchronizováno, žádná varování kromě Node 18
- [x] yt-dlp 2026.08.19 + Node 18 (varování) na Pi: odkaz i hledání textem projdou (~2 s, opus),
      FFmpeg stream 8 s audia OK. Ověřeno skriptem na Pi, ne přes Discord.
- [x] `/diag` v Discordu: všechny moduly načtené, yt-dlp, FFmpeg, JS runtime, test videa
- [x] `/nastaveni`:
  - [x] všechny 4 stránky se otevřou;
  - [x] výběr kanálu se uloží;
  - [x] přepínače fungují;
  - [x] Kontrola dává smysl;
  - [x] u starých serverů je vidět kanál převzatý z v2.
- [x] role pro nováčky:
  - [x] vyber roli a připoj testovací účet → roli dostane;
  - [x] role s oprávněním správce jde odmítnout.
- [x] `/soukromi` – přepínače fungují
- [x] `/profile`, `/leaderboard` – stará XP a hodiny sedí
- [x] `/play` + tlačítka přehrávače, `/voicetest` (hudba má nízkou prioritu, ale zapiš výsledek)
- [x] hry zdarma živě na Pi (21. 12.): Epic, Steam, GOG i PlayStation `ok` – Demonic Mahjong (Epic),
      Dwarven Realms (Steam), PS Plus prosinec, Epic „brzy“: Mystery Game 7. GOG zrovna nic neměl.
- [x] `/freegames` v Discordu – vzhled zprávy
- [x] spusť hru → požehnání přijde 1×; podruhé ten den už ne; v noci ne
- [ ] ranní zpráva v 9:00 a večerní ve 22:00 přijdou jen jednou
- [x] restart (`sudo systemctl restart discordbot`) proběhne bez opětovného převodu dat
      a se „Slash příkazy beze změny – sync přeskočen“

**Návrat na v2, když by se něco pokazilo:**

1. **Na Pi** zastav bota a převeď data zpátky. Původní `bot_data.json` se zazálohuje.

   ```bash
   sudo systemctl stop discordbot
   cd /opt/discordbot && source .venv/bin/activate
   python tools/export_v2.py --replace
   ```

2. **Na počítači** nasaď v2: `scripts/deploy.sh v2.8.3` (nebo `main`). Kontrola na Pi odmítne v2,
   dokud krok 1 neproběhl.
   - Checkout smaže `jesusbot/` a další soubory v3; `storage/` zůstane.
   - v2 potřebuje `requests` a `pytz`. V `.venv` zůstaly, jinak `pip install requests pytz`.
3. **Na Pi** bota znovu spusť: `sudo systemctl start discordbot`.

### 8.6 Commit

Uživatel commituje sám. Návrh zprávy pro tenhle krok je v konverzaci. Když chybí:

```
v3 fáze 1: spouštěč, panel /nastaveni, role pro nováčky, bez rolí za hraní
```

---

## 9. Fáze 2 – Hudba a aktualizace ✅ (22. 12., na Pi nevyzkoušené)

**Hotové:** přehrávač (8.1), třídění chyb yt-dlp, hlášení správci a všechno níž.

### 9.1 Samooprava yt-dlp (`services/updater.py`, `cogs/maintenance.py`) ✅

- **Spouštěč:** `music.py` vyšle `jesus_ytdlp_failure`. Reaguje se jen na chybu typu `youtube`
  a při `AUTO_UPDATE_YTDLP=true`, nejvýš 1× za 6 h (`meta.ytdlp_update_last`).
- **Postup** (`Maintenance.repair`, jeden zámek):
  1. `python -m pip install --upgrade --disable-pip-version-check --no-input yt-dlp[default]`
     v podprocesu bez shellu, timeout 10 min; verze se zjišťuje **novým procesem Pythonu**
     (naimportovaný modul by ukázal starou);
  2. když se verze nezměnila, totéž s `--pre` (nightly je na PyPI jako pre-release);
  3. výsledek do `meta.ytdlp_update_status` (vidět v `/diag`).
- **Nová verze:** `meta.ytdlp_update_pending` a restart, až nikdo neposlouchá (`bot.is_busy()`
  co minutu, nejdéle 2 h, pak stejně). Fronta hudby se po startu obnoví.
- **Po restartu:** zkušební video `jNQXAC9IVRw`:
  - ✅ → „yt-dlp aktualizovaný“ do log kanálu / DM;
  - ❌ po stabilní → hned nightly;
  - ❌ i po nightly → jedno hlášení s návodem (Node 22, cookies, `YTDLP_PLAYER_CLIENTS`).
- Beze změny verze → jedno hlášení „Aktualizace yt-dlp nepomohla“.
- **Ručně:** tlačítko 🔧 **Aktualizovat yt-dlp** v `/diag`, jen vlastník (`bot.is_owner`, `OWNER_IDS`).
- Na Pi pip zapisuje do venv `/opt/discordbot/.venv` (patří uživateli `discordbot`), sudo netřeba.

### 9.2 Nasazování kódu

Kód se nasazuje `git push` z počítače (sekce 4.1). Bot si ho **nestahuje**.

- ✅ **Kontrola před restartem**: `scripts/pi-hooks/selftest.py` v `pre-receive` nad kopií živých dat.
- ✅ **Hlášení o nové verzi**: `meta.last_version`; po startu s jinou `__version__` přijde do log
  kanálu (nebo DM) „✅ Nasazena verze X“ + výňatek z CHANGELOGu (`changelog_excerpt`).
- ✅ **Boot guard** (`core/bootguard.py`): launcher si do `storage/state/boot.json` zapíše start,
  čisté vypnutí a pád s chybou. Po naběhnutí přijde „⚠️ Bot minule spadl“ s poslední chybou.
  Pád bez zapsané chyby (třeba výpadek proudu) se hlásí až od 3× za sebou. Kód se nevrací –
  to dělá uživatel (`scripts/deploy.sh <starší commit>`).
- ✅ **Čisté vypnutí na SIGTERM** (`JesusBot._on_sigterm`): `systemctl restart` při nasazení uloží
  frontu hudby a zavře DB. Bez toho by systemd proces zabil a boot guard by hlásil pád.
- **Otevřené (volitelné):** nasazení do `releases/<sha>/` s přepnutím odkazu `current` a návratem
  jedním příkazem na Pi. Teď se vrací `scripts/deploy.sh <commit>` z počítače, což stačí.

### 9.3 Node.js 22 na Pi (`scripts/install-node.sh`) ✅

- Podle `uname -m`: `armv7l` / `arm64` / `x64` z nodejs.org (`latest-v22.x`), `armv6l`
  z unofficial-builds (nejnovější 22.x z `index.json`).
- Stáhne `SHASUMS256.txt`, ověří `sha256sum -c`, rozbalí `.tar.gz` (bez závislosti na xz),
  zkusí `node --version` a teprve pak vymění `/opt/nodejs`. Znovu spuštění = aktualizace.
- Bot `/opt/nodejs/bin/node` najde sám (`find_js_runtime`). Potřebuje sudo → na Pi pod
  uživatelem se sudo, ne `discordbot`.
- **Na Pi (22. 12.):** `uname -m` hlásí `aarch64`, ale systém je 32bit → skript rozhoduje podle
  `getconf LONG_BIT` a bere `armv7l`. Sudo je potřeba jen tam, kam nejde zapisovat; na Pi běží
  bez sudo jako `discordbot`: `NODE_PREFIX=/opt/discordbot/nodejs bash scripts/install-node.sh`
  a do `.env` `YTDLP_JS_RUNTIME=/opt/discordbot/nodejs/bin/node` (tuhle složku bot sám nehledá).
- Záloha, kdyby Node 22 na armhf přestal jít: `sudo apt install quickjs`.

### 9.4 `install.sh` ✅

- Node 22 přes `install-node.sh` (krok 7b) místo apt `nodejs`; apt bere jen `python3-venv`,
  `ffmpeg`, `libopus0`, `git`, `curl`, `ca-certificates`.
- `.env` z kořenového `.env.example` (dřív hledal neexistující `config/.env.example` a nová
  instalace by na tom spadla; totéž opraveno v `install-desktop.sh`).
- Výchozí `REPO_URL` je `horakbrand/Chatbot-discord-JESUS` (správně, rozhodnutí 3).
- `install.sh` je jen pro **novou instalaci**. Na stávajícím Pi se nespouští.

### 9.5 `/diag` ✅

- 🔧 yt-dlp: samooprava zapnutá/vypnutá, poslední pokus a výsledek, čekající restart.
- 🚀 Verze: `v3.0.0 „Genesis“ · naběhla před …`.
- Tlačítko Aktualizovat yt-dlp jen pro vlastníka (když se nepovede zjistit vlastníka, bez tlačítka).

### 9.6 Ověřit na Pi po nasazení

- [ ] `sudo bash scripts/install-node.sh` → `v22.x`, `/diag` ukazuje node 22 bez varování;
- [ ] log kanál (nebo DM): „✅ Nasazena verze 3.0.0“;
- [ ] `sudo systemctl restart discordbot` → v logu `SIGTERM – vypínám bota`, žádné „Bot minule spadl“;
- [ ] `/diag` jako vlastník → tlačítko 🔧 → výsledek (bez nové verze „novější verze není“).

---

## 10. Fáze 3 – Obsah víry ✅ (minihry 22. 12., nevyzkoušené v Discordu)

**Hotové:** obsah z 6.7, `/biblicquiz` v2, minihry, `/squadup`. (`/modlitba`, `/verse`, `/bless`,
`/rollblessing` a `/versfight` uživatel 21. 12. zrušil, sekce 3.)

### 10.1 Minihry (`cogs/minigames.py`)

Jedna skupina **`/minihra`**, ať nepřibývá příkazů. Každá hra je **jedna zpráva**: odpověď ji
upraví a tlačítko **🔁 Další** (2 min) do ní dá další kolo. Hraje ten, kdo hru spustil
(ostatním přijde ephemeral „spusť si vlastní“). S `skupina:True` tipuje kdokoli, vyhrává
první správná odpověď a kdo tipne špatně, už u té otázky netipuje.

- **`vers`** – verš s jedním vynechaným slovem (≥ 5 písmen), 4 možnosti; špatné jsou podobně dlouhá
  slova z jiných veršů se stejnou velikostí prvního písmene, žádné se ve verši nevyskytuje. 45 s.
- **`kniha`** – ze které knihy je verš. Nejdřív se losuje kniha, pak verš (jinak by v ¼ případů
  vyhrávaly Žalmy).
- **`citat`** – kdo to řekl (`quotes.json`).
- **`sibenice`** – `words.json`, 7 životů, kategorie vidět hned, nápověda po 3 chybách. Tlačítka
  jsou 24 písmen bez diakritiky (A odkryje i Á) + **✍️ Celé slovo** (modal, diakritika nevadí,
  špatný tip = život). 3 min bez tahu = konec.
- **XP** (důvod `game`): vers/kniha/citat 3, šibenice 5, jen z prvních 3 výher za den
  (`counters` scope `daily`, `minigames:<uživatel>:<den>`). Statistika `minigames` (v `/serverstats`).

### 10.2 `/squadup` (`cogs/squad.py`)

- `/squadup hra [pocet 2–20] [kdy]`, našeptávač her (z odehraných her a katalogu).
- Karta: „Kdo jde hrát X?“, kdy, `přišlo/počet`, seznam lidí, kdo svolal, kdy se zavře.
  Tlačítka **✋ Jdu · 🚪 Nejdu · 🔒 Uzavřít** (uzavřít smí svolavatel nebo kdo má Spravovat zprávy).
- **Nikoho neoznačí:** jména jsou zmínky jen pro zobrazení, posílá se a upravuje
  s `AllowedMentions.none()`.
- Zavře se po zaplnění („✅ Parta je kompletní“) nebo po 2 h (`squad.sweep` co 5 min), uzavřené
  se z `meta` smažou po dni. Tlačítka jsou `DynamicItem` → fungují i po restartu.
- Jedna otevřená parta na člověka a server. Statistika `squads`.

### 10.3 Ověřit v Discordu

- [ ] `/minihra vers`, `kniha`, `citat`: odpověď → výsledek, 🔁 Další; cizí klik → ephemeral;
- [ ] `/minihra sibenice`: písmena, Celé slovo, prohra po 7 chybách;
- [ ] `skupina:True`: tipuje víc lidí, vyhraje první správný;
- [ ] `/squadup`: Jdu / Nejdu / Uzavřít, nikomu nepřijde upozornění, po zaplnění se zavře;
- [ ] restart bota → tlačítka party fungují dál.

**Zbývá na uživateli:** kontrola obsahu, hlavně drsná sada hlášek v `games.json` a `blessings.json`.

---

## 11. Fáze 4 – Vzhled ✅

**Hotové:** pravidla proti otravování, panel `/nastaveni`, `/soukromi`, role pro nováčky,
uvítací karta a rozloučení (11.1), karta profilu a liturgické barvy (11.2).

### 11.1 Uvítací karta a rozloučení ✅ (22. 12., zatím nevyzkoušené v Discordu)

Vzor je Šafář (`src/ui/welcome.ts`, `src/services/welcomeBanner.ts`). Kód: `cogs/welcome.py`
(karty jsou čisté funkce `welcome_view`, `goodbye_view`, testy v `tests/test_welcome.py`).

- **Karta** (Components V2), proužek v liturgické barvě (`calendar.season_for().color`):
  - nahoře obrázek přes celou šířku z `jesusbot/assets/vitej.*`, od 1. 12. do 6. 1. `vitej-zima.*`
    (když chybí, obyčejný; bez obou karta bez obrázku). Bez oprávnění Přikládat soubory jde karta
    bez obrázku a Kontrola na to upozorní;
  - `## 👋 Vítej na serveru X!` + **pevný text** (`welcome_text`): pozdrav s označením nováčka,
    „rozhlédni se a představ se“, u serveru s pravidly „mrkni na pravidla“; avatar jako miniatura;
  - „22. prosince 2026 · je nás už N" (lidi bez botů);
  - tlačítko **📜 Pravidla** (odkaz na `channel.rules`, jen když kanál existuje);
  - označí **jen nováčka** (`AllowedMentions(users=[member])`).
- **Kdy:** stejně jako role – hned po připojení, při ověření pravidel až po odsouhlasení.
  Max. 10 uvítání za 10 min na server (`Burst`, v paměti); při nájezdu se další nevítají a do
  logu jde 1 varování denně.
- **Rozloučení** (`welcome.goodbye`, stejný kanál): jméno a @uživatel jen textem, bez označení,
  šedý proužek, „na serveru od …". Ne pro boty a pro ty, kdo neodsouhlasili pravidla. Taky max. 10 za 10 min.
- **Panel → 👋 Nováčci:** role pro nováčky · přepínač **Uvítací karta** · kanál **🚪 Uvítání** ·
  kanál **📜 Pravidla** (nepovinné) · přepínač **Rozloučení** · ukázka textu (vlastní / výchozí) ·
  poznámka, že text je pevný, a tlačítko **👀 Náhled uvítání**
  (ephemeral, nováčkem je ten, kdo klikl, bez označení).
- **Kontrola:** zapnuté uvítání nebo rozloučení bez kanálu, smazaný kanál, chybějící oprávnění,
  nepřiložitelný obrázek; nepovinná pravidla jen jako poznámka.

**Ověřit v Discordu po nasazení:**

- [ ] 👋 Nováčci: všechno se uloží, Kontrola dává smysl;
- [ ] 👀 Náhled: karta vypadá dobře (avatar, datum, počet lidí, tlačítko Pravidla vede do kanálu);
- [ ] testovací účet se připojí → karta přijde 1×, označí jen jeho, dostane roli;
- [ ] odejde → rozloučení bez označení (když je zapnuté);
- [ ] s obrázkem v `jesusbot/assets/` (volitelné).

### 11.2 Karta profilu a liturgické barvy ✅ (22. 12., nevyzkoušené v Discordu)

- **Karta profilu** (`stats.profile_view`, Components V2, bez Pillow): avatar, `## 👤 jméno`, titul
  a level, progress bar s procenty, XP a kolik zbývá, pořadí na serveru, počet her a hodin,
  top 5 her, „na serveru X od …“. Sérii veršů neukazuje (zrušená). `/profile` je veřejný,
  menu 👤 Profil ephemeral jako dřív.
- **Liturgické barvy** (`calendar.liturgical_color`, `ui.season_color`): advent a půst fialová,
  Svatý týden tmavě fialová, Vánoce a Velikonoce bílá/zlatá (v Discordu světle zlatá `0xF3DFA2`),
  mezidobí zelená, **červená** na Květnou neděli, Velký pátek a Letnice.
  Použito u: `/help`, `/version`, profil, žebříček, nový level, požehnání ke hrám,
  konec skupinového kvízu, sváteční ranní zpráva, uvítací karta, novinky. **Ne** u funkčních barev
  (chyby, úspěch, hudba, hry zdarma, statistiky, panel nastavení).

**Ověřit:** `/profile` (i bez her), `/help` má fialový proužek v adventu.

---

## 12. Fáze 5 – Dokončení ✅

### 12.1 Statistiky serveru ✅ (22. 12., zatím nevyzkoušené v Discordu)

Čísla se za server sbírala od fáze 1 (`counters`, scope `guild:<id>`). Nově:

- **Čísla z v2 → server** (`legacy.ensure_guild_stats`, volá `setup_hook` po importu): v2 měla
  skladby, XP a hodiny jen společné. Když byl ve v2 **jediný** server, připíšou se mu jednou
  (`songs_total`, `xp_total`, `hours_total`; týdenní ne). Předtím záloha `jesusbot-…-pre-guildstats.db`,
  pak jedna transakce a značka `meta.legacy_guild_stats`. Nepřipíše se nic, když:
  - bylo ve v2 víc serverů (nejde rozdělit), nebo
  - `bot_data.json` má jiný SHA-256 než při importu (třeba po `export_v2.py --replace`), jinak by se
    čísla započítala dvakrát.

  Globální čísla, export do v2 i `bot_data.json` zůstávají beze změny. Chyba tady start nezastaví.
- **`/serverstats`:** lidé (bez botů) · hráči · her · odehráno · skladeb · XP · kvízů ·
  tento týden (hodiny, XP, skladby) · nejhranější hry · **dnes se hraje** (z `daily_games`, podle
  počtu hráčů). Hodiny a hry jsou za dnešní členy serveru. Patička „od přechodu na v3“ jen u serveru
  z v2, kterému se čísla připsat nepodařilo.
- **Týdenní souhrn** má navíc **🕹️ Hry týdne** (podle počtu hráčů na serveru).

**Ověřit po nasazení:** v logu `✅ Statistiky z v2 připsány serveru …`; `/serverstats` ukazuje skladby
a XP včetně v2; v neděli souhrn s hrami týdne.

### 12.2 Novinky ✅ (22. 12., zatím nevyzkoušené v Discordu)

Vzor: Šafář (`src/changelog.ts`, `src/services/changelog.ts`, `src/ui/changelog.ts`).

- Seznam `NEWS` v `jesusbot/news.py`, nejnovější nahoře: `id` (nikdy se nemění), nadpis, odrážky.
  Píše ho Claude s každou změnou pro členy (pravidlo v sekci 1).
- `cogs/news.py` každých 30 min (ne v nočním klidu 22–8) pošle na každý server s kanálem
  **📣 Novinky** to, co tam ještě nebylo (`meta.news_last:<server>`). Poprvé jen nejnovější, ne celou
  historii. Restart nic nezopakuje. **Nikoho neoznačí** (`AllowedMentions.none()`).
- `/nastaveni` → Kanály: kanál 📣 Novinky (nepovinný; po prvním výběru novinka vyjde hned) a tlačítko
  **📣 Poslat nejnovější novinky** (pošle znovu poslední a označí ji jako oznámenou).
- Karta: zlatý proužek, `### 📣 nadpis`, odrážky, „Novinky v Ježíš Botovi · datum“.
- První novinka `2026-12-22-v3` shrnuje v3 pro členy.

**Ověřit po nasazení:** vybrat kanál 📣 Novinky → přijde novinka v3; restart → nic nového;
tlačítko pošle znovu.

### 12.3 Hry zdarma v2 ✅ (22. 12., nevyzkoušené v Discordu)

- Nová stránka **🎁 Hry zdarma** v `/nastaveni`: přepínač denního přehledu, kanál, **obchody**
  (multi-select, `freegames.platforms`, všechny = None) a **role k označení** (`freegames.role`).
  Kanál a přepínač se sem přestěhovaly z Kanálů a Zpráv.
- Role se označí jen u zprávy s novými hrami a jen ta vybraná
  (`AllowedMentions(roles=[role])`, nic jiného). @everyone a role integrací panel neuloží.
  Kontrola hlásí smazanou roli a roli, kterou nejde zmínit.
- **itch.io** přes GamerPower (`platform=itchio`, názvy „(itchio) Giveaway“ se čistí).
- **„Brzy zdarma“** (Epic) je jen pole 🔜 v hlavičce přehledu (max. 5 řádků), ne samostatné karty.
  Samo o sobě se neposílá.
- `/freegames` na serveru respektuje vybrané obchody.

### 12.4 Dokumentace, CI, vydání ✅

- **Dokumentace přepsaná pro v3 a Pi:** README, `docs/INSTALL.md` (Bookworm, Python 3.11, Node 22,
  nasazování), `docs/TROUBLESHOOTING.md`, `docs/FREE_GAMES.md`, CHANGELOG `v3.0.0`.
- **`privacy-policy.md`** a **`terms-of-service.md`**: co bot ukládá a jak dlouho (tabulka podle
  skutečných tabulek, 6.5), co nedělá (nečte zprávy, nenahrává voice), zálohy (14 + `-pre-` +
  `bot_data.json` z v2), právní základ, smazání na požádání e-mailem `horakmat@email.cz`,
  ÚOOÚ; hodiny se počítají všem (kdo nechce, nesdílí hru v Discordu). Odkazy v `/help` a `/version`.
- **CI** `.github/workflows/ci.yml`: ruff + pytest na 3.11 a 3.13 (push do `main` / `v3-redesign`, PR).
- **Úklid:** `tools/test_freegames_steam.py` smazaný.
- **Vydání:** `3.0.0` sloučená do `main` (PR #1), tag `v3.0.0`. Další verze `3.0.1` (hodiny všem).
- ~~`/mojedata`~~ zrušené (rozhodnutí 3).

**Ověřit po nasazení:** 🎁 Hry zdarma v panelu (obchody, role, Kontrola), ve 20:10 přehled
s řádkem 🔜, `/freegames` jen s vybranými obchody.

---

## 13. Rizika a neověřené věci

- **Na Pi nevyzkoušené** (napsané 22. 12. večer): minihry, `/squadup`, karta profilu, hry zdarma v2,
  samooprava yt-dlp, boot guard, SIGTERM. Ověřeno testy (250) a simulací
  s falešným Discordem (klikání v minihrách, šibenici, partě, `/diag`), ne v opravdovém Discordu.
- **Neověřené z dřívějška:** ranní a večerní zprávy (8.5), uvítací karta (11.1).
- **Živá API her zdarma** ověřená na Pi 21. 12.; itch.io přes GamerPower ověřené 22. 12. z počítače.
- **Node 22 na armhf** má u Node.js status „experimental“. Když nepůjde, zbývá QuickJS, nebo
  přechod Pi na 64bit OS.
- **pip na Pi** při samoopravě: když by se nějaká závislost yt-dlp kompilovala (bez piwheels),
  může to trvat minuty. Timeout je 10 min a bot mezitím jede dál.
- **Bez `RestartPreventExitStatus`** na Pi: když bot skončí s exit 2/3/4, systemd ho restartuje
  každých 5 s pořád dokola (data to nepoškodí, jen zahltí log). Viz 8.4.
- **Staré role z v2** na serverech zůstanou viset. Bot je nemaže, správce je může smazat ručně.
- **Hlášky ke hrám** kontroloval jen Claude. Uživatel by měl projít hlavně drsnou sadu.

## 14. Odkazy

- yt-dlp a JS runtime: https://github.com/yt-dlp/yt-dlp/wiki/EJS
- Node.js 22 pro 32bit ARM (`linux-armv7l`): https://nodejs.org/dist/latest-v22.x/
- Neoficiální buildy (ARMv6): https://github.com/nodejs/unofficial-builds
- Components V2 v discord.py: `discord.ui.LayoutView` (od 2.6)
- Vzor nastavení, uvítání a novinek: soukromé repo `horakbrand/discordbot-KCDII-RP` (viz 6.8)
- Tohle repo: https://github.com/horakbrand/Chatbot-discord-JESUS
