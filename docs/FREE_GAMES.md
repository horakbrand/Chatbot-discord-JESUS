# 🎁 Hry zdarma – jak to funguje

Bot sleduje časově omezené nabídky her zdarma a každý den ve **20:10** pošle do kanálu jen ty **nové**. Bot stejnou nabídku na serveru neopakuje po dobu 120 dní.

## Zdroje

| Obchod | Odkud | Poznámka |
|---|---|---|
| 🟣 **Epic Games** | oficiální API obchodu | týdenní hry zdarma + „brzy zdarma“ |
| 🎮 **Steam** | [GamerPower](https://www.gamerpower.com) | limitované akce |
| 🟪 **GOG** | GamerPower | |
| 🧡 **itch.io** | GamerPower | |
| 🎪 **PlayStation Plus** | RSS blogu PlayStation | jen nejnovější oznámení měsíčních her |

Všechno se stahuje asynchronně (bot přitom nezamrzne) s 30minutovou mezipamětí. Pokud jeden zdroj selže, ostatní mohou fungovat dál. Pokud nelze načíst žádný zdroj, bot to zkusí znovu ve 20:40 a 21:30.

## Nastavení (`/nastaveni` → 🎁 Hry zdarma)

- **Denní přehled**: zapnout nebo vypnout.
- **Kanál**: kam přehled chodí.
- **Obchody**: výběr obchodů, ze kterých chceš dostávat nabídky. Platí i pro `/freegames` na daném serveru. Ve výchozím nastavení jsou vybrané všechny obchody.
- **Role k označení** (volitelné): bot ji označí jen u zprávy s novými hrami. Bez výběru nikoho
  neoznačí. Bot tuto roli nepřiděluje. Členové si ji volí sami. Aby šla označit, musí mít zapnuté
  „Povolit všem @zmínit tuto roli“ (nebo bot oprávnění Zmínit @everyone). Kontrola v panelu
  na to upozorní.

## Jak zpráva vypadá

- Hlavička s počtem her a řádkem **🔜 Brzy zdarma** (Epic oznamuje příští hry dopředu). Hry,
  které budou zdarma později, se nezobrazují v samostatných zprávách.
- Každá aktuální nabídka má vlastní kartu: obrázek, do kdy je zdarma, běžná cena a odkaz do obchodu. U jedné až tří her
  je obrázek velký, u více her se zobrazuje náhled. Jedna zpráva obsahuje nejvýše 9 her.

## Příkaz

`/freegames` ukáže, co je zdarma právě teď (i hry, které už se na server poslaly).

## Když to nejde

| Problém | Co zkusit |
|---|---|
| Ve 20:10 nic nepřišlo | nic nového není (posílají se jen nové hry), nebo chybí kanál – Kontrola v `/nastaveni` |
| `/freegames` je prázdné | buď nejsou žádné nabídky, nebo došlo k výpadku zdrojů. Zkus to později. |
| Chci vidět, co selhalo | `journalctl -u discordbot | grep "Hry zdarma"` |

Viz taky [TROUBLESHOOTING.md](TROUBLESHOOTING.md).
