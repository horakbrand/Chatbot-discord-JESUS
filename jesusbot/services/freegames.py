"""Hry zdarma: Epic Games (oficiální API), GamerPower (Steam, GOG, itch.io) a PlayStation Plus (blog RSS).

Všechno je asynchronní (aiohttp) – v2 stahovala přes `requests` přímo v event loopu
a celý bot na desítky sekund zamrzl (#1). Parsery jsou čisté funkce → dají se testovat.
"""

from __future__ import annotations

import asyncio
import datetime as dt
import email.utils
import html
import logging
import re
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

log = logging.getLogger(__name__)

EPIC_URL = "https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions?locale=cs&country=CZ&allowCountries=CZ"
GAMERPOWER_URL = "https://www.gamerpower.com/api/giveaways?platform={platform}&type=game&sort-by=date"
PS_FEED_URL = "https://blog.playstation.com/tag/playstation-plus/feed/"
USER_AGENT = "Mozilla/5.0 (compatible; JesusDiscordBot/3.0)"
CACHE_SECONDS = 30 * 60


@dataclass
class FreeGame:
    source: str  # epic | steam | gog | playstation | …
    id: str
    title: str
    url: str
    image: Optional[str] = None
    worth: Optional[str] = None
    ends_at: Optional[dt.datetime] = None  # UTC
    starts_at: Optional[dt.datetime] = None
    upcoming: bool = False
    note: Optional[str] = None

    @property
    def key(self) -> str:
        """Klíč pro „už posláno“ – stejná hra znovu zdarma za měsíc se pošle znovu."""
        end = self.ends_at.strftime("%Y%m%d") if self.ends_at else "-"
        return f"{self.source}:{self.id}:{end}"[:200]


@dataclass
class FetchResult:
    games: List[FreeGame] = field(default_factory=list)
    status: Dict[str, str] = field(default_factory=dict)  # zdroj → "ok" / chyba
    fetched_at: float = 0.0


# Obchody v pořadí, v jakém se ukazují (a nabízí v /nastaveni → Hry zdarma)
PLATFORMS = ("epic", "steam", "gog", "itchio", "playstation")

SOURCE_LABELS = {
    "epic": ("Epic Games", 0x2A2A2A, "🟣"),
    "steam": ("Steam", 0x1B2838, "🎮"),
    "gog": ("GOG", 0x86328A, "🟪"),
    "playstation": ("PlayStation Plus", 0x0070D1, "🎪"),
    "itchio": ("itch.io", 0xFA5C5C, "🧡"),
}


# ──────────────────────────────────────────────────────────────────────────────
#  Pomocné
# ──────────────────────────────────────────────────────────────────────────────
def _parse_iso(value: Any) -> Optional[dt.datetime]:
    if not value or not isinstance(value, str):
        return None
    try:
        d = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


# ──────────────────────────────────────────────────────────────────────────────
#  Epic
# ──────────────────────────────────────────────────────────────────────────────
def _epic_slug(el: dict) -> Optional[str]:
    for path in ("catalogNs", "offerMappings"):
        container = el.get(path) or {}
        mappings = container.get("mappings") if isinstance(container, dict) else container
        for m in mappings or []:
            if isinstance(m, dict) and m.get("pageSlug"):
                return str(m["pageSlug"])
    slug = el.get("productSlug")
    if isinstance(slug, str) and slug and slug != "[]":
        return slug.split("/")[0]
    slug = el.get("urlSlug")
    if isinstance(slug, str) and slug and not re.fullmatch(r"[0-9a-f]{32}", slug):
        return slug
    return None


def _epic_image(el: dict) -> Optional[str]:
    images = [i for i in el.get("keyImages") or [] if isinstance(i, dict) and i.get("url")]
    for wanted in ("OfferImageWide", "DieselStoreFrontWide", "featuredMedia", "Thumbnail"):
        for img in images:
            if img.get("type") == wanted:
                return img["url"]
    return images[0]["url"] if images else None


