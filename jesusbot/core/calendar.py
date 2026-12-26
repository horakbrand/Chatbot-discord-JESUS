"""Čas (Europe/Prague) a církevní rok – období a svátky pro sváteční zprávy a barvy karet."""

from __future__ import annotations

import datetime
from dataclasses import dataclass
from typing import Optional

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover - Python < 3.9
    ZoneInfo = None  # type: ignore

_TZ_NAME = "Europe/Prague"


def set_timezone(name: str) -> None:
    global _TZ_NAME
    _TZ_NAME = name or "Europe/Prague"


def tz() -> datetime.tzinfo:
    if ZoneInfo is not None:
        try:
            return ZoneInfo(_TZ_NAME)
        except Exception:  # chybí tzdata (Windows bez balíčku tzdata)
            pass
    return datetime.timezone(datetime.timedelta(hours=1))


def now() -> datetime.datetime:
    return datetime.datetime.now(tz())


def today() -> datetime.date:
    return now().date()


def local_time(hour: int, minute: int = 0) -> datetime.time:
    """Čas s časovou zónou pro tasks.loop(time=...) – správně i přes změnu času."""
    return datetime.time(hour=hour, minute=minute, tzinfo=tz())


def week_key(d: Optional[datetime.date] = None) -> str:
    d = d or today()
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def is_quiet_hours(dt: Optional[datetime.datetime] = None, start: int = 22, end: int = 8) -> bool:
    h = (dt or now()).hour
    return h >= start or h < end


