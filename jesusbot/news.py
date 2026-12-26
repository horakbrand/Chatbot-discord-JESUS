"""Novinky pro členy – co je nového v botovi (vzor: bot Šafář, src/changelog.ts).

S každou změnou, kterou členové uvidí, přidej záznam NA ZAČÁTEK seznamu. Po nasazení ho bot
pošle do kanálu 📣 Novinky (/nastaveni → Kanály), na každý server jednou, nikoho neoznačí
a v nočním klidu (22–8) počká do rána.

Čtou to všichni členové: krátce, česky a bez technických slov. `id` se po vydání už nikdy
nemění – podle něj bot pozná, co už oznámil.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple


@dataclass(frozen=True)
class Release:
    id: str
    title: str
    changes: Tuple[str, ...]


NEWS: List[Release] = [
    Release(
        id="2026-12-26-ochrana",
        title="Ochrana proti spamu 🛡️",
        changes=(
            "Bot teď hlídá spam. Když někdo rozešle zprávy do více kanálů naráz nebo zahltí kanál, "
            "bot ho umlčí a spam smaže. Zjevné spamboty rovnou zabanuje.",
            "Pomůže to hlavně, když někomu ukradnou účet a začne z něj chodit podvodný odkaz "
            "na „Nitro zdarma“.",
            "Co píšeš, bot pořád nečte. Sleduje jen, kolik zpráv kdo posílá a kam.",
            "Každý zásah vidí moderátoři a jedním tlačítkem ho můžou vrátit. Kdyby tě bot umlčel "
            "omylem, ozvi se jim.",
        ),
    ),
    Release(
        id="2026-12-22-medal",
        title="Oprava pro hráče s Medalem 🎬",
        changes=(
            "Kdo nahrává klipy přes Medal, už nedostane požehnání ke hře dvakrát.",
            "Hodiny z Medalu se přičtou ke správné hře, takže v profilu a žebříčcích už nebude "
            "stejná hra dvakrát.",
        ),
    ),
    Release(
        id="2026-12-22-hodiny",
        title="Odehrané hodiny pro všechny 🎮",
        changes=(
            "Odehrané hodiny se teď počítají všem, kdo hrají – žebříčky a statistiky serveru jsou tak "
            "kompletní.",
            "Požehnání ke hrám chodí všem hráčům, jak ho nastaví správce serveru (nejvýš 1× denně, "
            "v noci ne). V **/soukromi** zůstalo jen oznámení nového levelu.",
        ),
    ),
    Release(
        id="2026-12-22-v3",
        title="Ježíš Bot v3 je tady ✝️",
        changes=(
            "Požehnání ke hrám chodí nejvýš jednou denně a v noci bot mlčí. Vypnout si je můžeš "
            "v **/soukromi** – tam taky vypneš sledování her nebo oznámení levelu.",
            "Nové minihry: **/minihra** – doplň verš, ze které knihy je verš, kdo to řekl a šibenice. "
            "Jde to hrát i společně s ostatními v kanálu.",
            "**/squadup** sežene partu na hraní: kartu s tlačítky Jdu / Nejdu, nikoho neoznačí.",
            "**/profile** je nová karta s levelem, postupem k dalšímu levelu a nejhranějšími hrami.",
            "Nová hudba: **/play** pustí odkaz i hledání z YouTube, ovládá se tlačítky pod přehrávačem "
            "a fronta přežije i restart bota.",
            "**/serverstats** ukáže, kolik se tu hraje, co se hraje dnes a jak jde tento týden.",
            "Hry zdarma nově i z itch.io a u Epicu uvidíš, co bude zdarma brzy.",
            "Barva zpráv se mění podle církevního roku – v adventu fialová, o Vánocích zlatá, v mezidobí zelená.",
            "Nováčky může bot vítat uvítací kartou a s odcházejícími se krátce rozloučí.",
            "Málo používané příkazy (/verse, /bless, /rollblessing, /versfight) zmizely. Co bot umí, "
            "najdeš v **/help**.",
        ),
    ),
]


def unannounced(news: List[Release], last_id: Optional[str]) -> List[Release]:
    """Co bot na serveru ještě neoznámil, od nejstaršího.

    Když zatím nic neoznámil (nebo poslední oznámený záznam zmizel), pošle jen nejnovější,
    ať kanál nezaplaví celou historií.
    """
    ids = [r.id for r in news]
    if last_id not in ids:
        return news[:1]
    return list(reversed(news[: ids.index(last_id)]))
