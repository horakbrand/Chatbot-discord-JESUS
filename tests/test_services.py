"""Parsery her zdarma a třídění chyb yt-dlp – bez sítě, na vzorových datech.

Vzorky odpovídají formátům, které zdroje vracejí (Epic freeGamesPromotions,
GamerPower /api/giveaways, RSS PlayStation blogu). Když zdroj formát změní,
parser nesmí spadnout – jen vrátí méně her.
"""

from __future__ import annotations

import datetime as dt

import pytest

from jesusbot.services.freegames import parse_epic, parse_gamerpower, parse_ps_feed
from jesusbot.services.ytdlp import ErrorKind, classify_error, friendly_error, is_playlist_url, is_url

NOW = dt.datetime(2026, 12, 21, 18, 0, tzinfo=dt.timezone.utc)


def _epic_el(title, *, current=None, upcoming=None, slug="hra", pct=0, el_id="abc"):
    def offers(window):
        if not window:
            return []
        start, end = window
        return [{"promotionalOffers": [{
            "startDate": start, "endDate": end, "discountSetting": {"discountType": "PERCENTAGE", "discountPercentage": pct},
        }]}]

    return {
        "title": title,
        "id": el_id,
        "productSlug": slug,
        "catalogNs": {"mappings": [{"pageSlug": slug, "pageType": "productHome"}]} if slug else {"mappings": []},
        "keyImages": [
            {"type": "Thumbnail", "url": "https://cdn.example/thumb.jpg"},
            {"type": "OfferImageWide", "url": "https://cdn.example/wide.jpg"},
        ],
        "price": {"totalPrice": {"fmtPrice": {"originalPrice": "499,00 Kč", "discountPrice": "0"}}},
        "promotions": {
            "promotionalOffers": offers(current),
            "upcomingPromotionalOffers": [
                {"promotionalOffers": o["promotionalOffers"]} for o in offers(upcoming)
            ] if upcoming else [],
        },
    }


def _epic(*elements):
    return {"data": {"Catalog": {"searchStore": {"elements": list(elements)}}}}


# ── Epic ──────────────────────────────────────────────────────────────────────
def test_epic_current_and_upcoming():
    data = _epic(
        _epic_el("Hra Teď", current=("2026-12-18T16:00:00.000Z", "2026-12-25T16:00:00.000Z"), slug="hra-ted"),
        _epic_el("Hra Příště", upcoming=("2026-12-25T16:00:00.000Z", "2027-01-01T16:00:00.000Z"), slug="pristi", el_id="x2"),
        _epic_el("Jen sleva", current=("2026-12-18T16:00:00.000Z", "2026-12-25T16:00:00.000Z"), pct=50, el_id="x3"),
        _epic_el("Bez promo", el_id="x4"),
    )
    games = parse_epic(data, now=NOW)
    assert [g.title for g in games] == ["Hra Teď", "Hra Příště"]
    now_game, next_game = games
    assert not now_game.upcoming and next_game.upcoming
    assert now_game.url == "https://store.epicgames.com/cs/p/hra-ted"
    assert now_game.image == "https://cdn.example/wide.jpg"
    assert now_game.worth == "499,00 Kč"
    assert now_game.ends_at == dt.datetime(2026, 12, 25, 16, 0, tzinfo=dt.timezone.utc)
    assert now_game.key == "epic:abc:20261225"


def test_epic_expired_offer_is_skipped():
    data = _epic(_epic_el("Stará", current=("2026-12-01T16:00:00.000Z", "2026-12-08T16:00:00.000Z")))
    assert parse_epic(data, now=NOW) == []


def test_epic_mystery_game_without_slug_links_to_free_page():
    el = _epic_el("Mystery Game", current=("2026-12-18T16:00:00.000Z", "2026-12-25T16:00:00.000Z"), slug=None)
    el["productSlug"] = "[]"
    el["urlSlug"] = "0123456789abcdef0123456789abcdef"
    games = parse_epic(_epic(el), now=NOW)
    assert games[0].url == "https://store.epicgames.com/cs/free-games"


@pytest.mark.parametrize("data", [None, {}, [], "html", {"data": None}, {"data": {"Catalog": {"searchStore": None}}},
                                  {"data": {"Catalog": {"searchStore": {"elements": [None, 5, {"title": "x"}]}}}}])
def test_epic_garbage_never_crashes(data):
    assert parse_epic(data, now=NOW) == []


# ── GamerPower ────────────────────────────────────────────────────────────────
GP_SAMPLE = [
    {
        "id": 3001, "title": "Super Hra (Steam) Giveaway", "worth": "$19.99", "status": "Active",
        "image": "https://www.gamerpower.com/offers/1b/img.jpg", "platforms": "PC, Steam",
        "end_date": "2026-12-28 23:59:00", "open_giveaway_url": "https://www.gamerpower.com/open/super-hra",
    },
    {
        "id": 3002, "title": "Epic hra Giveaway", "worth": "$9.99", "status": "Active",
        "platforms": "PC, Epic Games Store", "end_date": "N/A", "open_giveaway_url": "https://x",
    },
    {
        "id": 3003, "title": "Prošlá hra", "worth": "N/A", "status": "Active", "platforms": "PC, Steam",
        "end_date": "2026-12-01 00:00:00", "open_giveaway_url": "https://y",
    },
    {"id": 3004, "title": "Skončená", "status": "Expired", "platforms": "Steam"},
    "nesmysl",
]


def test_gamerpower_filters_and_cleans():
    games = parse_gamerpower(GP_SAMPLE, "steam", now=NOW)
    assert [g.title for g in games] == ["Super Hra"]
    g = games[0]
    assert g.source == "steam" and g.worth == "$19.99"
    assert g.url == "https://www.gamerpower.com/open/super-hra"
    assert g.key == "steam:3001:20261228"


