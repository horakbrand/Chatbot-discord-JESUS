# 🔒 Zásady ochrany soukromí – Ježíš Discord Bot

**Platné od 22. 12. 2026** (verze bota 3.0.0)

Tady najdeš, jaká data Ježíš Bot zpracovává, proč, jak dlouho je drží a jak se jich zbavíš.
Je to hobby projekt jednoho člověka, žádná firma, a data slouží jen k tomu, aby bot fungoval.
Neprodávají se, nesdílí se a nepoužívají se k reklamě.

---

## Kdo bota provozuje

Ježíše Bota provozuje a správcem dat je **Matěj Horák** ([horakbrand](https://github.com/horakbrand)).

- 📧 E-mail: **matej@horakband.cz**
- 🐙 GitHub: [horakbrand/Chatbot-discord-JESUS](https://github.com/horakbrand/Chatbot-discord-JESUS)
  (přes *Issues*, když ti nevadí veřejný dotaz)

Bot běží na Raspberry Pi autora v České republice. Data nejsou v žádném cloudu.

> Kód je veřejný. Kdo si spustí **vlastní kopii** bota, je správcem dat své kopie on, ne autor
> těchto zásad.

---

## Co bot NEDĚLÁ

- **Nečte tvoje zprávy.** Nemá ani oprávnění k jejich obsahu (Message Content intent je vypnutý).
- **Nenahrává hlasové kanály** a z hlasu nic neukládá. Do voice chodí jen přehrávat hudbu.
- Neukládá e-mail, IP adresu, telefon ani nic dalšího z tvého Discord účtu kromě čísla účtu (ID).
- Nepoužívá analytiku, reklamy ani sledovací služby třetích stran.
- Nikomu data neprodává ani nepředává.

---

## Co bot ukládá

Všechno je v jedné databázi (SQLite) na Raspberry Pi. U lidí se ukládá jen **Discord ID**
(číslo účtu), jméno ani přezdívka ne. Ty bot čte z Discordu, až když je potřebuje zobrazit.

### O členech

| Co | Proč | Jak dlouho |
|---|---|---|
| **XP** a datum, kdy tě bot poprvé viděl | level, `/profile`, `/leaderboard` | dokud bot běží, nebo dokud nepožádáš o smazání |
| **Odehrané hodiny podle her** (název hry, počet hodin, kdy naposled) | `/profile`, žebříčky, statistiky serveru | stejně |
| **Hodiny za aktuální týden** | týdenní žebříček a nedělní souhrn | vynulují se každou neděli; archiv souhrnů (tvoje hodiny za týden) se drží asi půl roku |
| **Kdo co dnes hrál** (server, hra, den) | večerní souhrn, „🕹️ Dnes se hraje“ | 14 dní |
| **Tvoje volby z `/soukromi`** | aby je bot dodržoval | dokud je nezměníš |
| Krátkodobá počítadla (požehnání 1× denně, limit XP z kvízů a miniher) | limity proti spamu a farmení | do konce dne, nejdéle do neděle |
| **Parta z `/squadup`** (kdo svolal, kdo jde, hra, kdy) | aby fungovala tlačítka Jdu / Nejdu | den po uzavření party |
| **Fronta hudby** při restartu bota (skladby a kdo je přidal) | aby hudba po restartu pokračovala | do obnovení fronty po startu |
| **Série veršů z v2** (počet dní) | převedená ze staré verze, bot ji už nezobrazuje | dokud nepožádáš o smazání |

**Odkud bot ví, co hraješ:** jen z tvého stavu „Hraje…“ na Discordu (Presence intent). Když hru
v Discordu nesdílíš, bot o ní neví.

### O serverech

Nastavení z `/nastaveni` (vybrané kanály a role, zapnuté zprávy, text uvítání), souhrnná čísla
serveru (počet skladeb, XP, hodin, kvízů, miniher – bez jmen) a co už bot na server poslal
(hry zdarma, novinky), aby se to neopakovalo.

### Co bot jen zpracuje a neuloží

- **Seznam členů a jejich stav** (online, co hrají): drží se jen v paměti, kvůli uvítání,
  žebříčkům (jen členové serveru) a požehnání ke hrám.
- **Hudba:** odkaz nebo hledaný text z `/play` bot pošle YouTube (přes yt-dlp) z Raspberry Pi.
  YouTube se nedozví, kdo o skladbu požádal.
- **Hry zdarma:** bot stahuje seznamy z Epic Games, GamerPower a PlayStation Blogu. Neposílá
  jim žádná data o lidech.

### Logy a zálohy

- **Logy** (systémový deník na Pi) obsahují technické údaje a u změn nastavení ID toho, kdo
  je udělal. Systém je po čase sám maže.
- **Zálohy databáze:** běžných záloh se drží 14 (zhruba posledních 14 dní). Zálohy před
  změnou struktury dat (soubory `*-pre-*`) a původní data z verze 2 (`bot_data.json`) se
  automaticky nemažou, aby šla data obnovit, kdyby se něco pokazilo. Na požádání z nich tvoje
  data smažu ručně.

---

## Proč to smí (právní základ)

Data se zpracovávají z **oprávněného zájmu** (čl. 6 odst. 1 písm. f GDPR): bez nich by funkce,
které si na serveru zapneš nebo použiješ (levely, statistiky, žebříčky, minihry), nefungovaly.
Zpracovává se jen to nejnutnější a sledování her si můžeš kdykoli vypnout.

---

## Tvoje možnosti

- **Vypnout sledování her:** `/soukromi` → 🎮 Sledování her. Nové hodiny se přestanou
  počítat. Co už máš v profilu, zůstane, dokud nepožádáš o smazání.
- **Vypnout požehnání ke hrám a oznámení levelu:** taky v `/soukromi`.
- **Zjistit, co o tobě bot má, nebo to smazat:** napiš na **horakmat@email.cz** (nebo přes
  GitHub) a připoj svoje Discord ID (Nastavení → Pokročilé → Režim vývojáře, pak pravým
  kliknutím na sebe → Kopírovat ID). Odpovím nejpozději do měsíce a data smažu z databáze
  i ze záloh.
- **Opravit nebo omezit zpracování, nebo vznést námitku:** stejně, napiš.
- **Stížnost** můžeš podat u Úřadu pro ochranu osobních údajů ([uoou.cz](https://uoou.cz)).

Když bota vyhodí ze serveru, nastavení toho serveru zůstane uložené, kdyby se vrátil.
Na požádání ho smažu.

---

## Věk

Bot je pro lidi, kteří smí používat Discord podle jeho podmínek. Vědomě nesbírá víc údajů
o dětech než o komkoli jiném (viz tabulka výš).

---

## Změny těchto zásad

Když se zásady změní, změní se i datum nahoře a změna bude v
[CHANGELOGu](docs/CHANGELOG.md). Důležité změny bot oznámí v kanálu 📣 Novinky na serverech,
které ho mají zapnutý.

Související: [Podmínky používání](terms-of-service.md)
