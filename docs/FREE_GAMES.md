# 🎁 Hry zdarma – jak to funguje

Bot hlídá hry, které jsou na chvíli zdarma, a každý den ve **20:10** pošle do kanálu jen ty
**nové**. Stejná hra se na server nepošle dvakrát (pamatuje si to 120 dní).

## Zdroje

| Obchod | Odkud | Poznámka |
|---|---|---|
| 🟣 **Epic Games** | oficiální API obchodu | týdenní hry zdarma + „brzy zdarma“ |
| 🎮 **Steam** | [GamerPower](https://www.gamerpower.com) | limitované akce |
| 🟪 **GOG** | GamerPower | |
| 🧡 **itch.io** | GamerPower | |
| 🎪 **PlayStation Plus** | RSS blogu PlayStation | jen nejnovější oznámení měsíčních her |

Všechno se stahuje asynchronně (bot přitom nezamrzne) s 30minutovou mezipamětí. Když jeden zdroj
nejde, ostatní fungují dál. Když nejdou všechny, bot to zkusí znovu ve 20:40 a 21:30.

## Nastavení (`/nastaveni` → 🎁 Hry zdarma)

- **Denní přehled**: zapnout nebo vypnout.
- **Kanál**: kam přehled chodí.
- **Obchody**: ze kterých obchodů posílat. Platí i pro `/freegames` na tom serveru. Výchozí jsou všechny.
- **Role k označení** (nepovinné): bot ji označí jen u zprávy s novými hrami. Bez výběru nikoho
  neoznačí. Roli nikomu nedává, lidi si ji berou sami. Aby šla označit, musí mít zapnuté
  „Povolit všem @zmínit tuto roli“ (nebo bot oprávnění Zmínit @everyone). Kontrola v panelu
  na to upozorní.

## Jak zpráva vypadá

- Hlavička s počtem her a řádkem **🔜 Brzy zdarma** (Epic oznamuje příští hry dopředu). Hry,
  které budou zdarma až brzy, samostatně nechodí.
- Pak jedna karta za hru: obrázek, do kdy je zdarma, běžná cena a odkaz do obchodu. Při 1–3 hrách
  velký obrázek, při více malý. Nejvýš 9 her na zprávu.

## Příkaz

`/freegames` ukáže, co je zdarma právě teď (i hry, které už se na server poslaly).

## Když to nejde

| Problém | Co zkusit |
|---|---|
| Ve 20:10 nic nepřišlo | nic nového není (posílají se jen nové hry), nebo chybí kanál – Kontrola v `/nastaveni` |
| `/freegames` je prázdné | opravdu nic zdarma není, nebo zdroje zrovna nejdou – zkus později |
| Chci vidět, co selhalo | `journalctl -u discordbot | grep "Hry zdarma"` |

Viz taky [TROUBLESHOOTING.md](TROUBLESHOOTING.md).