def test_gamerpower_empty_response_is_dict():
    # když nic není, API vrací objekt místo seznamu
    data = {"status": 0, "status_message": "No active giveaways available at the moment, please try again later."}
    assert parse_gamerpower(data, "gog", now=NOW) == []


def test_gamerpower_without_end_date():
    data = [{"id": 1, "title": "Navždy (GOG)", "status": "Active", "platforms": "PC, GOG", "end_date": "N/A",
             "worth": "N/A", "gamerpower_url": "https://www.gamerpower.com/navzdy"}]
    g = parse_gamerpower(data, "gog", now=NOW)[0]
    assert g.title == "Navždy" and g.ends_at is None and g.worth is None
    assert g.url == "https://www.gamerpower.com/navzdy"


# ── PlayStation Plus ──────────────────────────────────────────────────────────
PS_FEED = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/" xmlns:content="http://purl.org/rss/1.0/modules/content/">
<channel>
  <title>PlayStation.Blog</title>
  <item>
    <title>PlayStation Plus Game Catalog for December: Something &amp; More</title>
    <link>https://blog.playstation.com/2026/12/10/catalog/</link>
    <pubDate>Wed, 10 Dec 2026 14:00:00 +0000</pubDate>
  </item>
  <item>
    <title>PlayStation Plus Monthly Games for December: Hra A, Hra B, Hra C</title>
    <link>https://blog.playstation.com/2026/11/26/ps-plus-monthly-games-december/</link>
    <pubDate>Wed, 26 Nov 2026 16:30:00 +0000</pubDate>
    <media:content url="https://blog.playstation.com/img/dec.jpg" medium="image"/>
  </item>
  <item>
    <title>PlayStation Plus Monthly Games for November</title>
    <link>https://blog.playstation.com/2026/10/29/november/</link>
    <pubDate>Wed, 29 Oct 2026 16:30:00 +0000</pubDate>
  </item>
</channel>
</rss>"""


def test_ps_feed_takes_newest_monthly_post():
    games = parse_ps_feed(PS_FEED, now=NOW)
    assert len(games) == 1
    g = games[0]
    assert g.title == "PlayStation Plus Monthly Games for December: Hra A, Hra B, Hra C"
    assert g.image == "https://blog.playstation.com/img/dec.jpg"
    assert g.id == "ps-plus-monthly-games-december"


def test_ps_feed_ignores_old_posts():
    later = NOW + dt.timedelta(days=60)
    assert parse_ps_feed(PS_FEED, now=later) == []


@pytest.mark.parametrize("raw", [b"", b"<html>blocked</html>", b"not xml at all <<<"])
def test_ps_feed_garbage(raw):
    assert parse_ps_feed(raw, now=NOW) == []


# ── yt-dlp: třídění chyb ──────────────────────────────────────────────────────
@pytest.mark.parametrize("msg, kind", [
    ("ERROR: [youtube] abc: Video unavailable", ErrorKind.VIDEO),
    ("ERROR: [youtube] abc: Private video. Sign in if you've been granted access", ErrorKind.VIDEO),
    ("ERROR: [youtube] abc: Sign in to confirm your age. This video may be inappropriate", ErrorKind.VIDEO),
    ("ERROR: [youtube] abc: Sign in to confirm you're not a bot. Use --cookies", ErrorKind.YOUTUBE),
    ("ERROR: unable to download video data: HTTP Error 403: Forbidden", ErrorKind.YOUTUBE),
    ("WARNING: [youtube] No supported JavaScript runtime could be found", ErrorKind.YOUTUBE),
    ("ERROR: [youtube] abc: Requested format is not available", ErrorKind.YOUTUBE),
    ("ERROR: [youtube] abc: The following content is not available on this app.", ErrorKind.YOUTUBE),
    ("<urlopen error [Errno -3] Temporary failure in name resolution>", ErrorKind.NETWORK),
    ("Read timed out.", ErrorKind.NETWORK),
    ("ffmpeg was not found", ErrorKind.SETUP),
    ("něco úplně jiného", ErrorKind.UNKNOWN),
])
def test_classify_error(msg, kind):
    assert classify_error(msg) == kind


def test_classify_exception_objects():
    assert classify_error(FileNotFoundError("ffmpeg")) == ErrorKind.SETUP
    assert classify_error(RuntimeError("HTTP Error 429: Too Many Requests")) == ErrorKind.YOUTUBE


def test_friendly_error_is_short_and_czech():
    assert friendly_error("Private video") == "video je soukromé"
    assert "YouTube" in friendly_error("Sign in to confirm you're not a bot")
    long = "x" * 500 + "\nstack trace"
    assert len(friendly_error(long)) <= 120


# ── yt-dlp: odkazy ────────────────────────────────────────────────────────────
@pytest.mark.parametrize("url, playlist", [
    ("https://www.youtube.com/playlist?list=PLabc123", True),
    ("https://www.youtube.com/watch?v=jNQXAC9IVRw&list=PLabc123&index=2", True),
    ("https://www.youtube.com/watch?v=jNQXAC9IVRw&list=RDjNQXAC9IVRw", False),  # nekonečný mix
    ("https://www.youtube.com/watch?v=jNQXAC9IVRw", False),
    ("https://youtu.be/jNQXAC9IVRw", False),
    ("lofi hip hop playlist", False),  # vyhledávání, ne odkaz
])
def test_is_playlist_url(url, playlist):
    assert is_playlist_url(url) is playlist


def test_is_url():
    assert is_url("  https://youtu.be/x ")
    assert not is_url("despacito")
