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
        id="2026-12-22-v3",
        title="Ježíš Bot v3 je tady ✝️",
        changes=(
            "Požehnání ke hrám chodí nejvýš jednou denně a v noci bot mlčí. Vypnout si je můžeš "
            "v **/soukromi** – tam taky vypneš sledování her nebo oznámení levelu.",
            "Nová hudba: **/play** pustí odkaz i hledání z YouTube, ovládá se tlačítky pod přehrávačem "
            "a fronta přežije i restart bota.",
            "**/modlitba** – Otče náš, ranní a večerní modlitba, před zkouškou, za nemocné a další.",
            "**/serverstats** ukáže, kolik se tu hraje, co se hraje dnes a jak jde tento týden.",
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