# ── církevní rok ─────────────────────────────────────────────────────────────
def easter(year: int) -> datetime.date:
    """Velikonoční neděle (gregoriánský kalendář, anonymní algoritmus)."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    month, day = divmod(h + l_ - 7 * m + 114, 31)
    return datetime.date(year, month, day + 1)


def first_advent(year: int) -> datetime.date:
    """1. neděle adventní = 4. neděle před Božím hodem vánočním (27.11.–3.12.)."""
    christmas = datetime.date(year, 12, 25)
    days_back = (christmas.weekday() + 1) % 7 or 7  # poslední neděle PŘED 25.12.
    return christmas - datetime.timedelta(days=days_back + 21)


@dataclass(frozen=True)
class Season:
    key: str
    name: str
    emoji: str
    color: int  # pro embedy a karty


# Liturgické barvy: advent a půst fialová, Vánoce a Velikonoce bílá/zlatá, mezidobí zelená
# (červená jen v jednotlivé dny, viz liturgical_color). Bílá by v Discordu zanikla → světle zlatá.
SEASONS = {
    "advent": Season("advent", "Advent", "🕯️", 0x6A4C93),
    "christmas": Season("christmas", "Vánoční doba", "🎄", 0xF3DFA2),
    "lent": Season("lent", "Postní doba", "🌿", 0x7D3C98),
    "holyweek": Season("holyweek", "Svatý týden", "✝️", 0x5B2C6F),
    "easter": Season("easter", "Velikonoční doba", "🌅", 0xF1C40F),
    "ordinary": Season("ordinary", "Liturgické mezidobí", "🌿", 0x27AE60),
}


def season_for(d: Optional[datetime.date] = None) -> Season:
    d = d or today()
    e = easter(d.year)
    adv = first_advent(d.year)
    if d >= adv and d < datetime.date(d.year, 12, 24):
        return SEASONS["advent"]
    if d >= datetime.date(d.year, 12, 24) or d <= datetime.date(d.year, 1, 6):
        return SEASONS["christmas"]
    ash = e - datetime.timedelta(days=46)
    palm = e - datetime.timedelta(days=7)
    if palm <= d < e:
        return SEASONS["holyweek"]
    if ash <= d < palm:
        return SEASONS["lent"]
    if e <= d <= e + datetime.timedelta(days=49):
        return SEASONS["easter"]
    return SEASONS["ordinary"]


RED = 0xC0392B  # Květná neděle, Velký pátek, Letnice


def liturgical_color(d: Optional[datetime.date] = None) -> int:
    """Barva proužku karet a embedů podle církevního roku."""
    d = d or today()
    e = easter(d.year)
    if d in (e - datetime.timedelta(days=7), e - datetime.timedelta(days=2), e + datetime.timedelta(days=49)):
        return RED
    return season_for(d).color


@dataclass(frozen=True)
class Feast:
    name: str
    emoji: str
    greeting: str


def feast_for(d: Optional[datetime.date] = None) -> Optional[Feast]:
    """Významný den (svátek), nebo None. Pevné i pohyblivé svátky."""
    d = d or today()
    e = easter(d.year)
    moving = {
        e - datetime.timedelta(days=46): Feast("Popeleční středa", "🌿", "Začíná postní doba – čas ztišit se a vrátit se k tomu podstatnému."),
        e - datetime.timedelta(days=7): Feast("Květná neděle", "🌴", "Ježíš vjíždí do Jeruzaléma. Hosana!"),
        e - datetime.timedelta(days=3): Feast("Zelený čtvrtek", "🍞", "Den poslední večeře. Ať nás společný stůl spojuje."),
        e - datetime.timedelta(days=2): Feast("Velký pátek", "✝️", "Den, kdy Kristus dal život z lásky k nám. Ztišme se."),
        e - datetime.timedelta(days=1): Feast("Bílá sobota", "🕯️", "Ticho před vzkříšením. Bdíme a čekáme."),
        e: Feast("Velikonoční neděle", "🌅", "Kristus vstal z mrtvých! Opravdu vstal! Požehnané Velikonoce!"),
        e + datetime.timedelta(days=1): Feast("Velikonoční pondělí", "🐣", "Krásné Velikonoční pondělí! Užij si sváteční den."),
        e + datetime.timedelta(days=39): Feast("Nanebevstoupení Páně", "☁️", "Kristus vystoupil k Otci – a slíbil, že je s námi po všechny dny."),
        e + datetime.timedelta(days=49): Feast("Letnice", "🔥", "Seslání Ducha svatého. Ať nás naplní odvahou a radostí!"),
        first_advent(d.year): Feast("1. neděle adventní", "🕯️", "Zapalujeme první svíčku. Začíná čas čekání na Ježíše."),
    }
    if d in moving:
        return moving[d]
    fixed = {
        (1, 1): Feast("Nový rok", "🎆", "Požehnaný nový rok! Ať je plný pokoje, zdraví a dobrých her."),
        (1, 6): Feast("Tři králové", "👑", "Mudrci našli Krále. Ať i my najdeme cestu k Němu."),
        (2, 2): Feast("Hromnice", "🕯️", "Svátek Uvedení Páně do chrámu – Kristus, světlo národů."),
        (3, 19): Feast("Svatý Josef", "🔨", "Svátek sv. Josefa – patrona rodin a všech poctivě pracujících."),
        (7, 5): Feast("Cyril a Metoděj", "📜", "Připomínáme věrozvěsty, kteří k nám přinesli víru a písmo."),
        (7, 6): Feast("Mistr Jan Hus", "🔥", "„Hledej pravdu, slyš pravdu, uč se pravdě, miluj pravdu…“"),
        (9, 28): Feast("Svatý Václav", "🛡️", "Svatý Václave, nedej zahynouti nám ni budoucím!"),
        (11, 1): Feast("Všech svatých", "✨", "Slavnost všech svatých – i těch, jejichž jména neznáme."),
        (11, 2): Feast("Památka zesnulých", "🕯️", "Vzpomínáme na ty, kdo už odešli. Odpočinutí věčné dej jim, Pane."),
        (12, 6): Feast("Svatý Mikuláš", "🎁", "Ať dnes každý dostane něco dobrého – a ať se najde i někdo, kdo rozdává."),
        (12, 24): Feast("Štědrý den", "🌟", "Dnes se nám narodil Spasitel! Požehnané a pokojné Vánoce!"),
        (12, 25): Feast("Boží hod vánoční", "🎄", "Slovo se stalo tělem. Krásné a požehnané Vánoce!"),
        (12, 26): Feast("Svatý Štěpán", "🎶", "Vánoční radost pokračuje. Krásný svátek sv. Štěpána!"),
        (12, 31): Feast("Silvestr", "🥂", "Díky za uplynulý rok, za všechno dobré i za to, co jsme se naučili."),
    }
    return fixed.get((d.month, d.day))
