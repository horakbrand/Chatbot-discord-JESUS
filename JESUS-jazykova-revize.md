# Jazyková revize – Ježíš Discord Bot

**Rozsah:** 499 návrhů ve 32 souborech.  
**Zkontrolovaná verze:** 3.0.2 „Genesis“, větev main, commit [2c5e93a](https://github.com/horakbrand/Chatbot-discord-JESUS/commit/2c5e93a523e0aa3ed107da6f5425b86f560c93f3), 22. 12. 2026.

## Jak s přehledem pracovat

- Každá položka má původní znění, návrh a číslo řádku v uvedeném commitu. U dlouhých řetězců jsou někdy uvedeny pouze měněné úseky, nikoli celý text.
- Zachovávám tykání, křesťanský motiv i sarkasmus. Popisy příkazů a nastavení jsou stručné; hlášky ve hrách mají být spíš suchý humor než obecné fráze a nucené vtípky. Herní slang ani drsný režim záměrně nemažu.
- ⏎ znamená nový řádek (původní zápis zpětné lomítko + n). Proměnné ve složených závorkách, Discord formátování, emoji a názvy příkazů jsou součástí textu; při přepisu zachovej jejich funkci.
- Nejde o patch ani změny zdrojového kódu. Repozitář jsem neupravoval a nic jsem neodesílal na GitHub. Návrhy nejsou nasazené.
- Biblické verše z Bible kralické v verses.json a vlastní biblické citáty v quotes.json ponechávám beze změny. U kvízu upravuji formulace, nikoli odpovědi a biblické reference; nejde o faktografickou revizi.
- Historické verze v changelogu a interní předávací dokument docs/V3_PLAN.md plošně nepřepisuji; technické komentáře, logy nesměřující k uživatelům, názvy proměnných, identifikátory a logiku jsem záměrně vynechal. Zásady soukromí a podmínky upravuji pouze jazykově, nikoli právně.

## Co ověřit před použitím

- **Kontaktní e-mail:** v privacy-policy.md je v úvodu matej@horakband.cz, ale níže, v README a podmínkách horakmat@email.cz. Ověř správný kontakt; nepřepisuji ho odhadem.
- **Historie funkcí:** oznámení v jesusbot/news.py pro 3.0.0 zmiňuje vypnutí sledování her a požehnání přes /soukromi. Od 3.0.1 to již neplatí. Historické oznámení lze ponechat, ale nepoužívej jeho znění jako popis aktuální verze.
- **README vs. nastavení:** například tvrzení o nočním klidu, četnosti požehnání a neoznačování členů je nutné chápat s ohledem na volitelné nastavení správce. U her zdarma se stejná nabídka eviduje 120 dní (viz docs/FREE_GAMES.md), nikoli navždy.
- **Instalátor Windows:** výpis na konci stále uvádí zrušený příkaz /modlitba; navrhuji text nahradit příkladem existující minihry.
- **Interní plán:** úvod docs/V3_PLAN.md stále označuje 3.0.2 jako necommitnutou, přestože na GitHubu už je. Stav nasazení na Raspberry Pi z repozitáře samotného neověřím.
- **Testy:** některé kontrolují přesné znění (např. tests/test_welcome.py, tests/test_stats.py, tests/test_minigames.py a tests/test_setup_panel.py). Pokud texty skutečně změníš, uprav odpovídající očekávání testů; testy jsem nad návrhy nespouštěl.

## Obsah

1. Hlavní dokumentace (25 návrhů)
2. Discord – příkazy, karty a zprávy (178 návrhů)
3. Herní a biblický obsah (186 návrhů)
4. Návody a další veřejné dokumenty (77 návrhů)
5. Instalační skripty (33 návrhů)

---

## 1. Hlavní dokumentace

### README.md

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/README.md) · 25 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 9–10 | Český Discord bot pro křesťanskou a herní komunitu: hudba z YouTube, biblické verše, požehnání ke hrám, minihry, statistiky serveru a hry zdarma. Nikoho zbytečně neoznačuje, | Český Discord bot s křesťanskou tematikou a trochou herního sarkasmu. Přehrává hudbu z YouTube, posílá biblické verše, žehná hráčům, nabízí minihry, sleduje statistiky serveru a upozorňuje na hry zdarma. Nikoho zbytečně neoznačuje, |
| 11 | v noci mlčí a všechno se nastavuje v jednom panelu. | respektuje noční klid a nastavení máš pohromadě v jednom panelu. |
| 19 | - 🎵 \*\*Hudba z YouTube\*\*: \`/play\` pustí odkaz, playlist i hledání, ovládá se tlačítky a fronta | - 🎵 \*\*Hudba z YouTube\*\*: přes \`/play\` přehraješ skladbu či playlist z odkazu nebo podle názvu. Přehrávání ovládáš tlačítky a fronta |
| 20 | přežije restart. yt-dlp si bot při problémech s YouTube aktualizuje sám. | přežije restart. Při problémech s YouTube si bot sám zkusí aktualizovat yt-dlp. |
| 22 | - 🎮 \*\*Požehnání ke hrám\*\*: když někdo začne hrát, bot mu popřeje (1× denně, s limitem a nočním klidem). | - 🎮 \*\*Požehnání ke hrám\*\*: když někdo spustí hru, bot mu popřeje. Četnost i noční klid lze nastavit. |
| 23 | - 🎲 \*\*Minihry\*\*: \`/minihra\` (doplň verš, ze které knihy, kdo to řekl, šibenice) a \`/biblicquiz\`, | - 🎲 \*\*Minihry\*\*: \`/minihra\` (doplňování veršů, poznávání biblických knih a citátů, šibenice) a \`/biblicquiz\`, |
| 25 | - 👥 \*\*\`/squadup\`\*\*: karta „kdo jde hrát“ s tlačítky Jdu / Nejdu, nikoho neoznačí. | - 👥 \*\*\`/squadup\`\*\*: svoláš spoluhráče pomocí karty s tlačítky Jdu a Nejdu. Bez upozornění pro ostatní. |
| 28 | - 🎁 \*\*Hry zdarma\*\*: Epic Games, Steam, GOG, itch.io a PlayStation Plus. Každá hra přijde jen | - 🎁 \*\*Hry zdarma\*\*: Epic Games, Steam, GOG, itch.io a PlayStation Plus. Bot posílá nové nabídky her |
| 29 | jednou, obchody si server vybere. | bez opakování; obchody si vybereš v nastavení serveru. |
| 31 | - 📣 \*\*Novinky\*\*: po aktualizaci bot sám napíše, co je nového (bez označení). | - 📣 \*\*Novinky\*\*: po aktualizaci bot sám pošle přehled změn, aniž by někoho označil. |
| 32 | - 🎨 \*\*Liturgické barvy\*\*: proužek zpráv podle církevního roku. | - 🎨 \*\*Liturgické barvy\*\*: barvy zpráv se mění podle liturgického období. |
| 34 | Bot \*\*nerozdává žádné role\*\*. Jedinou výjimkou je volitelná role pro nováčky, kterou vybere | Bot přiděluje pouze \*\*volitelnou roli pro nováčky\*\*, kterou vybere |
| 45 | &#124; \`/skip\` \`/pause\` \`/resume\` \`/stop\` \`/leave\` &#124; ovládání hudby (taky tlačítky pod přehrávačem) &#124; | &#124; \`/skip\` \`/pause\` \`/resume\` \`/stop\` \`/leave\` &#124; ovládání hudby (nebo tlačítky pod přehrávačem) &#124; |
| 47 | &#124; \`/voicetest\` &#124; 3s testovací tón (ověří voice a FFmpeg) &#124; | &#124; \`/voicetest\` &#124; třísekundový testovací tón (ověří hlasové připojení a FFmpeg) &#124; |
| 50 | &#124; \`/squadup &lt;hra&gt; [pocet] [kdy]\` &#124; sežene partu na hraní &#124; | &#124; \`/squadup &lt;hra&gt; [pocet] [kdy]\` &#124; pomůže ti najít spoluhráče &#124; |
| 51 | &#124; \`/profile [uzivatel]\` &#124; karta profilu (taky pravým klikem → Aplikace → 👤 Profil) &#124; | &#124; \`/profile [uzivatel]\` &#124; karta profilu (také pravým kliknutím → Aplikace → 👤 Profil) &#124; |
| 55 | &#124; \`/soukromi\` &#124; tvoje nastavení: oznámení nového levelu &#124; | &#124; \`/soukromi\` &#124; osobní nastavení oznámení o nových levelech &#124; |
| 72 | Všechno jde vypnout v \`/nastaveni\` → Zprávy. Kanály se vybírají tamtéž. | Automatické zprávy můžeš vypnout přes \`/nastaveni\` → Zprávy. Na stejném místě vybereš i kanály. |
| 86 | Potřeba: Raspberry Pi OS \*\*Bookworm\*\* (Python 3.11), FFmpeg, Node.js 22 (\`scripts/install-node.sh\`) | Co budeš potřebovat: Raspberry Pi OS \*\*Bookworm\*\* (Python 3.11), FFmpeg, Node.js 22 (\`scripts/install-node.sh\`) |
| 90 | \*\*Aktualizace kódu\*\* jdou z počítače přes \`git push\` na Pi (\`scripts/deploy.sh\`). Pi novou verzi | \*\*Aktualizace kódu\*\* se z počítače nasazují přes \`git push\` na Pi (\`scripts/deploy.sh\`). Pi novou verzi |
| 97 | Bot běží jen na Pi. Na počítači se pouští testy (bez sítě a bez tokenu): | Produkční verze bota běží na Raspberry Pi. Pro lokální vývoj stačí spustit testy (bez připojení k síti a bez tokenu): |
| 116 | &#124; [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) &#124; když něco nejde (hudba, voice, start) &#124; | &#124; [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) &#124; řešení problémů s hudbou, hlasovým připojením nebo spuštěním &#124; |
| 120 | &#124; [privacy-policy.md](privacy-policy.md) &#124; ochrana soukromí – co bot ukládá a jak to smazat &#124; | &#124; [privacy-policy.md](privacy-policy.md) &#124; ochrana soukromí – jaká data bot ukládá a jak požádat o jejich smazání &#124; |
| 130 | je třeba uvést a licenci zachovat. Komerční využití jen se souhlasem autora. Plný text: [LICENSE](LICENSE). | je třeba uvést a licenci zachovat. Komerční využití je možné pouze se souhlasem autora. Plný text: [LICENSE](LICENSE). |
| 137 | Šťastné hraní a požehnaný den! 🎵📖🎮 | Ať se daří ve hře i mimo ni. 🙏 |


## 2. Discord – příkazy, karty a zprávy

### jesusbot/cogs/welcome.py

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/cogs/welcome.py) · 5 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 52 | Ahoj {mention}, jsme moc rádi, že jsi dorazil(a)! 🙏 | Ahoj {mention}, rádi tě tu vidíme! 🙏 |
| 53 | Udělej si tu pohodlí, rozhlédni se po kanálech a klidně se ostatním představ – nikdo tu nekouše. | Rozhlédni se po serveru, projdi si kanály a klidně se zapoj do konverzace. |
| 56 | 📜 Než se rozjedeš, mrkni prosím na \*\*pravidla\*\* – jsou pod tlačítkem dole. | 📜 Nezapomeň si přečíst \*\*pravidla\*\*. Najdeš je pod tlačítkem níže. |
| 150 | je nás už {newcomer.people} | členů na serveru: {newcomer.people} |
| 167 | 🚶 \*\*{name}\*\* opustil(a) server. Ať tě Bůh provází na cestách! 🙏 | 🚶 \*\*{name}\*\* už není na serveru. Ať se ti daří i jinde. 🙏 |


### jesusbot/cogs/faith.py

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/cogs/faith.py) · 5 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 78 | Nový den, nová milost. Požehnané ráno! | Nový den, další šance. Požehnané ráno! |
| 79 | Ať je dnešek plný pokoje a dobrých lidí. | Ať máš dnes klid a kolem sebe dobré lidi. |
| 80 | Vstávej, svět na tebe čeká – a Bůh s tebou. | Dobré ráno! Trochu štěstí a Boží pomoc se dnes budou hodit. |
| 97 | Spi v pokoji Kristově. Zítra tě čeká nový den plný příležitostí. | Pro dnešek už stačí. Dobře si odpočiň a zítra zase s čistou hlavou. |
| 107 | \*Ať vám to zítra jde ještě líp!\* 🙏 | \*Díky za dnešní hraní. Zítra zase!\* 🙏 |


### jesusbot/cogs/freegames.py

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/cogs/freegames.py) · 4 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 94 | \*\*{len(shown)}\*\* zdarma teď ⏎ Rychle si je vyzvedni – po skončení akce už zdarma nebudou. 🙏 | Aktuální nabídky zdarma: \*\*{len(shown)}\*\* ⏎ Nezapomeň si hry vyzvednout, než akce skončí. |
| 96 | Teď nic zdarma není, ale brzy bude: | Momentálně nic zdarma není. Na další nabídky si chvíli počkáme: |
| 102 | Steam/GOG/itch.io: data z GamerPower.com | Steam, GOG a itch.io: GamerPower.com |
| 130 | Teď nejsou žádné hry zdarma. | Momentálně tu nejsou žádné nabídky her zdarma. |


### jesusbot/cogs/admin.py

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/cogs/admin.py) · 9 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 31 | YouTube video, playlist i vyhledávání (také /yt) | skladba či playlist z YouTube podle odkazu nebo názvu (také /yt) |
| 41 | sežeň partu na hraní – nikoho neoznačí | svolej spoluhráče bez upozornění |
| 42 | tvůj level, XP, hry a žebříček serveru | profily hráčů, XP, levely a žebříčky |
| 48 | pro adminy: kanály, zprávy, požehnání ke hrám, hry zdarma, nováčci | pro správce: kanály, zprávy, požehnání ke hrám, hry zdarma a uvítání |
| 49 | pro adminy: kontrola, jestli vše funguje | pro správce: kontrola funkčnosti bota |
| 70 | Pravým klikem na uživatele | Klikni pravým tlačítkem na uživatele |
| 103 | Diagnostika bota (pro adminy) | Diagnostika bota (pro správce) |
| 104 | Zkusit naostro načíst video z YouTube (trvá pár sekund) | Otestovat načtení videa z YouTube (trvá pár sekund) |
| 115 | ve voice | v hlasových kanálech |


### jesusbot/cogs/setup_panel.py

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/cogs/setup_panel.py) · 36 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 57 | nepovinné · co je v botovi nového, po každé aktualizaci · nikoho neoznačí | volitelné · přehled změn po aktualizaci bota · bez označování |
| 61 | nepovinné · hlášení o problémech a aktualizacích | volitelné · hlášení o problémech a aktualizacích |
| 62 | hlášení chodí vlastníkovi bota do soukromé zprávy | hlášení dostává vlastník bota soukromou zprávou |
| 78 | sem přijde uvítací karta a rozloučení | kanál pro uvítání nových členů a rozloučení |
| 82 | nepovinné · kam vede tlačítko Pravidla na uvítací kartě | volitelné · kanál, na který odkazuje tlačítko Pravidla |
| 97 | 9:00 · pozdrav a verš dne, o svátcích sváteční přání | 9:00 · ranní pozdrav a verš dne, o svátcích tematické přání |
| 99 | 19:00 · kdo nejvíc hrál a kolik XP padlo | 19:00 · nejaktivnější hráči a počet získaných XP |
| 104 | 22:00–8:00 žádná požehnání ke hrám | 22:00–8:00 · bez požehnání ke hrám |
| 105 | označí jen jeho | označí pouze nového člena |
| 109 | oznámí v kanálu, když dosáhneš nového levelu | pošle oznámení do kanálu při dosažení nového levelu |
| 113 | doporučeno · nikoho nezahltí | doporučeno · méně zpráv v kanálu |
| 120 | jako ve v2 · občas od plic | sarkasmus a občas i sprosté slovo |
| 161 | podle názvu z v2. Vyber ho tady, ať to vydrží i přejmenování. | podle názvu z verze 2. Vyber ho zde, aby nastavení fungovalo i po přejmenování. |
| 164 | bot potřebuje {', '.join(missing)}. | bot potřebuje tato oprávnění: {', '.join(missing)}. |
| 175 | bot potřebuje {', '.join(missing)}. | bot potřebuje tato oprávnění: {', '.join(missing)}. |
| 240 | Změny se ukládají hned po výběru. Tuto zprávu vidíš jen ty. | Změny se ukládají automaticky. Tento panel vidíš jen ty. |
| 268 | Poslat nejnovější novinky | Poslat poslední novinky |
| 284 | \*\*🎮 Kdy požehnat, když někdo začne hrát\*\* | \*\*🎮 Četnost požehnání ke hrám\*\* |
| 291 | \*\*🗣️ Tón hlášek\*\* ⏎ -# Čistý tón používá jen slušné hlášky, drsný přidá i ty od plic. | \*\*🗣️ Tón hlášek\*\* ⏎ -# Čistý režim je bez vulgarit. Drsný přidává ostřejší humor a sprostá slova. |
| 299 | Kolik požehnání ke hrám bot za den nejvýš pošle. | Maximální počet požehnání ke hrám za den. |
| 314 | ze kterých posílat hry (platí i pro /freegames na tomhle serveru) | z nichž bot posílá nabídky (platí i pro /freegames na tomto serveru) |
| 326 | Roli bot nikomu nedává – lidi si ji berou sami (třeba přes Kanály a role). | Bot tuto roli nepřiděluje. Členové si ji mohou vybrat sami, například přes Kanály a role. |
| 334 | jsou jen řádek v přehledu – samostatně nechodí. | se zobrazí pouze v přehledu, nikoli v samostatné zprávě. |
| 340 | bot ji dá každému, kdo se nově připojí | bot ji přidělí novým členům |
| 341 | Jinou roli bot nedává ani nevytváří. | Bot jiné role nepřiděluje ani nevytváří. |
| 342 | v seznamu rolí níž než role bota | v seznamu rolí níže než role bota |
| 346 | Žádná role – nováčci nic nedostanou | Bez role pro nové členy |
| 360 | Text uvítání je pevný a stejný na všech serverech. Jak vypadá, ukáže náhled. | Uvítací text je stejný na všech serverech. Jeho podobu si můžeš prohlédnout v náhledu. |
| 449 | Tuhle roli bot označovat nebude – vyber roli, kterou si lidi berou sami. | Tuto roli nelze použít k označování. Vyber roli, kterou si členové mohou zvolit sami. |
| 468 | Nejnovější novinky poslány do | Poslední novinky byly odeslány do |
| 469 | Novinky nejde poslat – vyber kanál 📣 Novinky a zkontroluj, že do něj bot smí psát. | Novinky se nepodařilo odeslat. Vyber kanál 📣 Novinky a zkontroluj oprávnění bota. |
| 476 | Náhled jde jen na serveru. | Náhled je dostupný pouze na serveru. |
| 478 | Náhled – takhle uvidí uvítání nováček (tady bez označení): | Náhled uvítací karty (bez označení): |
| 494 | Role pro nováčky zrušena – bot nebude dávat žádnou roli. | Role pro nováčky byla odebrána z nastavení. Bot už ji nebude přidělovat. |
| 512 | Platí na všech serverech s Ježíš Botem. Tuto zprávu vidíš jen ty. | Nastavení platí na všech serverech, kde Ježíš Bot působí. Vidíš ho jen ty. |
| 545 | Nastavení bota na serveru – kanály, zprávy, požehnání, nováčci (pro adminy) | Nastavení bota na serveru – kanály, zprávy, požehnání a uvítání (pro správce) |


### jesusbot/cogs/games.py

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/cogs/games.py) · 17 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 51 | Tohle je kvíz někoho jiného – spusť si vlastní přes \`/biblicquiz\`. | Tento kvíz patří jinému hráči. Vlastní spustíš příkazem \`/biblicquiz\`. |
| 54 | Na tuhle otázku už jsi odpověděl(a). | Na tuhle otázku už jsi odpovídal(a). |
| 67 | ❌ Vedle! Na tuhle otázku už odpovídat nemůžeš. | ❌ To není správně. Na další pokus počkej do nové otázky. |
| 86 | Biblický kvíz – sám, nebo s ostatními (kdo dřív, ten víc) | Biblický kvíz – hraj samostatně nebo soutěž s ostatními |
| 87 | Jak těžké otázky | Obtížnost otázek |
| 87 | Hrát s ostatními v kanálu (kdo dřív odpoví správně) | Hrát s ostatními v kanálu (bod získá nejrychlejší správná odpověď) |
| 89 | 🟢 Lehká | 🟢 Snadná |
| 103 | V tomhle kanálu už kvíz běží – počkej na konec. | V tomto kanálu už kvíz běží. Počkej, až skončí. |
| 121 | 👥 Skupina – kdo dřív | 👥 Skupina – rozhoduje rychlost |
| 122 | Připravit… | Připrav se… |
| 142 | \*\*{discord.utils.escape_markdown(view.winner.display_name)}\*\* byl(a) nejrychlejší! | Nejrychlejší správná odpověď: \*\*{discord.utils.escape_markdown(view.winner.display_name)}\*\*! |
| 144 | ⌛ Nikdo to netrefil. | ⌛ Nikdo neodpověděl správně. |
| 162 | Tentokrát nikdo nebodoval. Příště to vyjde! 🙏 | Tentokrát bez bodu. Zkusíte to příště? 🙏 |
| 166 | Body = XP (první 3 kvízy denně) | XP se udělují za první 3 kvízy denně |
| 169 | 🏆 Výborně, znáš Písmo! | 🏆 Výborně! V Bibli se opravdu vyznáš. |
| 169 | 📖 Příště to bude lepší! | 📖 Ještě je co dohánět. Příště to zkus znovu! |
| 172 | 0 (denní limit kvízů s XP vyčerpán) | 0 (denní limit XP za kvízy už je vyčerpaný) |


### jesusbot/cogs/minigames.py

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/cogs/minigames.py) · 15 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 143 | Řekl(a) to \*\*{q.who}\*\* | Autor výroku: \*\*{q.who}\*\* |
| 216 | 💀 Konec. Hledané slovo: | 💀 Došly pokusy. Hledané slovo: |
| 221 | 👥 Tipuje kdokoli z kanálu | 👥 Hádat může kdokoli v kanálu |
| 222 | písmeno A odkryje i Á | lze hádat bez diakritiky |
| 242 | Tohle je hra někoho jiného – spusť si vlastní přes \`/minihra\`. | Tato hra patří jinému hráči. Vlastní spustíš příkazem \`/minihra\`. |
| 261 | 👥 Kdo dřív, ten víc | 👥 Bod získá nejrychlejší správná odpověď |
| 275 | Tuhle otázku už jsi tipoval(a). | Na tuhle otázku už jsi odpovídal(a). |
| 279 | ❌ Vedle! Tuhle otázku už netipuješ. | ❌ To není správně. Další pokus máš až u nové otázky. |
| 406 | ⌛ Nikdo dlouho netipoval. | ⌛ Hra skončila kvůli neaktivitě. |
| 420 | Diakritika nevadí · špatný tip stojí jeden život | Diakritiku psát nemusíš · chybný tip stojí jeden život |
| 444 | Ze které knihy Bible je tenhle verš? | Ze které biblické knihy pochází tento verš? |
| 449 | Kdo z Bible to řekl? | Poznej biblickou postavu podle výroku |
| 462 | Na tuhle hru teď nemám obsah. | Tuhle minihru teď nemám z čeho sestavit. Zkus jinou. |
| 485 | ⌛ Nikdo to netrefil. | ⌛ Nikdo neodpověděl správně. |
| 495 | 🔁 Další = nová otázka ve stejné zprávě | 🔁 Tlačítkem Další spustíš novou otázku |


### jesusbot/cogs/squad.py

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/cogs/squad.py) · 13 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 33 | ✅ Parta je kompletní – hurá do hry! | ✅ Parta je kompletní. Můžete vyrazit do hry! |
| 35 | 🔒 Svolavatel partu uzavřel. | 🔒 Nábor spoluhráčů byl uzavřen. |
| 62 | Už jdeš 👍 | Už jsi na seznamu. 👍 |
| 69 | Partu svoláváš ty – když se nehraje, uzavři ji tlačítkem 🔒. | Tahle parta je tvoje. Pokud se hrát nebude, uzavři ji tlačítkem 🔒. |
| 71 | V partě nejsi. | Nejsi na seznamu hráčů. |
| 76 | Partu může uzavřít jen ten, kdo ji svolal. | Partu může uzavřít její zakladatel nebo člen s oprávněním spravovat zprávy. |
| 103 | Party jsou teď vypnuté. | Hledání spoluhráčů momentálně není dostupné. |
| 127 | Svolal(a) &lt;@{state['host']}&gt; · zavře se | Zakladatel: &lt;@{state['host']}&gt; · automatické uzavření |
| 127 | nikoho neoznačuju | bez upozornění |
| 182 | Sežeň partu na hru – karta s tlačítky Jdu / Nejdu, nikoho neoznačí | Svolej spoluhráče pomocí karty s tlačítky Jdu a Nejdu |
| 183 | Na co jdete | Jakou hru chcete hrát |
| 183 | Kolik vás má být včetně tebe (prázdné = bez limitu) | Počet hráčů včetně tebe (bez výběru není počet omezený) |
| 200 | Uzavři ji tlačítkem 🔒, nebo počkej, až se zavře sama. | Nejdřív ji uzavři tlačítkem 🔒 nebo počkej na automatické uzavření. |


### jesusbot/cogs/stats.py

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/cogs/stats.py) · 10 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 135 | Čí profil zobrazit (prázdné = tvůj) | Čí profil chceš zobrazit? (Bez výběru se zobrazí tvůj.) |
| 196 | 🎮 Nejvíc odehráno | 🎮 Nejvíce odehraných hodin |
| 197 | 📅 Nejvíc odehráno tento týden | 📅 Nejvíce odehraných hodin tento týden |
| 217 | Statistiky serveru – lidé, hraní, hudba, tento týden | Statistiky serveru – členové, hry, hudba a tento týden |
| 268 | 👥 Lidé | 👥 Členové |
| 291 | Hodiny a hry: členové serveru | Odehrané hodiny a hry členů serveru |
| 293 | Skladby a XP se tu počítají od přechodu na v3 | Skladby a XP evidujeme od přechodu na verzi 3 |
| 314 | Tento týden je klid. Užijte si odpočinek! 🕊️ | Tento týden se zatím moc nehrálo. I odpočinek je potřeba. 🕊️ |
| 397 | \*\*{discord.utils.escape_markdown(member.display_name)}\*\* dosáhl(a) levelu \*\*{info.level}\*\* – {info.title}! | \*\*{discord.utils.escape_markdown(member.display_name)}\*\* má nový level \*\*{info.level}\*\* – {info.title}! Gratulujeme. |
| 398 | Oznámení vypneš v /soukromi | Oznámení můžeš vypnout v /soukromi |


### jesusbot/cogs/music.py

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/cogs/music.py) · 26 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 472 | Ve frontě jsou méně než 2 skladby. | K zamíchání fronty potřebuješ alespoň dvě skladby. |
| 575 | Samooprava je vypnutá | Automatická aktualizace yt-dlp je vypnutá |
| 585 | Funguje jen na serveru. | Tento příkaz funguje pouze na serveru. |
| 592 | Musíš být se mnou v kanálu | Pro ovládání hudby se ke mně připoj do kanálu |
| 621 | Nepodařilo se připojit k voice | Nepodařilo se připojit k hlasovému kanálu |
| 656 | Nejdřív se připoj do voice kanálu. | Nejdřív se připoj do hlasového kanálu. |
| 672 | Nepodařilo se připojit do voice kanálu. Zkus to prosím znovu. | Nepodařilo se připojit do hlasového kanálu. Zkus to prosím znovu. |
| 682 | Playlist nejde načíst | Playlist se nepodařilo načíst |
| 690 | Duplicity přeskočeny: | Přeskočené duplicitní skladby: |
| 698 | Tohle nejde přehrát | Tuto skladbu se nepodařilo přehrát |
| 714 | ➕ Ve frontě jako {len(player.queue)}.: | ➕ Pozice ve frontě: {len(player.queue)} – |
| 722 | Pusť hudbu z YouTube – odkaz, playlist nebo název skladby | Přehraj hudbu z YouTube podle odkazu nebo názvu, včetně playlistů |
| 723 | Odkaz na YouTube (video/playlist) nebo co hledat | Odkaz na video či playlist, případně název skladby |
| 777 | ▶️ Pokračuju! | ▶️ Pokračuji v přehrávání. |
| 780 | Nic není pozastavené. | Přehrávání není pozastavené. |
| 782 | Zastav hudbu, vyčisti frontu a odpoj se | Zastav přehrávání, vyprázdni frontu a odpoj bota |
| 792 | Odpoj bota z voice kanálu | Odpoj bota z hlasového kanálu |
| 797 | Nejsem ve voice kanálu. | Nejsem připojený k hlasovému kanálu. |
| 805 | 👋 Odcházím. Požehnaný den! | 👋 Odpojuji se. Zase někdy! |
| 836 | Ve frontě jsou méně než 2 skladby. | K zamíchání fronty potřebuješ alespoň dvě skladby. |
| 846 | Ve frontě je jen {len(player.queue)} skladeb. | Taková pozice ve frontě není. Počet skladeb: {len(player.queue)}. |
| 869 | Otestuj zvuk – bot zahraje 3 s tón | Otestuj zvuk – bot přehraje třísekundový tón |
| 884 | Připoj se do voice kanálu. | Připoj se do hlasového kanálu. |
| 899 | Přehrání tónu selhalo | Testovací tón se nepodařilo přehrát |
| 904 | odezva voice {latency:.0f} ms | odezva hlasového připojení {latency:.0f} ms |
| 972 | 🔄 Jsem zpátky – pokračuju ve frontě | 🔄 Jsem zpátky a pokračuji v přehrávání |


### jesusbot/cogs/maintenance.py

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/cogs/maintenance.py) · 5 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 159 | ✅ yt-dlp aktualizovaný | ✅ yt-dlp byl aktualizován |
| 166 | 🎵 YouTube nejde ani po aktualizaci | 🎵 Přehrávání z YouTube nefunguje ani po aktualizaci |
| 195 | Bot před tímhle startem {n}× skončil bez čistého vypnutí (pád nebo výpadek). | Počet předchozích ukončení bota bez řádného vypnutí: {n} (pád nebo výpadek). |
| 199 | ⚠️ Bot minule spadl | ⚠️ Bot nebyl naposledy řádně ukončen |
| 224 | Tohle smí jen vlastník bota. | Tuto akci může provést pouze vlastník bota. |


### jesusbot/news.py

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/news.py) · 15 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 27 | Oprava pro hráče s Medalem 🎬 | Medal už nezdvojuje herní statistiky 🎬 |
| 29 | Kdo nahrává klipy přes Medal, už nedostane požehnání ke hře dvakrát. | Pokud nahráváš klipy přes Medal, bot ti už nebude žehnat dvakrát za stejnou hru. |
| 30 | Hodiny z Medalu se přičtou ke správné hře, takže v profilu a žebříčcích už nebude  | Hodiny zaznamenané pod názvem hry s Medalem se přičtou ke správné hře. V profilu a žebříčcích už tak nebude  |
| 38 | Odehrané hodiny se teď počítají všem, kdo hrají – žebříčky a statistiky serveru jsou tak  | Odehrané hodiny se nově počítají všem, kdo na Discordu sdílejí, co hrají. Žebříčky a statistiky serveru jsou tak  |
| 40 | Požehnání ke hrám chodí všem hráčům, jak ho nastaví správce serveru | Požehnání ke hrám se řídí nastavením správce serveru |
| 40 | (nejvýš 1× denně,  | (ve výchozím režimu 1× denně,  |
| 41 | V \*\*/soukromi\*\* zůstalo jen oznámení nového levelu. | V \*\*/soukromi\*\* si nově nastavuješ pouze oznámení o nových levelech. |
| 46 | Ježíš Bot v3 je tady ✝️ | Ježíš Bot v3 je tady! ✝️ |
| 51 | Jde to hrát i společně s ostatními v kanálu. | Všechny minihry si můžeš zahrát i s ostatními v kanálu. |
| 52 | \*\*/squadup\*\* sežene partu na hraní: kartu s tlačítky Jdu / Nejdu, nikoho neoznačí. | Přes \*\*/squadup\*\* svoláš spoluhráče pomocí tlačítek Jdu a Nejdu, bez upozornění pro ostatní. |
| 53 | \*\*/profile\*\* je nová karta s levelem, postupem k dalšímu levelu a nejhranějšími hrami. | Příkaz \*\*/profile\*\* nově zobrazí tvůj level, postup na další úroveň a nejhranější hry. |
| 54 | Nová hudba: \*\*/play\*\* pustí odkaz i hledání z YouTube, ovládá se tlačítky pod přehrávačem  | Hudbu z YouTube nyní přehraješ přes \*\*/play\*\* podle odkazu nebo názvu. Ovládáš ji tlačítky pod přehrávačem  |
| 56 | jak jde tento týden. | jak vypadá aktivita za tento týden. |
| 57 | Hry zdarma nově i z itch.io a u Epicu uvidíš, co bude zdarma brzy. | Nově najdeš i hry zdarma z itch.io. U Epic Games uvidíš také chystané nabídky. |
| 59 | Nováčky může bot vítat uvítací kartou a s odcházejícími se krátce rozloučí. | Bot nově vítá příchozí členy uvítací kartou a loučí se s odcházejícími. |


### jesusbot/core/bot.py

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/core/bot.py) · 4 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 141 | Tenhle příkaz funguje jen na serveru. | Tento příkaz funguje pouze na serveru. |
| 144 | Na tohle nemáš oprávnění. | K této akci nemáš potřebné oprávnění. |
| 147 | Tohle teď nejde. | Tato akce momentálně není dostupná. |
| 151 | Něco se pokazilo. Zkus to prosím znovu – chyba je zapsaná v logu. | Něco se pokazilo. Zkus to prosím znovu. Podrobnosti o chybě jsem uložil do logu. |


### jesusbot/core/permissions.py

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/core/permissions.py) · 3 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 54 | Role {role.name} patří integraci nebo botovi, tu nejde přidělit. | Role {role.name} je spravována integrací nebo botem, proto ji nelze ručně přidělit. |
| 57 | tu nováčkům automaticky nedám. | nelze ji tedy automaticky přidělovat nováčkům. |
| 72 | Role {role.name} musí být v seznamu rolí níž než role bota. | Role {role.name} musí být v seznamu rolí níže než role bota. |


### jesusbot/core/settings.py

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/core/settings.py) · 1 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 57 | 🛠️ Log pro adminy | 🛠️ Log pro správce |


### jesusbot/core/calendar.py

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/core/calendar.py) · 5 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 143 | Den poslední večeře. Ať jsme jedno u jednoho stolu. | Den poslední večeře. Ať nás společný stůl spojuje. |
| 147 | Radost Velikonoc pokračuje. Krásné pondělí! | Krásné Velikonoční pondělí! Užij si sváteční den. |
| 159 | Díky věrozvěstům, kteří k nám přinesli víru i písmo. | Připomínáme věrozvěsty, kteří k nám přinesli víru a písmo. |
| 162 | Slavnost všech svatých – i těch nenápadných, co žili vedle nás. | Slavnost všech svatých – i těch, jejichž jména neznáme. |
| 168 | Díky za uplynulý rok – za všechno dobré i za to, co nás naučilo. | Díky za uplynulý rok, za všechno dobré i za to, co jsme se naučili. |


### jesusbot/services/ytdlp.py

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/services/ytdlp.py) · 5 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 91 | video je omezené věkem | video má věkové omezení |
| 95 | video je jen pro členy kanálu | video je dostupné pouze členům kanálu |
| 97 | nic jsem nenašel | nenašel jsem žádné odpovídající video |
| 99 | tenhle odkaz neumím přehrát | tento odkaz nelze přehrát |
| 104 | výpadek sítě, zkus to za chvíli | problém s připojením, zkus to za chvíli |


## 3. Herní a biblický obsah

### jesusbot/content/blessings.json

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/content/blessings.json) · 29 návrhů

| Řádek | Kontext | Před | Po |
|---:|---|---|---|
| 6 | obecne · čistý | Ať tě Bůh provází v každém kroku a ať tvůj den voní pokojem. 🙏 | Ať tě Bůh provází, kamkoli dnes zamíříš. 🙏 |
| 8 | obecne · čistý | Přeji ti pokoj v srdci, radost v duši a lidi, se kterými je dobře. 💫 | Ať máš dnes klid a kolem sebe lidi, se kterými je ti dobře. 💫 |
| 9 | obecne · čistý | Ať se ti daří víc, než si zasloužíš, a ať to umíš přijmout s vděčností. 🌟 | Ať se ti dnes daří. A nezapomeň, že i štěstí je někdy dar shůry. 🌟 |
| 11 | obecne · čistý | Ať máš dnes odvahu na to těžké a klid na to, co změnit nejde. 🦁 | Ať máš odvahu zvládnout, co je těžké, a klid přijmout, co nezměníš. 🦁 |
| 13 | obecne · čistý | Ať tě nic nezlomí, a když už, ať je vedle tebe někdo, kdo tě zvedne. 🤝 | Ať máš vždycky někoho, kdo tě podrží, když se zrovna nedaří. 🤝 |
| 15 | obecne · čistý | Ať tvoje cesta vede tam, kde je světlo. ☀️ | Ať dnes najdeš cestu i tam, kde ji nečekáš. ☀️ |
| 19 | obecne · čistý | Požehnaný den, plný malých zázraků, kterých si všimneš. ✨ | Požehnaný den! I drobnosti někdy stojí za to. ✨ |
| 21 | obecne · čistý | Ať v tobě víc roste vděčnost než starosti. 🌱 | Ať máš dnes víc důvodů k radosti než ke starostem. 🌱 |
| 23 | obecne · čistý | Ať tě andělé hlídají – i když jedeš 120 na dálnici. 👼 | Andělé strážní nejsou náhradou za brzdy. Šťastnou cestu! 👼 |
| 24 | obecne · čistý | Ať je tvůj den lehký jako peříčko a tvoje káva silná jako víra. ☕ | Když už nestačí víra, snad pomůže pořádné kafe. ☕ |
| 25 | obecne · čistý | Ať tě dnes nic nevyvede z míry – a když jo, ať se rychle vrátíš. 🧘 | Ať tě dnes nic nerozhodí. A když jo, neztrácej hlavu. 🧘 |
| 26 | obecne · čistý | Ať máš kolem sebe lidi, kteří tě podrží, a buď tím člověkem pro ostatní. 👥 | Ať máš kolem sebe lidi, kteří tě podrží. Ať se na tebe můžou spolehnout i oni. 👥 |
| 27 | obecne · čistý | Ať ti dobro, které rozdáváš, jednou dvakrát vrátí. 🔁 | Ať se ti dobro, které děláš pro ostatní, jednou vrátí. 🔁 |
| 32 | obecne · čistý | Ať ti dnes všechno dobré přijde včas. ⏰ | Ať dnes všechno dobře dopadne. A ideálně i včas. ⏰ |
| 36 | obecne · drsný | Ať tě dnes žádnej debil nevytočí – a když jo, ať máš trpělivost svatýho. 😇 | Ať tě dnes žádnej debil nevytočí. A když jo, drž se přikázání. 😇 |
| 37 | obecne · drsný | Ať ti wifi nepadá, baterka vydrží a lidi kolem tebe neotravujou. 🙏 | Ať ti nepadá Wi-Fi, vydrží baterka a všichni ti dají chvíli pokoj. 🙏 |
| 39 | obecne · drsný | Ať máš štěstí jak Jákob a nervy jak Jób. 😤 | Ať máš štěstí jako Jákob a trpělivost jako Jób. 😤 |
| 40 | obecne · drsný | Ať tě Pán ochrání před blbci, protože před sebou tě ochránit nemusí. 😉 | Ať tě Pán chrání před blbci. Sám před sebou se musíš chránit taky. 😉 |
| 42 | obecne · drsný | Ať tvoje ex přejde na Linux a už se neozve. 🐧 | Odpouštět se má. Odpovídat na zprávy od ex už nemusíš. 🙏 |
| 43 | obecne · drsný | Ať ti šéf/učitel dneska dá pokoj a kafe je zadarmo. ☕ | Ať ti dnes dají pokoj v práci i ve škole a kafe je zadarmo. ☕ |
| 50 | hrani · čistý | Ať ti sedne každá hra a spoluhráči jsou fér. 🎮 | Ať se ti dnes daří ve hře a máš kolem sebe férové spoluhráče. 🎮 |
| 57 | hrani · čistý | Ať ti dnešní session dá víc úsměvů než rage-quitů. 😄 | Ať se dnes při hraní víc směješ, než vztekáš. 😄 |
| 58 | hrani · čistý | Ať se ti podaří ten move, na kterém pracuješ už týden. 🎯 | Ať se ti konečně povede to, co zkoušíš už celý týden. 🎯 |
| 59 | hrani · čistý | Ať je každý tvůj respawn s novou chutí. 🔁 | Každý respawn je nová šance. Tentokrát ji využij. 🔁 |
| 60 | hrani · čistý | Ať tě hra baví a ne vysává. Nezapomeň na pitný režim! 💧 | Hraj, dokud tě to baví. A občas se taky napij. 💧 |
| 61 | hrani · čistý | Ať je tvůj tým sehraný a mikrofon čistý. 🎧 | Ať tým spolupracuje a na mikrofonu není slyšet celý obývák. 🎧 |
| 64 | hrani · drsný | Ať tě nepotkaj žádnej cheater a tvůj tým nehraje jak banda lemur. 🐒 | Ať nenarazíš na žádnýho cheatera a tvůj tým nehraje jako banda lemurů. 🐒 |
| 65 | hrani · drsný | Ať máš AIM jak sniper a spoluhráče, co aspoň nekrmí. 🎯 | Ať ti sedne aim a máš spoluhráče, co aspoň nekrmí soupeře. 🎯 |
| 67 | hrani · drsný | Ať tvůj tým poslouchá calls a ne jen sám sebe. 📢 | Ať tvůj tým poslouchá cally a nevypíná mozek, když někdo promluví. 📢 |


### jesusbot/content/games.json

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/content/games.json) · 122 návrhů

| Řádek | Kontext | Před | Po |
|---:|---|---|---|
| 16 | Žánr: fps · čistý | Ať ti sedí každá rána a crosshair je pevný jako tvoje víra. 🎯 | Ať ti dnes sedí aim. Zázraky sice umím, ale mířit musíš sám. 🎯 |
| 18 | Žánr: fps · čistý | Ať tě nikdo nepředběhne na rohu a každý peek vyjde. 👀 | Ať ti každý peek vyjde a soupeř tě nepřekvapí za rohem. 👀 |
| 34 | Žánr: battleroyale · čistý | Ať vydržíš až do posledního kruhu – a ještě dál. 👑 | Ať se dostaneš do posledního kruhu a tentokrát ho i vyhraješ. 👑 |
| 68 | Žánr: mmo · čistý | Ať je tvoje guilda věrná a raid bez wipe. 🛡️ | Ať tvoje guilda drží při sobě a raid zvládnete bez wipeu. 🛡️ |
| 73 | Žánr: mmo · drsný | Ať se nikdo v raidu neAFKuje na wc zrovna u bosse. 🚽 | Ať nikdo nezmizí na WC zrovna před bossem. 🚽 |
| 89 | Žánr: rpg · čistý | Ať tvoje cesta vede k velkým příběhům a ještě lepším rozhodnutím. 🧙 | Ať zažiješ pořádný příběh a nemusíš kvůli každému rozhodnutí načítat save. 🧙 |
| 91 | Žánr: rpg · čistý | Ať tvůj build drží a příběh tě vtáhne. 📜 | Ať ti build funguje i proti prvnímu pořádnému bossovi. 📜 |
| 108 | Žánr: openworld · čistý | Ať objevíš každé skryté místo a mapa ti nikdy nedojde. 🗺️ | Ať při průzkumu vždycky najdeš něco, co za tu cestu stojí. 🗺️ |
| 155 | Žánr: horror · čistý | Ať tě strach nezastaví a baterka nevybije. 🔋 | Ať tě nezastaví strach ani vybitá baterka. 🔋 |
| 174 | Žánr: sandbox · čistý | Ať máš nápady jako Noe při stavbě archy. 🛶 | Noe postavil archu. Tak uvidíme, co zvládneš ty. 🛶 |
| 218 | Žánr: sport · čistý | Ať ti padne každý gól a tvůj tým hraje jako jeden muž. ⚽ | Ať proměníš svoje šance a tým hraje jako celek. ⚽ |
| 219 | Žánr: sport · čistý | Ať máš fair play a výhru navrch. 🏆 | Ať vyhraješ a obejde se to bez zbytečných faulů. 🏆 |
| 223 | Žánr: sport · drsný | Ať ti nepadne gól z nesmyslné střely přes půl hřiště. 🥅 | Ať zase nedostaneš gól z nesmyslné střely přes půl hřiště. 🥅 |
| 298 | Žánr: roguelike · čistý | Ať ti RNG přeje a každý run je o kousek dál. 🎲 | Ať ti RNG přeje a s každým runem se dostaneš o kousek dál. 🎲 |
| 339 | Žánr: party · drsný | Ať kamarádství přežije tuhle hru. Nebo aspoň většina. 💔 | Ať po téhle hře ještě zůstanete kamarádi. Aspoň někteří. 💔 |
| 372 | Žánr: extraction · čistý | Ať najdeš exit včas a loot stojí za to. 🚪 | Ať stihneš extrakci a neseš si loot, který za to stojí. 🚪 |
| 395 | Žánr: cards · drsný | Ať tvůj soupeř dostane tu nejhorší ruku v historii. 😈 | Ať soupeř dostane tak mizerné karty, že mu nepomůže ani modlitba. 😈 |
| 467 | Žánr: milsim · čistý | Ať drží rozkazy, rádio i morálka. 🪖 | Ať platí rozkazy, funguje rádio a drží se morálka. 🪖 |
| 486 | League of Legends · drsný | Ať tě \*\*toxicita\*\* mine obloukem ↩️ a spoluhráči konečně pochopí, že \*\*věž se nepushuje sama\*\*! 🏰 | Ať se dnes obejdeš bez hádek v chatu a spoluhráči pochopí, že věž se sama nezboří. 🏰 |
| 497 | Counter-Strike 2 · čistý | Ať ti sedne \*\*AIM\*\* 🎯, ekonomika drží a smoky padají přesně. 💨 | Ať ti sedí aim, vychází ekonomika a smoky neletí na vlastní tým. 💨 |
| 500 | Counter-Strike 2 · drsný | Ať ti sedne \*\*AIM\*\* 🎯 a nenarazíš na žádnýho \*\*bota\*\* 🤖. | Ať ti sedí aim a protivník nemá lepší přehled o mapě než já z nebe. 🎯 |
| 511 | Counter-Strike: Global Offensive · čistý | Ať tě \*\*AIM\*\* podrží 🎯 a tým hraje jako jeden. 🤝 | Ať ti sedí aim a tým konečně hraje spolu. 🤝 |
| 514 | Counter-Strike: Global Offensive · drsný | Ať tě \*\*AIM\*\* podrží 🎯 a tvůj \*\*tým\*\* nestojí za \*\*hovno\*\*! 💩 | Ať ti sedí aim a tvůj tým dnes nestojí za hovno. 🎯 |
| 525 | Satisfactory · drsný | Ať ti \*\*továrna\*\* jede plynule ⚙️ a ne jako by ji stavěl nějakej \*\*ožrala\*\*! 🍺 | Ať továrna běží a nevypadá, že ji projektoval někdo po deseti pivech. ⚙️ |
| 552 | Mafia · čistý | Buď jako Tommy – \*\*čest\*\* je to jediné, co tě drží nad vodou. 👔 | V Lost Heaven se hodí mít čest i pořádnou výmluvu, Tommy. 👔 |
| 555 | Mafia · drsný | Pamatuj, \*\*Přátelství je sračka\*\* 🤫. Buď jako Tommy. \*\*Čest\*\* je to jediný, co tě drží nad vodou. 👔 | V Lost Heaven si radši dávej pozor, komu věříš. Ani nejlepší kamarád tě nemusí vytáhnout z průšvihu. 👔 |
| 587 | Mafia: The Old Country · čistý | Ať tě Sicílie přijme do rodiny a čest zůstane neposkvrněná. 🍋 | Ať tě Sicílie přijme do rodiny. Hlavně si dávej pozor, komu co slíbíš. 🍋 |
| 624 | Resident Evil 7 · čistý | Ať noc u \*\*Bakerů\*\* přežiješ s co nejmenším \*\*psychickým poškozením\*\* 🧠. Vítej v rodině... zase. 🏚️ | Ať pobyt u Bakerových přežiješ v jednom kuse. U nich se na rodinné návštěvy nezapomíná. 🏚️ |
| 634 | Resident Evil 8 · čistý | Ať tě \*\*paní Dimitrescu\*\* nechá na pokoji 😩 a vesnice vydá svá tajemství. 🏰 | Ať ti lady Dimitrescu nekazí plány a dostaneš se z vesnice v jednom kuse. 🏰 |
| 652 | KLETKA · čistý | Ať ti \*\*benzín nikdy nedojde\*\* ⛽. V téhle díře bys zůstat nechtěl, věř mi. | Ať ti nikdy nedojde benzín. V téhle díře nechceš zůstat ani o patro déle. ⛽ |
| 663 | КЛЕТЬ Демо · čistý | Ať tě \*\*soused\*\* radši ignoruje. Přejeme ti co nejdelší život. 🤞 | Ať si tě soused vůbec nevšímá. Hodně štěstí, budeš ho potřebovat. 🤞 |
| 679 | Roblox · čistý | Ať tě napadají jen ty \*\*dobrý nápady\*\* ✨ a radost ze hry ti vydrží dlouho. \*\*Tvoř!\*\* | Ať máš spoustu dobrých nápadů a hraní tě nepřestane bavit. ✨ |
| 689 | Dota 2 · čistý | Ať tvůj \*\*draft\*\* drží pohromadě 🛡️ a \*\*chat\*\* zůstane tišší než obvykle. \*\*GG WP.\*\* | Ať ti vyjde draft a v chatu se dnes řeší hlavně hra. 🛡️ |
| 697 | Cyberpunk 2077 · čistý | Ať je Night City k tobě laskavé a chrom vždycky stačí, V. 🌃 | V, ať ti Night City přeje a chrom tě podrží, až půjde do tuhého. 🌃 |
| 700 | Cyberpunk 2077 · drsný | Pamatuj, \*\*Johnny není vždycky zmrd\*\* 🤘. Užij si Night City, V. | I Johnny má občas pravdu. Jen mu to radši neříkej, V. 🤘 |
| 714 | Elden Ring · drsný | Ať \*\*boss\*\* padne dřív, než ti stihne zlomit vůli 💔. \*\*YOU DIED.\*\* | Zázraky občas dělám. Ale jestli zase nezmáčkneš úskok, pomůže ti leda respawn. 💀 |
| 724 | Team Fortress 2 · čistý | Ať ti \*\*nostalgie\*\* zabíjí míň než nepřátelská \*\*Pyro\*\* 🔥. \*Mmmph Mmmph!\* | Ať tě při vzpomínání na staré časy nespálí nepřátelský Pyro. 🔥 |
| 747 | ARK: Survival Evolved · čistý | Ať tě \*\*dinosauři\*\* spíš respektují než konzumují. \*\*Tame all the things!\*\* 🦖 | Ať se ti podaří ochočit dinosaury dřív, než si tě dají k večeři. 🦖 |
| 799 | Phasmophobia · čistý | Ať \*\*duchové\*\* jen šeptají do mikrofonu 🎤 a ne do duše. \*\*Evidence!\*\* | Ať dnes najdeš dost důkazů a poslední slova neříkáš do spirit boxu. 👻 |
| 815 | Among Us · čistý | Ať tě \*\*impostor\*\* neodpráskne hned po startu 🔪 a posádka používá \*\*mozek\*\*! 🧠 | Ať tě impostor nezabije hned na začátku a posádka konečně hlasuje s rozmyslem. 🧠 |
| 823 | Rocket League · čistý | Ať ti to lítá do \*\*brány\*\* 🥅 a ne naprosto mimo stadion. \*\*Calculated!\*\* | Ať dnes trefuješ bránu častěji než vlastní spoluhráče. 🥅 |
| 835 | The Witcher 3 · čistý | Ať je cesta za \*\*Ciri\*\* klidná, \*\*rozhodnutí rozumná\*\* 🧐 a Gwent ti jde líp než všem hospodským dohromady. 🃏 | Ať je cesta za \*\*Ciri\*\* klidná, \*\*rozhodnutí rozumná\*\* 🧐 a v Gwintu porazíš i toho nejotravnějšího hospodského. 🃏 |
| 867 | Hades · čistý | Ať se \*\*Zagreus\*\* konečně dostane \*\*nahoru\*\* ⬆️ bez dalších pater agrese. \*\*Chthonic!\*\* | Ať se Zagreus tentokrát dostane z podsvětí. Stačí o jeden pokus méně. ⬆️ |
| 877 | Hades II · čistý | Ať Melinoë porazí Čas a bohové jsou ti nakloněni. 🌙 | Ať Melinoë porazí Čas a bohové ti přejí. 🌙 |
| 890 | Tom Clancy's Rainbow Six Siege X · čistý | Ať ti \*\*taktika\*\* sedne 🛡️ a \*\*drony\*\* ukážou všechno, co mají. \*\*Pew pew!\*\* | Ať se domluvíte na taktice dřív, než vám někdo zničí všechny drony. 🛡️ |
| 902 | Skyrim · čistý | Ať tě \*\*draci\*\* nechají v klidu 🐉 a \*\*Fus Ro Dah\*\* používáš jen, když opravdu \*\*chceš\*\* 📢. | Ať tě \*\*draci\*\* nechají v klidu 🐉 a si necháš Fus Ro Dah na chvíli, kdy ho opravdu potřebuješ. 📢 |
| 923 | The Binding of Isaac: Rebirth · čistý | Ať \*\*RNG\*\* konečně jednou stojí na tvojí straně. \*\*Bůh ti žehnej!\*\* 🙏 | Ať ti dnes RNG přeje. Bůh ti žehnej, Isaacu. 🙏 |
| 933 | Dead by Daylight · čistý | Ať tě \*\*Killer\*\* míjí 🔪 a tvoje \*\*loopování\*\* má styl. \*\*Run!\*\* 🏃 | Ať ti vycházejí loopy a killer si po chvíli najde jinou oběť. 🏃 |
| 941 | Project Zomboid · čistý | Ať přežiješ další den 🗓️ a \*\*nemrtví\*\* ti nerozbijou barák na cihly. 🧟 | Ať přežiješ další den 🗓️ a nemrtví ti nezboří dům, který tak pracně stavíš. 🧟 |
| 957 | Half-Life 2 · čistý | Ať jdeš dopředu stejně tiše a \*\*efektivně\*\* jako \*\*Gordon\*\* 💥. | Ať toho zvládneš stejně jako Gordon Freeman. Ideálně beze slova. 💥 |
| 975 | VALORANT · čistý | Ať ti \*\*AIM drží\*\* 🎯 a \*\*ekonomika\*\* se nezhroutí během dvou kol. \*\*Jistota!\*\* | Ať ti sedí aim a nemusíš po dvou kolech hrát jen s pistolí. 🎯 |
| 985 | Arena Breakout: Infinite · čistý | Ať \*\*extrahuješ s lootem\*\* 💰 a vrátíš se bez jediného škrábance. \*\*PMC master!\*\* | Ať se z raidu vrátíš s plným batohem a bez zbytečných ztrát. 💰 |
| 1003 | Fallout 2 · čistý | Ať tvoje cesta končí spíš \*\*úsměvem\*\* 😊 než velkým \*\*bum\*\*! 💣 | Ať tě pustina překvapí něčím lepším než dalším výbuchem. 💣 |
| 1011 | Fallout 3 · čistý | Ať \*\*Project Purity\*\* konečně udělá svět \*\*lepším místem\*\* 💧. | Ať Project Purity konečně přinese do pustiny čistou vodu. 💧 |
| 1021 | Fallout: New Vegas · čistý | Ať ti \*\*plán vyjde\*\* 🤞 a \*\*Vegas\*\* je opravdu tvoje. \*\*The Strip!\*\* 🎰 | Ať ti plány vyjdou a v New Vegas tě nikdo nepřechytračí. 🎰 |
| 1029 | Fallout 4 · čistý | Ať najdeš, co hledáš 👀, a \*\*Commonwealth\*\* dáš do kupy. 🛠️ | Ať najdeš, co hledáš, a Commonwealth dáš dohromady. 🛠️ |
| 1051 | Kingdom Come: Deliverance · čistý | Ať tvoje jízdy na \*\*Šedivce\*\* 🐴 neskončí v blátě. \*\*Jindřich!\*\* 🛡️ | Buď pochválen Ježíš Kristus, Jindřichu. A nezapomeň si před bojem uložit hru. 🍶 |
| 1054 | Kingdom Come: Deliverance · drsný | Ať tvoje jízdy na \*\*Šedivce\*\* 🐴 neskončí držkou v blátě. \*\*Jindřich!\*\* 🛡️ | Jindřichu, drž se v sedle. Tvoje držka už viděla bláta dost. 🐴 |
| 1066 | Kingdom Come: Deliverance II · čistý | Ať se \*\*Jindra\*\* dočká \*\*klidu\*\* a ty nepadáš v každém souboji. \*\*Bojuj!\*\* ⚔️ | Jindřichu, zkus vyhrát aspoň jeden souboj, aniž bych tě musel brát k sobě. ⚔️ |
| 1067 | Kingdom Come: Deliverance II · čistý | Ať máš vždycky dost Spasitelské pálenky na uložení hry. 🍶 | Spasitelská pálenka před bojem. Pak už tě možná nezachráním ani já. 🍶 |
| 1086 | Outlast 2 · čistý | Ať přežiješ tuhle \*\*šílenou jízdu\*\* a víra ti zůstane neporušená. 🙏 | Ať se ti podaří najít cestu z téhle vesnice. Na víru bych tam moc nespoléhal. 🙏 |
| 1097 | The Outlast Trials · čistý | Ať \*\*přežiješ testy\*\* 🧪 se všemi \*\*končetinami\*\* na místě. \*\*Reagent!\*\* | Ať přežiješ všechny testy a zůstaneš v jednom kuse. 🧪 |
| 1108 | Escape from Tarkov · čistý | Ať extrahuješ dřív, než ti dojde \*\*krev\*\* 🩸, a batoh je plný. 🎒 | Ať stihneš extrakci s plným batohem dřív, než vykrvácíš. 🎒 |
| 1133 | Dark Souls III · čistý | Ať \*\*boss padne\*\* dřív, než ty padneš \*\*psychicky\*\* 😵. \*\*Praise the Sun!\*\* 🌞 | Ať boss padne dřív, než ztratíš nervy. Praise the Sun! 🌞 |
| 1141 | Starfield · čistý | Ať je tvůj \*\*vesmír\*\* 🌌 plný objevů a ne prázdných planet. \*\*Discovery!\*\* | Ať na cestách vesmírem objevíš i něco jiného než prázdné planety. 🌌 |
| 1152 | Forza Horizon 5 · čistý | Ať ti to \*\*klouže\*\* jen když chceš 🏎️, ne když to nejmíň potřebuješ. \*\*Drift master!\*\* | Ať jdeš do smyku, jen když chceš. Ne metr před cílem. 🏎️ |
| 1162 | Genshin Impact · čistý | Ať jsou tvé \*\*denní úkoly\*\* 🔮 vždy splněné a ať ti Pán zabrání farmit \*\*artefakty\*\* s těmi nejhoršími staty. 😇 | Ať máš denní úkoly rychle hotové a konečně ti padne použitelný artefakt. 🔮 |
| 1183 | Geometry Dash · čistý | Ať tvůj \*\*click\*\* sedne na milisekundu přesně 🔊 a ten poslední \*\*triple spike\*\* nezlomí nervy. 🔺 | Ať ti každý klik vyjde přesně a poslední triple spike tě zase nepošle na začátek. 🔺 |
| 1191 | ARC Raiders · čistý | Ať se ti \*\*roboti\*\* vyhýbají 🤖 a tvůj \*\*loot\*\* stojí za ten risk. \*\*Scavenge or die!\*\* 🛠️ | Ať tě ARC nechají na pokoji a domů se vrátíš s lootem, který za to riziko stojí. 🛠️ |
| 1215 | Fortnite · čistý | Přeji ti nejvíce \*\*Victory Royale!\*\* 👑 A ať stavíš rychleji než ostatní. 🏗️ | Ať dnes vyhraješ pár zápasů a stavíš rychleji než soupeři. 👑 |
| 1229 | Apex Legends · drsný | Ať tvůj Wraith nepadne na první dropu a neodpojí se. 🫠 | Ať tvůj Wraith nepadne hned po dopadu a pak se neodpojí. 🫠 |
| 1259 | Call of Duty · čistý | Ať máš UAV vždycky nahoře a killstreak plný. 🚁 | Ať máš UAV ve vzduchu a vychází ti killstreaky. 🚁 |
| 1290 | Overwatch 2 · čistý | Ať máš healery, co healujou, a tanka, co drží. 🛡️ | Ať máš healery, kteří léčí, a tanka, který drží tým pohromadě. 🛡️ |
| 1309 | Destiny 2 · čistý | Ať je tvůj loot exotický a raid bez wipe, Strážce. 🌌 | Ať ti padne exotický loot a raid zvládnete bez wipeu, Strážce. 🌌 |
| 1341 | Lethal Company · čistý | Ať splníš kvótu a vrátíš se na loď celý. 📦 | Ať splníš kvótu a vrátíš se na loď v jednom kuse. 📦 |
| 1414 | Path of Exile 2 · čistý | Ať tvůj build drží a passive tree se ti nezamotá. 🌳 | Ať ti funguje build a neztratíš se ve stromu pasivních dovedností. 🌳 |
| 1426 | World of Warcraft · čistý | Ať tvoje guilda drží pospolu a loot rolluje v tvůj prospěch. 🛡️ For the Alliance/Horde! | Ať guilda drží pohromadě a při rozdělování lootu máš štěstí. 🛡️ |
| 1452 | Old School RuneScape · drsný | Ať tě na wildy nesejme PKer zrovna s plným inventářem. ☠️ | Ať tě ve Wilderness nesejme PKer zrovna ve chvíli, kdy máš plný inventář. ☠️ |
| 1478 | Guild Wars 2 · čistý | Ať tě Tyria přijme a dynamické eventy přejí. 🐉 | Ať se ti v Tyrii daří a na eventy máš vždycky dobrou partu. 🐉 |
| 1507 | Black Myth: Wukong · čistý | Ať tvoje hůl nikdy nezlomí a bossové padají jeden za druhým. 🐒 | Ať se ti hůl nikdy nezlomí a bossové padají jeden za druhým. 🐒 |
| 1518 | Sekiro: Shadows Die Twice · čistý | Ať ti vychází každý parry a vzkříšení nikdy nedojde. ⚔️ | Ať ti vyjde každé parry a poslední vzkříšení si necháš na nejhorší chvíli. ⚔️ |
| 1557 | Hogwarts Legacy · čistý | Na jednu konkrétní kletbu ses naučil nějak rychle. | Jednu konkrétní kletbu ses naučil nějak rychle. |
| 1558 | Hogwarts Legacy · čistý | Ať ti kouzla vycházejí a koleje se o tebe perou. 🪄 | Ať se ti kouzla daří a ve zkouškách obstojíš i bez zakázaných kleteb. 🪄 |
| 1612 | Watch Dogs: Legion · čistý | Ať je každý hack čistý a firewall měkký. 💻 | Ať se každý hack povede a firewall tě nezastaví. 💻 |
| 1644 | Marvel's Spider-Man 2 · čistý | Ať ti síť nikdy nedojde a New York je v bezpečí. 🕷️ | Ať ti nikdy nedojdou pavučiny a New York je v bezpečí. 🕷️ |
| 1655 | Death Stranding 2 · čistý | Ať tvůj náklad dojde v pořádku a cesty se spojují. 📦 | Ať doručíš náklad v pořádku a propojíš další kousek světa. 📦 |
| 1663 | Days Gone · čistý | Ať ti motorka nikdy nedojde benzín a horda tě mine. 🏍️ | Ať ti v motorce nikdy nedojde benzín a horda tě mine. 🏍️ |
| 1692 | DayZ · čistý | Ať najdeš jídlo, vodu a přátelského survivora. 🥫 | Ať najdeš jídlo, vodu a někoho, kdo tě nezastřelí hned při pozdravu. 🥫 |
| 1715 | Subnautica · čistý | Ať ti nikdy nedojde kyslík a Leviathan plave jinudy. 🐋 | Ať ti nikdy nedojde kyslík a leviatan plave jinudy. 🐋 |
| 1761 | Enshrouded · čistý | Ať najdeš cestu mlhou a tvoje základna roste. 🏰 | Ať najdeš cestu mlhou a bezpečně se vrátíš na základnu. 🏰 |
| 1777 | Conan Exiles · čistý | Ať tě poušť nezlomí a sloupy tvého hradu stojí. 🏜️ | Ať přežiješ v poušti a nepřijdeš při prvním nájezdu o svůj hrad. 🏜️ |
| 1805 | Stardew Valley · čistý | Tak ať ti ten útěk od pracovního stresu na farmě moc práce nepřidělá. | Po práci na farmu. Odpočívat se dá přece i při zalévání dvou set pastináků. |
| 1806 | Stardew Valley · čistý | Ať je úroda bohatá a Pierre tě nepřeplácí. 🌾 | Ať se ti urodí a Pierre ti za úrodu zaplatí pořádnou cenu. 🌾 |
| 1821 | The Sims 4 · drsný | Ať se ti v kuchyni nic nevzní. Zase. 🔥 | Ať ti v kuchyni zase nic nezačne hořet. 🔥 |
| 1879 | PowerWash Simulator · čistý | Ať všechno svítí čistotou. Jako duše po zpovědi. 🫧 | Ať je všechno čisté jako duše po zpovědi. 🫧 |
| 1944 | Teardown · čistý | Ať je destrukce epická a plán vyjde. 💥 | Ať všechno zbouráš podle plánu a stihneš včas utéct. 💥 |
| 1977 | Assetto Corsa Competizione · čistý | Ať je tvoje brzdění pozdní a přesné. 🏁 | Ať brzdíš co nejpozději, ale pořád včas. 🏁 |
| 1988 | Need for Speed Unbound · čistý | Ať ujedeš policii a nitro nikdy nedojde. 🚓 | Ať ve hře ujedeš policii a nikdy ti nedojde nitro. 🚓 |
| 1997 | Trackmania · čistý | Ať tvůj run je bez chyby a medaile autorská. 🏆 | Ať je tvůj run bez chyby a konečně získáš autorskou medaili. 🏆 |
| 2039 | EA SPORTS FC 26 · drsný | Ať ti nepadne gól z rohu v 93. minutě. Zase. 🤬 | Ať zase nedostaneš gól z rohu v 93. minutě. 🤬 |
| 2061 | NHL 26 · čistý | Ať je puk tvůj a brankář soupeře ospalý. 🏒 | Ať máš puk na hokejce a soupeřův brankář nemá svůj den. 🏒 |
| 2084 | Civilization VII · čistý | Ještě jedno kolo… a ať je tvoje civilizace věčná. 🏛️ | Ještě jeden tah… ať tvoje civilizace vydrží další tisíciletí. 🏛️ |
| 2127 | Crusader Kings III · drsný | Ať ti nezabije dědice vlastní strejda. 🗡️ | Ať ti vlastního dědice zase neodstraní někdo z rodiny. 🗡️ |
| 2150 | Hearts of Iron IV · čistý | Ať tvoje fronta drží a zásobování teče. 🪖 | Ať tvoje fronta drží a zásobování se nezadrhne. 🪖 |
| 2179 | XCOM 2 · čistý | Ať ti nikdy neujde 95% střela. 🎯 | Ať ti vyjde každá střela s 95% šancí na zásah. 🎯 |
| 2182 | XCOM 2 · drsný | „That's XCOM, baby.“ Ať tě to netrefí moc často. 😩 | Devadesát pět procent? Tak se ještě radši pomodli. 😩 |
| 2249 | Super Mario Bros. Wonder · čistý | It's-a me, požehnání! 🍄 Ať najdeš všechny hvězdy. | Ať najdeš všechny zázračné květiny a žádná zelená trubka tě nepřekvapí. 🍄 |
| 2277 | Portal 2 · čistý | Ať je dort pravda. 🎂 A každý portál vede, kam má. | Ať ten dort tentokrát existuje a každý portál vede, kam má. 🎂 |
| 2296 | Tetris Effect · čistý | Ať ti padá rovná čtyřka pokaždé, když ji potřebuješ. 🟦 | Ať ti dlouhý dílek padne pokaždé, když ho potřebuješ. 🟦 |
| 2306 | Slay the Spire · čistý | Ať tvůj balíček drží a srdce Věže padne. 🗼 | Ať ti vyjde balíček a porazíš Srdce věže. 🗼 |
| 2322 | Vampire Survivors · čistý | Ať přežiješ celých 30 minut a obrazovka se třpytí. ✨ | Ať přežiješ celých 30 minut, i když přes všechny efekty už nic neuvidíš. ✨ |
| 2331 | Balatro · čistý | Ať ti padne ten správný joker a skóre exploduje. 🃏 | Ať najdeš toho správného žolíka a překonáš vlastní rekord. 🃏 |
| 2341 | Risk of Rain 2 · čistý | Ať se itemy stackují a teleportér nabije. ☔ | Ať ti předměty dobře fungují dohromady a přežiješ nabíjení teleportéru. ☔ |
| 2505 | Human: Fall Flat · čistý | Ať se tvůj panáček drží všeho, čeho má. 🤲 | Ať se tvůj panáček chytí všeho, čeho se má, a nespadne. 🤲 |
| 2572 | Hunt: Showdown 1896 · čistý | Ať vyhraješ bounty a vrátíš se z bažin živý. 🐊 | Ať získáš odměnu a vrátíš se z bažin živý. 🐊 |
| 2656 | Poppy Playtime · čistý | Ať tě Huggy Wuggy obejme jen ve snu. Hodně daleko. 🧸 | Ať se k tobě Huggy Wuggy dnes ani nepřiblíží. 🧸 |
| 2682 | Osu! · čistý | Ať máš FC a 100% accuracy. Click the circles! 🎯 | Ať dáš full combo se 100% přesností. 🎯 |
| 2712 | Visual Studio Code · drsný | Ať ti to funguje i na produkci, ne jen „u mě“. 🙏 | Ať ti to funguje i v produkci, ne jen na vlastním počítači. 🙏 |
| 2720 | Wuthering Waves · čistý | Ať ti padne 50/50 a echo je dokonalé. 🌊 | Ať vyhraješ 50/50 a konečně ti padne echo s dobrými staty. 🌊 |
| 2749 | Pokémon Legends: Z-A · čistý | Ať chytíš je všechny – a shiny jako bonus. ✨ | Pochytej je všechny. A když padne i nějaký shiny, tím líp. ✨ |
| 2831 | Heroes of the Storm · čistý | Ať tvůj tým drží objektivy. 🌪️ | Ať tým spolupracuje a plní cíle na mapě. 🌪️ |
| 2839 | Brawl Stars · čistý | Ať máš star playera v každém zápase. ⭐ | Ať jsi hvězdným hráčem v každém zápase. ⭐ |


### jesusbot/content/quiz.json

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/content/quiz.json) · 26 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 3 | 🟢 Lehká | 🟢 Snadná |
| 29 | Ježíš ustanovil Dvanáct, aby byli s ním a aby je posílal kázat. | Ježíš si vybral dvanáct apoštolů, aby ho doprovázeli a hlásali jeho učení. |
| 177 | Kterého dne Bůh odpočinul od stvoření? | Kterého dne Bůh odpočíval po stvoření světa? |
| 185 | Sedmého dne Bůh dokončil své dílo a odpočinul. | Sedmého dne Bůh dokončil své dílo a odpočinul si. |
| 269 | Deset ran končí smrtí prvorozených a Hodem beránka. | Poslední z deseti ran byla smrt prvorozených. S touto událostí je spojen hod beránka. |
| 273 | Ze kterého stromu nesměli Adam a Eva jíst? | Ze kterého stromu nesměli Adam a Eva jíst plody? |
| 309 | Kdo měl obrovskou sílu ve vlasech? | Která biblická postava přišla o svou sílu po ostříhání vlasů? |
| 329 | Delila ho uspala na svých kolenou a zavolala muže, aby mu oholil vlasy. | Delila ho uspala na klíně a zavolala muže, aby mu ostříhal vlasy. |
| 405 | Které je podle Ježíše největší přikázání? | Které přikázání je podle Ježíše největší? |
| 413 | Druhé je mu podobné: milovat bližního jako sebe. | Druhé přikázání je podobné: milovat svého bližního jako sebe sama. |
| 429 | Kterého ptáka vyslal Noe, že se vrátil s olivovou ratolestí? | Který pták se po vypuštění z Noemovy archy vrátil s olivovou ratolestí? |
| 441 | Co zaslíbil Bůh znamením duhy? | Co Bůh slíbil a stvrdil znamením duhy? |
| 501 | Kdo pomohl zbitému muži v Ježíšově podobenství? | Kdo pomohl zraněnému muži v Ježíšově podobenství? |
| 861 | Kdo udělal zlaté tele? | Kdo zhotovil zlaté tele? |
| 905 | Za trest za nedůvěru po návratu zvědů. | Byl to trest za nedůvěru Izraelitů po návratu zvědů. |
| 1053 | Kdo navštívil Šalomouna, aby vyzkoušela jeho moudrost? | Která královna navštívila Šalomouna, aby vyzkoušela jeho moudrost? |
| 1209 | Na jaký svátek byl při odchodu z Egypta obětován beránek? | Při kterém svátku byl podle Bible při odchodu z Egypta obětován beránek? |
| 1293 | Kdo se zjevil s Ježíšem na hoře proměnění? | Kdo se zjevil po Ježíšově boku na hoře proměnění? |
| 1389 | Kolik dní po vzkříšení Ježíš vystoupil na nebe? | Kolik dní po vzkříšení Ježíš vystoupil do nebe? |
| 1605 | Kterou knihu napsal Lukáš kromě evangelia? | Kterou další biblickou knihu napsal Lukáš? |
| 1617 | Jakým povoláním byl evangelista Lukáš? | Jaké povolání měl evangelista Lukáš? |
| 1713 | Kdo byl soudkyní a prorokyní v Izraeli? | Která žena byla soudkyní a prorokyní v Izraeli? |
| 1725 | Jaké jméno dostal Petr od Ježíše, které znamená „skála“? | Jaké jméno ve významu „skála“ dal Ježíš Petrovi? |
| 1917 | Který prorok viděl vidění údolí suchých kostí? | Který prorok měl vidění údolí plného suchých kostí? |
| 1977 | Kdo byla obchodnice s purpurem, kterou Pavel pokřtil ve Filipech? | Jak se jmenovala obchodnice s purpurem, kterou Pavel pokřtil ve Filipech? |
| 2013 | Kterému římskému setníkovi kázal Petr a pokřtil jeho dům? | Kterému římskému setníkovi Petr kázal a pokřtil členy jeho domácnosti? |


### jesusbot/content/words.json

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/content/words.json) · 9 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 10 | Otec víry, odešel z Ur | Otec víry, který odešel z města Ur |
| 16 | Přežil jámu lvovou | Přežil pobyt v jámě se lvy |
| 29 | Vůdce po Mojžíšovi | Nástupce Mojžíše |
| 45 | Kde Ježíš vyrůstal | Město, kde Ježíš vyrůstal |
| 47 | Hradby padly | Město, jehož hradby padly |
| 56 | Cesta Pavlova obrácení | Město, u něhož se Pavel obrátil |
| 59 | Tady poprvé zaznělo „křesťané“ | Město, kde byli učedníci poprvé nazváni křesťany |
| 74 | Boží, snímá hřích světa | … Boží, který snímá hřích světa |
| 79 | Mluví Boží slovo | Předává Boží poselství |


## 4. Návody a další veřejné dokumenty

### docs/FREE_GAMES.md

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/docs/FREE_GAMES.md) · 8 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 3–4 | Bot hlídá hry, které jsou na chvíli zdarma, a každý den ve \*\*20:10\*\* pošle do kanálu jen ty \*\*nové\*\*. Stejná hra se na server nepošle dvakrát (pamatuje si to 120 dní). | Bot sleduje časově omezené nabídky her zdarma, a každý den ve \*\*20:10\*\* pošle do kanálu jen ty \*\*nové\*\*. Bot stejnou nabídku na serveru neopakuje po dobu 120 dní. |
| 16–17 | Všechno se stahuje asynchronně (bot přitom nezamrzne) s 30minutovou mezipamětí. Když jeden zdroj nejde, ostatní fungují dál. Když nejdou všechny, bot to zkusí znovu ve 20:40 a 21:30. | Všechno se stahuje asynchronně (bot přitom nezamrzne) s 30minutovou mezipamětí. Pokud jeden zdroj selže, ostatní mohou fungovat dál. Pokud nelze načíst žádný zdroj, bot to zkusí znovu ve 20:40 a 21:30. |
| 23 | - \*\*Obchody\*\*: ze kterých obchodů posílat. Platí i pro \`/freegames\` na tom serveru. Výchozí jsou všechny. | - \*\*Obchody\*\*: výběr obchodů, ze kterých chceš dostávat nabídky. Platí i pro \`/freegames\` na daném serveru. Ve výchozím nastavení jsou vybrané všechny obchody. |
| 25 | neoznačí. Roli nikomu nedává, lidi si ji berou sami. Aby šla označit, musí mít zapnuté | neoznačí. Bot tuto roli nepřiděluje. Členové si ji volí sami. Aby šla označit, musí mít zapnuté |
| 32 | které budou zdarma až brzy, samostatně nechodí. | které budou zdarma později, se nezobrazují v samostatných zprávách. |
| 33 | - Pak jedna karta za hru: obrázek, do kdy je zdarma, běžná cena a odkaz do obchodu. Při 1–3 hrách | - Každá aktuální nabídka má vlastní kartu: obrázek, do kdy je zdarma, běžná cena a odkaz do obchodu. U jedné až tří her |
| 34 | velký obrázek, při více malý. Nejvýš 9 her na zprávu. | je obrázek velký, u více her se zobrazuje náhled. Jedna zpráva obsahuje nejvýše 9 her. |
| 45 | &#124; \`/freegames\` je prázdné &#124; opravdu nic zdarma není, nebo zdroje zrovna nejdou – zkus později &#124; | &#124; \`/freegames\` je prázdné &#124; buď nejsou žádné nabídky, nebo došlo k výpadku zdrojů. Zkus to později. &#124; |


### docs/INSTALL.md

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/docs/INSTALL.md) · 16 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 3 | Ježíš Bot běží 24/7 na \*\*Raspberry Pi\*\* jako systemd služba. Na počítači se jen vyvíjí a pouštějí | Ježíš Bot běží 24/7 na \*\*Raspberry Pi\*\* jako služba systemd. Na počítači probíhá vývoj a spouštějí se |
| 21 | &#124; Raspberry Pi OS &#124; \*\*Bookworm\*\* (12) &#124; 32bit (armhf) i 64bit. Pi 2/3/4/5, Pi Zero/1 jen s neoficiálním Node &#124; | &#124; Raspberry Pi OS &#124; \*\*Bookworm\*\* (12) &#124; 32bitová (armhf) i 64bitová verze. Pi 2/3/4/5, Pi Zero/1 jen s neoficiálním Node &#124; |
| 23 | &#124; FFmpeg, \`libopus0\` &#124; z apt &#124; přehrávání do voice &#124; | &#124; FFmpeg, \`libopus0\` &#124; z apt &#124; přehrávání v hlasových kanálech &#124; |
| 41 | Vygenerovanou URL otevři a pozvi bota na server. | Otevři vygenerovaný odkaz a přidej bota na svůj server. |
| 63 | 2. naklonuje bota do \`/opt/discordbot\` (jde změnit: \`BOTDIR=/srv/bot bash scripts/install.sh\`); | 2. naklonuje repozitář do \`/opt/discordbot\` (jde změnit: \`BOTDIR=/srv/bot bash scripts/install.sh\`); |
| 65 | 4. vytvoří venv \`.venv\` a nainstaluje \`config/requirements.txt\`; | 4. vytvoří virtuální prostředí \`.venv\` a nainstaluje \`config/requirements.txt\`; |
| 67 | 6. založí službu \`discordbot\` (autostart, restart po pádu, \`RestartPreventExitStatus=2 3 4\`) a spustí ji. | 6. vytvoří službu \`discordbot\` (autostart, restart po pádu, \`RestartPreventExitStatus=2 3 4\`) a spustí ji. |
| 134 | &#124; \`OWNER_IDS\` &#124; vlastník aplikace &#124; Discord ID správců bota (čárkou). Dostávají hlášení do DM (když není log kanál) a tlačítko \*Aktualizovat yt-dlp\* v \`/diag\` &#124; | &#124; \`OWNER_IDS\` &#124; vlastník aplikace &#124; Discord ID správců bota (oddělená čárkou). Pokud není nastaven kanál pro provozní hlášení, dostávají je soukromou zprávou a tlačítko \*Aktualizovat yt-dlp\* v \`/diag\` &#124; |
| 141 | &#124; \`YTDLP_PLAYER_CLIENTS\` &#124; prázdné &#124; nouzové vynucení klientů yt-dlp, normálně nech prázdné &#124; | &#124; \`YTDLP_PLAYER_CLIENTS\` &#124; prázdné &#124; nouzové vynucení klientů yt-dlp, běžně nech prázdné &#124; |
| 153 | Kód se na Pi posílá \*\*z počítače přes \`git push\`\*\*. Bot si ho sám nestahuje a commit sám nic | Kód se na Raspberry Pi nasazuje \*\*z počítače přes \`git push\`\*\*. Bot si změny sám nestahuje a samotný commit nic |
| 162 | Pak po každém commitu, který chceš pustit do provozu: | Poté spusť následující příkaz pro každý commit, který chceš nasadit: |
| 171 | závislosti a restartuje bota. Necommitnuté změny na Pi nedojdou. | závislosti a restartuje bota. Změny, které nejsou součástí commitu, se na Raspberry Pi nenasadí. |
| 173 | Po startu nové verze bot pošle do log kanálu (nebo vlastníkovi do DM) \*\*„✅ Nasazena verze X“\*\* | Po startu nové verze bot pošle do kanálu pro provozní hlášení (nebo vlastníkovi soukromou zprávou) \*\*„✅ Nasazena verze X“\*\* |
| 182 | - Kanály z v2 (\`požehnání🙏\`, \`hry_zdarma💵\`) bot najde podle jména. V \`/nastaveni\` je vyber | - Kanály z v2 (\`požehnání🙏\`, \`hry_zdarma💵\`) bot najde podle názvu. V \`/nastaveni\` je vyber |
| 183 | natrvalo, ať vydrží i přejmenování. | natrvalo, aby je bot našel i po přejmenování. |
| 184 | - Role, které v2 vytvářela za hraní (Gamer, No Lifer…), na serveru zůstanou. Bot na ně nesahá, | - Role, které v2 vytvářela za hraní (Gamer, No Lifer…), na serveru zůstanou. Bot je nijak neupravuje, |


### docs/TROUBLESHOOTING.md

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/docs/TROUBLESHOOTING.md) · 16 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 3–4 | Nejdřív v Discordu spusť \*\*\`/diag\`\*\* (správci). Ukáže systém, odezvu, YouTube se živým testem, JS runtime, FFmpeg, stav samoopravy yt-dlp, nasazenou verzi, nenačtené moduly a poslední varování. | Pokud jsi správce serveru, začni příkazem \*\*\`/diag\`\*\* na Discordu. Zobrazí údaje o systému, odezvu a výsledek testu YouTube, JS runtime, FFmpeg, stav automatické aktualizace yt-dlp, nasazenou verzi, nenačtené moduly a poslední varování. |
| 6 | Na Pi pak logy: | Na Raspberry Pi si můžeš zobrazit také provozní logy: |
| 16 | ## 🎥 YouTube nehraje | ## 🎥 Přehrávání z YouTube nefunguje |
| 18–19 | Bot to většinou opraví sám. Při chybě typu „YouTube blokuje“ si (nejvýš 1× za 6 h) aktualizuje yt-dlp, zkusí i nightly a restartuje se, až nikdo neposlouchá. Výsledek pošle do log kanálu | Bot se nejprve pokusí problém vyřešit automaticky. Při chybě typu „YouTube blokuje“ si (nejvýš 1× za 6 h) aktualizuje yt-dlp, zkusí i nightly a restartuje se, až nikdo neposlouchá. Výsledek pošle do kanálu pro provozní hlášení |
| 20 | (nebo vlastníkovi do DM). Ručně: tlačítko \*\*🔧 Aktualizovat yt-dlp\*\* v \`/diag\` (jen vlastník). | (nebo vlastníkovi soukromou zprávou). Ručně: tlačítko \*\*🔧 Aktualizovat yt-dlp\*\* v \`/diag\` (jen vlastník). |
| 27 | 2. \*\*Python.\*\* Nové yt-dlp chce Python 3.11+. Na starším systému (Bullseye) hudba časem přestane | 2. \*\*Python.\*\* Novější verze yt-dlp vyžadují Python 3.11 nebo vyšší. Na starším systému (Bullseye) hudba časem přestane |
| 38 | ## 🎙️ Voice | ## 🎙️ Hlasové kanály |
| 44 | &#124; Hraje se, ale není nic slyšet &#124; \`/voicetest\` (3s tón). Když je ticho, chybí FFmpeg nebo Opus: \`sudo apt install ffmpeg libopus0\` &#124; | &#124; Hraje se, ale není nic slyšet &#124; \`/voicetest\` (třísekundový tón). Když je ticho, chybí FFmpeg nebo Opus: \`sudo apt install ffmpeg libopus0\` &#124; |
| 45 | &#124; Hudbu nejde ovládat &#124; ovládat smí jen ten, kdo je s botem ve stejném voice kanálu (správci vždy) &#124; | &#124; Hudbu nejde ovládat &#124; ovládat smí jen ten, kdo je s botem ve stejném hlasovém kanálu (správci vždy) &#124; |
| 53 | Hlubší diagnostika sítě a voice: \`python tools/rpi_voice_diagnostics.py\` přímo na Pi. | Podrobnější diagnostika sítě a hlasového připojení: \`python tools/rpi_voice_diagnostics.py\` přímo na Pi. |
| 65 | &#124; \*\*3\*\* \`Chyby v obsahu bota\` &#124; rozbitý JSON v \`jesusbot/content/\` – v logu je soubor a položka &#124; | &#124; \*\*3\*\* \`Chyby v obsahu bota\` &#124; neplatný JSON v \`jesusbot/content/\` – v logu je soubor a položka &#124; |
| 68 | &#124; \`Databáze má schéma vN, ale tahle verze zná jen…\` &#124; běží starší kód nad novějšími daty – nasaď novější verzi, nebo obnov zálohu &#124; | &#124; \`Databáze má schéma vN, ale tahle verze zná jen…\` &#124; starší verze bota pracuje s databází novější verze – nasaď novější verzi, nebo obnov zálohu &#124; |
| 70 | Když bot spadne nečekaně, po dalším naběhnutí pošle do log kanálu \*\*„⚠️ Bot minule spadl“\*\* | Když bot spadne nečekaně, po dalším naběhnutí pošle do kanálu pro provozní hlášení \*\*„⚠️ Bot nebyl naposledy řádně ukončen“\*\* |
| 73 | Nasazení přes \`scripts/deploy.sh\` odmítnuté? Výpis z Pi ukáže, která kontrola neprošla | Odmítlo se nasazení přes \`scripts/deploy.sh\`? Výpis z Pi ukáže, která kontrola neprošla |
| 84 | &#124; Role u her zdarma neoznačí nikoho &#124; role musí mít „Povolit všem @zmínit tuto roli“, nebo bot oprávnění Zmínit @everyone (Kontrola na to upozorní) &#124; | &#124; Bot neoznačuje roli u her zdarma &#124; role musí mít „Povolit všem @zmínit tuto roli“, nebo bot oprávnění Zmínit @everyone (Kontrola na to upozorní) &#124; |
| 118 | &#124; \`Slash příkazy beze změny – sync přeskočen\` &#124; příkazy se neměnily, Discord se neotravuje &#124; | &#124; \`Slash příkazy beze změny – sync přeskočen\` &#124; příkazy se nezměnily, synchronizace nebyla potřeba &#124; |


### docs/CHANGELOG.md

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/docs/CHANGELOG.md) · 10 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 3 | Všechny změny v tomto projektu jsou zaznamenány v tomto souboru. | Přehled vydaných verzí a změn v projektu. |
| 9 | - \*\*Medal:\*\* „Left 4 Dead 2 with Medal“ je pro bota pořád Left 4 Dead 2. Žádné druhé požehnání, | - \*\*Medal:\*\* „Left 4 Dead 2 with Medal“ bot správně rozpozná jako Left 4 Dead 2. Požehnání se neposílá podruhé a |
| 12 | - Už zapsané „… with Medal“ se při startu jednou sloučí do správné hry (předtím záloha | - Dříve uložené záznamy „… with Medal“ se při startu jednorázově sloučí s odpovídající hrou (nejdříve se vytvoří záloha |
| 13 | \`jesusbot-…-pre-medal.db\`). Verze schématu databáze se nemění, takže jde vrátit 3.0.1. | \`jesusbot-…-pre-medal.db\`). Verze schématu databáze se nemění, takže se lze vrátit k verzi 3.0.1. |
| 21 | (režim, denní limit, noční klid). Dřív uložená vypnutí se nečtou. | (režim, denní limit, noční klid). Dříve uložené volby vypnutí se už nepoužívají. |
| 22 | - Uvítací karta má pevný krátký text, v \`/nastaveni\` je jen náhled. | - Uvítací karta používá jednotný, krátký text. V \`/nastaveni\` si ji lze prohlédnout v náhledu. |
| 23 | - \`/modlitba\` zrušená (i s modlitbami a XP za ni). | - Příkaz \`/modlitba\` byl odstraněn včetně modliteb a XP za jejich používání. |
| 29 | Celý bot je přepsaný: místo jednoho \`bot.py\` je balíček \`jesusbot/\`, data jsou v SQLite a | Bot byl kompletně přepracován: místo jednoho \`bot.py\` je balíček \`jesusbot/\`, data jsou v SQLite a |
| 41 | - \*\*\`/profile\`\*\* jako karta (avatar, level, progress bar, pořadí, nejhranější hry). | - \*\*\`/profile\`\*\* jako karta (avatar, level, ukazatel postupu, pořadí, nejhranější hry). |
| 70 | - Převod z v2 jednou a s kontrolou, zpět do v2 jde \`tools/export_v2.py\`. | - Jednorázový převod dat z v2 s následnou kontrolou, zpět do v2 jde \`tools/export_v2.py\`. |


### jesusbot/assets/README.md

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/jesusbot/assets/README.md) · 3 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 3–4 | Bot dá obrázek nahoru přes celou šířku uvítací karty (\`/nastaveni\` → 👋 Nováčci). Bez obrázku jde karta taky, jen bez něj. | Obrázek se zobrazí v horní části uvítací karty přes celou její šířku (\`/nastaveni\` → 👋 Nováčci). Pokud obrázek chybí, bot zobrazí uvítací kartu bez něj. |
| 11 | - Jde i \`.png\` nebo \`.webp\` (\`vitej.png\`…). | - Podporované jsou také formáty \`.png\` a \`.webp\` (\`vitej.png\`…). |
| 12 | - Doporučený tvar: na šířku, třeba 1200 × 400 px, do 1 MB (posílá se s každým uvítáním). | - Doporučený formát: na šířku, například 1200 × 400 px, do 1 MB (posílá se s každým uvítáním). |


### privacy-policy.md

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/privacy-policy.md) · 16 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 5–6 | Tady najdeš, jaká data Ježíš Bot zpracovává, proč, jak dlouho je drží a jak se jich zbavíš. Je to hobby projekt jednoho člověka, žádná firma, a data slouží jen k tomu, aby bot fungoval. | Tady zjistíš, jaké údaje Ježíš Bot zpracovává, proč je potřebuje, jak dlouho je uchovává a jak požádat o jejich smazání. Jde o osobní projekt jednotlivce. Údaje slouží výhradně k zajištění funkcí bota. |
| 13 | Ježíše Bota provozuje a správcem dat je \*\*Matěj Horák\*\* ([horakbrand](https://github.com/horakbrand)). | Provozovatelem Ježíš Bota a správcem údajů je \*\*Matěj Horák\*\* ([horakbrand](https://github.com/horakbrand)). |
| 29 | - \*\*Nenahrává hlasové kanály\*\* a z hlasu nic neukládá. Do voice chodí jen přehrávat hudbu. | - \*\*Nenahrává hlasové kanály\*\* a z hlasu nic neukládá. Do hlasových kanálů se připojuje pouze kvůli přehrávání hudby. |
| 38 | Všechno je v jedné databázi (SQLite) na Raspberry Pi. U lidí se ukládá jen \*\*Discord ID\*\* | Všechno je v jedné databázi (SQLite) na Raspberry Pi. Z identifikačních údajů členů se ukládá pouze \*\*Discord ID\*\* |
| 45 | &#124; \*\*XP\*\* a datum, kdy tě bot poprvé viděl &#124; level, \`/profile\`, \`/leaderboard\` &#124; dokud bot běží, nebo dokud nepožádáš o smazání &#124; | &#124; \*\*XP\*\* a datum, kdy tě bot poprvé zaznamenal &#124; level, \`/profile\`, \`/leaderboard\` &#124; dokud bot běží, nebo dokud nepožádáš o smazání &#124; |
| 46 | &#124; \*\*Odehrané hodiny podle her\*\* (název hry, počet hodin, kdy naposled) &#124; \`/profile\`, žebříčky, statistiky serveru &#124; stejně &#124; | &#124; \*\*Odehrané hodiny podle her\*\* (název hry, počet hodin a datum posledního hraní) &#124; \`/profile\`, žebříčky, statistiky serveru &#124; stejně &#124; |
| 51 | &#124; \*\*Parta z \`/squadup\`\*\* (kdo svolal, kdo jde, hra, kdy) &#124; aby fungovala tlačítka Jdu / Nejdu &#124; den po uzavření party &#124; | &#124; \*\*Parta z \`/squadup\`\*\* (kdo svolal, kdo jde, hra, kdy) &#124; aby fungovala tlačítka Jdu / Nejdu &#124; jeden den po uzavření náboru spoluhráčů &#124; |
| 63 | (hry zdarma, novinky), aby se to neopakovalo. | (hry zdarma, novinky), aby bot stejné nabídky a novinky neposílal opakovaně. |
| 67 | - \*\*Seznam členů a jejich stav\*\* (online, co hrají): drží se jen v paměti, kvůli uvítání, | - \*\*Seznam členů a jejich stav\*\* (online, co hrají): drží se jen v paměti, pro účely uvítání, |
| 80 | automaticky nemažou, aby šla data obnovit, kdyby se něco pokazilo. Na požádání z nich tvoje | automaticky nemažou, aby bylo možné obnovit údaje v případě problémů. Na požádání z nich tvoje |
| 85 | ## Proč to smí (právní základ) | ## Právní základ zpracování |
| 89 | Zpracovává se jen to nejnutnější. Odehrané hry se počítají všem členům serverů, kde bot je. | Zpracovává se jen to nejnutnější. Odehrané hry se evidují u členů serverů, kde bot působí a kde je jejich herní aktivita dostupná z Discordu. |
| 96 | - \*\*Zjistit, co o tobě bot má, nebo to smazat:\*\* napiš na \*\*horakmat@email.cz\*\* (nebo přes | - \*\*Získat přehled uložených údajů nebo požádat o jejich smazání:\*\* napiš na \*\*horakmat@email.cz\*\* (nebo přes |
| 100 | - \*\*Opravit nebo omezit zpracování, nebo vznést námitku:\*\* stejně, napiš. | - \*\*Požádat o opravu údajů, omezení zpracování nebo vznést námitku:\*\* kontaktuj mě stejným způsobem. |
| 103 | Když bota vyhodí ze serveru, nastavení toho serveru zůstane uložené, kdyby se vrátil. | Po odebrání bota ze serveru zůstává nastavení serveru uložené pro případ jeho opětovného přidání. |
| 117 | Když se zásady změní, změní se i datum nahoře a změna bude v | Při změně zásad se aktualizuje datum platnosti a změny se zaznamenají v |


### terms-of-service.md

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/terms-of-service.md) · 8 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 6 | Když bota používáš, nebo ho přidáš na svůj server, souhlasíš s těmito podmínkami. | Používáním bota nebo jeho přidáním na svůj server souhlasíš s těmito podmínkami. |
| 12 | - Bota nezneužívej: nespamuj příkazy, neobcházej limity (třeba na XP z kvízů a miniher), | - Bota nezneužívej: nezahlcuj server příkazy, neobcházej limity (třeba na XP z kvízů a miniher), |
| 15 | - Hudbu pouštěj jen takovou, ke které máš právo ji poslouchat. Bot přehrává z YouTube | - Přehrávej pouze hudbu, kterou máš právo poslouchat. Bot přehrává z YouTube |
| 20 | - Bota nastavuješ v \`/nastaveni\`. Bot nikomu nedává role, s jedinou výjimkou: role pro nováčky, | - Bota nastavuješ v \`/nastaveni\`. Bot nepřiděluje žádné role kromě role pro nováčky, |
| 21 | pokud ji vybereš. Roli k označení u her zdarma bot jen označí, nikomu ji nepřidělí. | pokud ji vybereš. Vybranou roli u her zdarma bot pouze označuje, nikomu ji nepřiděluje. |
| 26 | Bot je na hobby Raspberry Pi a \*\*bez záruky\*\*. Může vypadnout, něco nemusí fungovat (hlavně | Bot běží na Raspberry Pi a je poskytován \*\*bez záruky\*\*. Může dojít k výpadkům nebo omezení funkcí (hlavně |
| 36 | Autor může přístup k botovi omezit tomu, kdo tyhle podmínky porušuje. Bota můžeš kdykoli | Autor může omezit přístup k botovi uživatelům, kteří porušují tyto podmínky. Bota můžeš kdykoli |
| 48 | Změny podmínek budou v [CHANGELOGu](docs/CHANGELOG.md) a mění se i datum nahoře. | Změny podmínek budou zaznamenány v [CHANGELOGu](docs/CHANGELOG.md) a zároveň se aktualizuje datum jejich platnosti. |


## 5. Instalační skripty

### scripts/install.sh

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/scripts/install.sh) · 16 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 86 | Zkontroluj systém... | Kontroluji systém… |
| 113 | Toto může trvat 2-5 minut... | Může to trvat 2–5 minut… |
| 168 | Git repo již existuje, update... | Repozitář už existuje, stahuji aktualizace… |
| 169 | Git pull selhalo, pokračuji | Aktualizace repozitáře se nezdařila, pokračuji |
| 171 | Klonuji repo z GitHubu... | Klonuji repozitář z GitHubu… |
| 173 | Repo naklonován | Repozitář byl naklonován |
| 175 | Git clone selhalo (offline?) | Repozitář se nepodařilo naklonovat. Zkontroluj připojení k internetu. |
| 179 | Prosím zkopíruj bot.py a ostatní soubory ručně! | Zkopíruj prosím bot.py a ostatní soubory ručně. |
| 183 | Soubory hotovy | Soubory jsou připravené |
| 205 | venv vytvoření selhalo | Nepodařilo se vytvořit virtuální prostředí |
| 206 | venv vytvořen | Virtuální prostředí bylo vytvořeno |
| 211 | venv aktivován | Virtuální prostředí je aktivní |
| 216 | Toto může trvat 3-10 minut (kompilace na RPi)... | Může to trvat 3–10 minut (kompilace na Raspberry Pi)… |
| 220 | Balíčky nainstalováy | Balíčky byly nainstalovány |
| 269 | Test timeout (je OK, bot se připravuje) | Vypršel čas testu. Bot se možná ještě spouští. |
| 333 | Přáti vítězství! ✝️ | Instalace je hotová. Ať se daří! ✝️ |


### scripts/install-desktop.sh

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/scripts/install-desktop.sh) · 7 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 28 | Zkontroluj Python... | Kontroluji Python… |
| 37 | Zkontroluj FFmpeg... | Kontroluji FFmpeg… |
| 49 | Zkontroluj JS runtime (node/deno) pro yt-dlp... | Kontroluji prostředí Node.js nebo Deno pro yt-dlp… |
| 61 | Vytváření virtuálního prostředí (.venv)... | Vytvářím virtuální prostředí (.venv)… |
| 77 | Instalace Python balíčků... | Instaluji balíčky Pythonu… |
| 82 | Balíčky nainstalováy | Balíčky byly nainstalovány |
| 165 | Přáti vítězství! ✝️ | Instalace je hotová. Ať se daří! ✝️ |


### scripts/install.bat

[Otevřít původní soubor](https://github.com/horakbrand/Chatbot-discord-JESUS/blob/2c5e93a523e0aa3ed107da6f5425b86f560c93f3/scripts/install.bat) · 10 návrhů

| Řádek | Před | Po |
|---:|---|---|
| 22 | Zkontroluj Python... | Kontroluji Python… |
| 40 | Zkontroluj FFmpeg... | Kontroluji FFmpeg… |
| 61 | YouTube extrakce může selhat na | Načítání videí z YouTube může skončit chybou |
| 77 | venv vytvoření selhalo! | Nepodařilo se vytvořit virtuální prostředí! |
| 81 | .venv vytvořen | Virtuální prostředí bylo vytvořeno |
| 90 | venv aktivace selhala! | Nepodařilo se aktivovat virtuální prostředí! |
| 94 | .venv aktivován | Virtuální prostředí je aktivní |
| 110 | Balíčky nainstalováy | Balíčky byly nainstalovány |
| 184 | /modlitba      # Modlitba | /minihra vers  # Biblická minihra |
| 193 | Přáti vítězství! ✝️ | Instalace je hotová. Ať se daří! ✝️ |