def _active_free_offer(offer_groups: Any, now: dt.datetime) -> Optional[Tuple[dt.datetime, dt.datetime]]:
    for group in offer_groups or []:
        for offer in (group or {}).get("promotionalOffers") or []:
            start, end = _parse_iso(offer.get("startDate")), _parse_iso(offer.get("endDate"))
            pct = (offer.get("discountSetting") or {}).get("discountPercentage")
            if pct == 0 and start and end:
                return start, end
    return None


def parse_epic(data: dict, now: Optional[dt.datetime] = None) -> List[FreeGame]:
    now = now or _now()
    if not isinstance(data, dict):
        return []
    store = ((data.get("data") or {}).get("Catalog") or {}).get("searchStore") or {}
    elements = store.get("elements") or []
    out: List[FreeGame] = []
    for el in elements:
        if not isinstance(el, dict):
            continue
        promos = el.get("promotions") or {}
        current = _active_free_offer(promos.get("promotionalOffers"), now)
        upcoming = None if current else _active_free_offer(promos.get("upcomingPromotionalOffers"), now)
        window = current or upcoming
        if not window:
            continue
        start, end = window
        if current and not (start <= now <= end):
            continue
        slug = _epic_slug(el)
        url = f"https://store.epicgames.com/cs/p/{slug}" if slug else "https://store.epicgames.com/cs/free-games"
        price = ((el.get("price") or {}).get("totalPrice") or {}).get("fmtPrice") or {}
        worth = price.get("originalPrice") if price.get("originalPrice") not in (None, "0", "0,00 Kč") else None
        out.append(FreeGame(
            source="epic", id=str(el.get("id") or slug or el.get("title")), title=str(el.get("title") or "Hra zdarma"),
            url=url, image=_epic_image(el), worth=worth, ends_at=end, starts_at=start, upcoming=bool(upcoming),
        ))
    return out


# ──────────────────────────────────────────────────────────────────────────────
#  GamerPower
# ──────────────────────────────────────────────────────────────────────────────
_GP_TITLE = re.compile(r"\s*(\((steam|gog|epic games|itch\.?io|pc)\)|giveaway|free|key)\s*$", re.I)


def _clean_gp_title(title: str) -> str:
    prev = None
    t = title.strip()
    while prev != t:
        prev = t
        t = _GP_TITLE.sub("", t).strip(" -–")
    return t or title


