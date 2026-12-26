# 🔒 Zásady ochrany soukromí – Ježíš Discord Bot

**Platné od 26. 12. 2026**

Tady zjistíš, jaké údaje Ježíš Bot zpracovává, proč je potřebuje, jak dlouho je uchovává a jak požádat o jejich smazání. Jde o osobní projekt jednotlivce. Údaje slouží výhradně k zajištění funkcí bota.
Neprodávají se, nesdílí se a nepoužívají se k reklamě.

---

## Kdo bota provozuje

Provozovatelem Ježíš Bota a správcem údajů je **Matěj Horák** ([horakbrand](https://github.com/horakbrand)).

- 📧 E-mail: **matej@horakbrand.cz**
- 🐙 GitHub: [horakbrand/Chatbot-discord-JESUS](https://github.com/horakbrand/Chatbot-discord-JESUS)
  (přes *Issues*, když ti nevadí veřejný dotaz)

Bot běží na Raspberry Pi autora v České republice. Data nejsou v žádném cloudu.

> Kód je veřejný. Kdo si spustí **vlastní kopii** bota, je správcem dat své kopie on, ne autor
> těchto zásad.

---

## Co bot NEDĚLÁ

- **Nečte tvoje zprávy.** Nemá ani oprávnění k jejich obsahu (Message Content intent je vypnutý).
- **Nenahrává hlasové kanály** a z hlasu nic neukládá. Do hlasových kanálů se připojuje pouze kvůli přehrávání hudby.
- Neukládá e-mail, IP adresu, telefon ani nic dalšího z tvého Discord účtu kromě čísla účtu (ID).
- Nepoužívá analytiku, reklamy ani sledovací služby třetích stran.
- Nikomu data neprodává ani nepředává.

---

## Co bot ukládá

Všechno je v jedné databázi (SQLite) na Raspberry Pi. Z identifikačních údajů členů se ukládá pouze **Discord ID**
(číslo účtu), jméno ani přezdívka ne. Ty bot čte z Discordu, až když je potřebuje zobrazit.

### O členech

| Co | Proč | Jak dlouho |
|---|---|---|
| **XP** a datum, kdy tě bot poprvé zaznamenal | level, `/profile`, `/leaderboard` | dokud bot běží, nebo dokud nepožádáš o smazání |
| **Odehrané hodiny podle her** (název hry, počet hodin a datum posledního hraní) | `/profile`, žebříčky, statistiky serveru | stejně |
| **Hodiny za aktuální týden** | týdenní žebříček a nedělní souhrn | vynulují se každou neděli; archiv souhrnů (tvoje hodiny za týden) se drží asi půl roku |
| **Kdo co dnes hrál** (server, hra, den) | večerní souhrn, „🕹️ Dnes se hraje“ | 14 dní |
| **Tvoje volby z `/soukromi`** | aby je bot dodržoval | dokud je nezměníš |
| Krátkodobá počítadla (požehnání 1× denně, limit XP z kvízů a miniher) | limity proti spamu a farmení | do konce dne, nejdéle do neděle |
| **Parta z `/squadup`** (kdo svolal, kdo jde, hra, kdy) | aby fungovala tlačítka Jdu / Nejdu | jeden den po uzavření náboru spoluhráčů |
| **Fronta hudby** při restartu bota (skladby a kdo je přidal) | aby hudba po restartu pokračovala | do obnovení fronty po startu |
| **Série veršů z v2** (počet dní) | převedená ze staré verze, bot ji už nezobrazuje | dokud nepožádáš o smazání |

**Odkud bot ví, co hraješ:** jen z tvého stavu „Hraje…“ na Discordu (Presence intent). Hodiny se
počítají všem, kdo hru sdílejí. Když ji v Discordu nesdílíš (Nastavení → Soukromí aktivit), bot
o ní neví.

### O serverech

Nastavení z `/nastaveni` (vybrané kanály a role, zapnuté zprávy), souhrnná čísla
serveru (počet skladeb, XP, hodin, kvízů, miniher – bez jmen) a co už bot na server poslal
(hry zdarma, novinky), aby bot stejné nabídky a novinky neposílal opakovaně.

### Co bot jen zpracuje a neuloží

- **Seznam členů a jejich stav** (online, co hrají): drží se jen v paměti, pro účely uvítání,
  žebříčkům (jen členové serveru) a požehnání ke hrám.
- **Hudba:** odkaz nebo hledaný text z `/play` bot pošle YouTube (přes yt-dlp) z Raspberry Pi.
  YouTube se nedozví, kdo o skladbu požádal.
- **Hry zdarma:** bot stahuje seznamy z Epic Games, GamerPower a PlayStation Blogu. Neposílá
  jim žádná data o lidech.
- **Ochrana proti spamu:** u nových zpráv bot vidí jen to, kdo je poslal, kam a kdy (obsah ne).
  V paměti to drží jen pár minut, aby poznal spam do více kanálů naráz nebo záplavu zpráv. Když
  zasáhne (umlčí, smaže spam, zabanuje spambota), pošle hlášení do logovacího kanálu serveru
  a ID člena se objeví v logu na Pi. U nově příchozích bot hlásí i stáří účtu. Hlášení v kanálu
  serveru vidí ti, komu ho správci zpřístupní, a mazat je můžou zase jen oni, bot je nemaže.

### Logy a zálohy

- **Logy** (systémový deník na Pi) obsahují technické údaje a u změn nastavení ID toho, kdo
  je udělal. Systém je po čase sám maže.
- **Zálohy databáze:** běžných záloh se drží 14 (zhruba posledních 14 dní). Zálohy před
  změnou struktury dat (soubory `*-pre-*`) a původní data z verze 2 (`bot_data.json`) se
  automaticky nemažou, aby bylo možné obnovit údaje v případě problémů. Na požádání z nich tvoje
  data smažu ručně.

---

## Právní základ zpracování

Data se zpracovávají z **oprávněného zájmu** (čl. 6 odst. 1 písm. f GDPR): bez nich by funkce,
které si na serveru zapneš nebo použiješ (levely, statistiky, žebříčky, minihry), nefungovaly.
Zpracovává se jen to nejnutnější. Odehrané hry se evidují u členů serverů, kde bot působí a kde je jejich herní aktivita dostupná z Discordu.
Ochrana proti spamu běží z oprávněného zájmu na bezpečí serverů a jejich členů (proti podvodným
odkazům a ukradeným účtům).

---

## Tvoje možnosti

- **Vypnout oznámení nového levelu:** v `/soukromi`.
- **Získat přehled uložených údajů nebo požádat o jejich smazání:** napiš na **matej@horakbrand.cz** (nebo přes
  GitHub) a připoj svoje Discord ID (Nastavení → Pokročilé → Režim vývojáře, pak pravým
  kliknutím na sebe → Kopírovat ID). Odpovím nejpozději do měsíce a data smažu z databáze
  i ze záloh.
- **Požádat o opravu údajů, omezení zpracování nebo vznést námitku:** kontaktuj mě stejným způsobem.
- **Nesouhlasíš se zásahem ochrany proti spamu?** Ozvi se moderátorům serveru, každý zásah můžou
  vrátit. Rozhodují o něm oni, ne autor bota (viz [podmínky](terms-of-service.md#ochrana-proti-spamu)).
- **Stížnost** můžeš podat u Úřadu pro ochranu osobních údajů ([uoou.cz](https://uoou.cz)).

Po odebrání bota ze serveru zůstává nastavení serveru uložené pro případ jeho opětovného přidání.
Na požádání ho smažu.

---

## Věk

Bot je pro lidi, kteří smí používat Discord podle jeho podmínek. Vědomě nesbírá víc údajů
o dětech než o komkoli jiném (viz tabulka výš).

---

## Změny těchto zásad

Při změně zásad se aktualizuje datum platnosti a změny se zaznamenají v
[CHANGELOGu](docs/CHANGELOG.md). Důležité změny bot oznámí v kanálu 📣 Novinky na serverech,
které ho mají zapnutý.

Související: [Podmínky používání](terms-of-service.md)