def parse_gamerpower(data: Any, platform: str, now: Optional[dt.datetime] = None) -> List[FreeGame]:
    """GamerPower vrací seznam; když nic není, vrací objekt se status_message."""
    now = now or _now()
    if not isinstance(data, list):
        return []
    out: List[FreeGame] = []
    for g in data:
        if not isinstance(g, dict) or str(g.get("status", "Active")).lower() != "active":
            continue
        platforms = str(g.get("platforms") or "").lower()
        if "epic" in platforms and platform != "epic":
            continue  # Epic bereme z oficiálního API
        end = None
        raw_end = g.get("end_date")
        if raw_end and raw_end != "N/A":
            try:
                end = dt.datetime.strptime(str(raw_end), "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc)
            except ValueError:
                end = None
        if end and end < now:
            continue
        worth = g.get("worth")
        out.append(FreeGame(
            source=platform, id=str(g.get("id")), title=_clean_gp_title(str(g.get("title") or "Hra zdarma")),
            url=str(g.get("open_giveaway_url") or g.get("gamerpower_url") or "https://www.gamerpower.com"),
            image=g.get("image") or g.get("thumbnail"), worth=worth if worth and worth != "N/A" else None, ends_at=end,
        ))
    return out


# ──────────────────────────────────────────────────────────────────────────────
#  PlayStation Plus (měsíční hry z blogu)
# ──────────────────────────────────────────────────────────────────────────────
_PS_MONTHLY = re.compile(r"monthly games|plus games for|playstation plus (essential|games)", re.I)
MEDIA_NS = {"media": "http://search.yahoo.com/mrss/", "content": "http://purl.org/rss/1.0/modules/content/"}


def _rss_image(item: ET.Element) -> Optional[str]:
    for tag in ("media:content", "media:thumbnail"):
        el = item.find(tag, MEDIA_NS)
        if el is not None and el.attrib.get("url"):
            return el.attrib["url"]
    for tag in ("content:encoded", "description"):
        el = item.find(tag, MEDIA_NS) if ":" in tag else item.find(tag)
        if el is not None and el.text:
            m = re.search(r'<img[^>]+src="([^"]+)"', el.text, re.I)
            if m:
                return html.unescape(m.group(1))
    return None


def parse_ps_feed(xml_bytes: bytes, now: Optional[dt.datetime] = None, max_age_days: int = 35) -> List[FreeGame]:
    now = now or _now()
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return []
    out: List[FreeGame] = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        if not title or not _PS_MONTHLY.search(title):
            continue
        link = (item.findtext("link") or "").strip() or "https://blog.playstation.com"
        pub = item.findtext("pubDate")
        published = None
        if pub:
            try:
                published = email.utils.parsedate_to_datetime(pub)
            except (TypeError, ValueError):
                published = None
        if published and (now - published).days > max_age_days:
            continue
        out.append(FreeGame(
            source="playstation", id=link.rstrip("/").rsplit("/", 1)[-1][:80], title=html.unescape(title), url=link,
            image=_rss_image(item), starts_at=published, note="Měsíční hry pro předplatitele PS Plus",
        ))
        if len(out) >= 1:  # stačí nejnovější oznámení
            break
    return out


# ──────────────────────────────────────────────────────────────────────────────
#  Služba
# ──────────────────────────────────────────────────────────────────────────────
class FreeGamesService:
    def __init__(self) -> None:
        self._session = None
        self._cache: Optional[FetchResult] = None
        self._lock = asyncio.Lock()

    async def _get_session(self):
        import aiohttp  # přichází s discord.py

        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=20),
                headers={"User-Agent": USER_AGENT, "Accept": "application/json, application/rss+xml, */*"},
            )
        return self._session

    async def close(self) -> None:
        if self._session is not None and not self._session.closed:
            await self._session.close()

    async def _json(self, url: str) -> Any:
        s = await self._get_session()
        async with s.get(url) as r:
            if r.status >= 400:
                raise RuntimeError(f"HTTP {r.status}")
            return await r.json(content_type=None)

    async def _bytes(self, url: str) -> bytes:
        s = await self._get_session()
        async with s.get(url) as r:
            if r.status >= 400:
                raise RuntimeError(f"HTTP {r.status}")
            return await r.read()

    async def fetch(self, force: bool = False) -> FetchResult:
        async with self._lock:
            if not force and self._cache and time.time() - self._cache.fetched_at < CACHE_SECONDS:
                return self._cache
            result = FetchResult(fetched_at=time.time())

            async def run(name: str, coro) -> None:
                try:
                    games = await coro
                    result.games.extend(games)
                    result.status[name] = "ok"
                except Exception as e:
                    result.status[name] = f"{type(e).__name__}: {e}"[:200]
                    log.warning("Hry zdarma: zdroj %s selhal: %s", name, e)

            async def epic():
                return parse_epic(await self._json(EPIC_URL))

            async def gp(platform: str):
                return parse_gamerpower(await self._json(GAMERPOWER_URL.format(platform=platform)), platform)

            async def ps():
                return parse_ps_feed(await self._bytes(PS_FEED_URL))

            await asyncio.gather(
                run("epic", epic()), run("steam", gp("steam")), run("gog", gp("gog")), run("itchio", gp("itchio")),
                run("playstation", ps()),
            )
            # duplicitní tituly napříč zdroji (stejná hra na Steamu i GOG) – nech první
            seen = set()
            unique = []
            for g in result.games:
                k = (g.title.casefold(), g.upcoming)
                if k not in seen:
                    seen.add(k)
                    unique.append(g)
            order = {p: i for i, p in enumerate(PLATFORMS)}
            unique.sort(key=lambda g: (g.upcoming, order.get(g.source, 9)))
            result.games = unique
            if any(v == "ok" for v in result.status.values()):
                self._cache = result
            return result


__all__ = [
    "FetchResult", "FreeGame", "FreeGamesService", "PLATFORMS", "SOURCE_LABELS",
    "parse_epic", "parse_gamerpower", "parse_ps_feed",
]
