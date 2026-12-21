"""Novinky: obsah, výběr neoznámených a rozeslání – bez připojení k Discordu."""

from __future__ import annotations

import datetime as dt
import json
from types import SimpleNamespace

import pytest

from jesusbot.cogs import news as news_cog
from jesusbot.cogs.news import news_view
from jesusbot.news import NEWS, Release, unannounced

from .test_bot import bot  # noqa: F401  (fixture s plně načteným botem)
from .test_setup_panel import _assert_fits, fake_guild

A = Release("a", "První", ("jedna",))
B = Release("b", "Druhá", ("dvě",))
C = Release("c", "Třetí", ("tři",))


# ── obsah ────────────────────────────────────────────────────────────────────
def test_news_content_is_valid():
    assert NEWS, "aspoň jedna novinka"
    ids = [r.id for r in NEWS]
    assert len(ids) == len(set(ids)), "id novinek se nesmí opakovat"
    for r in NEWS:
        assert r.id.strip() and r.title.strip() and r.changes, r.id
        assert len(r.title) <= 100, r.id
        assert all(c.strip() and len(c) <= 400 for c in r.changes), r.id
        text = json.dumps(news_view(r, dt.date(2026, 12, 22)).to_components(), ensure_ascii=False)
        assert "<@" not in text and "@everyone" not in text and "@here" not in text, r.id  # nikoho neoznačí
        _assert_fits(news_view(r, dt.date(2026, 12, 22)))


@pytest.mark.parametrize("last,expected", [
    (None, [C]),  # poprvé jen nejnovější
    ("zmizela", [C]),
    ("c", []),
    ("b", [C]),
    ("a", [B, C]),  # od nejstarší
])
def test_unannounced(last, expected):
    assert unannounced([C, B, A], last) == expected


# ── rozeslání ────────────────────────────────────────────────────────────────
class FakeChannel:
    id = 555
    mention = "<#555>"

    def __init__(self):
        self.sent = []

    async def send(self, **kw):
        self.sent.append(kw)


def _guild():
    g = fake_guild()
    g.name = "Farnost"
    return g


def _setup(bot, monkeypatch):  # noqa: F811
    cog = bot.get_cog("News")
    channel = FakeChannel()
    monkeypatch.setattr(cog, "channel", lambda guild: channel)
    return cog, channel


def _titles(channel):
    return [json.dumps(kw["view"].to_components(), ensure_ascii=False).split("📣 ")[1].split("\\n")[0] for kw in channel.sent]


async def test_announce_once_per_server(bot, monkeypatch):  # noqa: F811
    cog, channel = _setup(bot, monkeypatch)
    guild = _guild()
    cog.news = [B, A]
    assert await cog.announce(guild) == 1 and _titles(channel) == ["Druhá"]  # poprvé jen nejnovější
    assert await cog.announce(guild) == 0  # restart / další kontrola nic nezopakuje
    assert channel.sent[0]["allowed_mentions"].users is False or channel.sent[0]["allowed_mentions"].users == []

    cog.news = [C, B, A]  # nová verze
    assert await cog.announce(guild) == 1 and _titles(channel)[-1] == "Třetí"
    other = SimpleNamespace(id=1, name="Jiný server")
    assert await cog.announce(other) == 1  # každý server zvlášť


async def test_no_channel_no_news(bot):  # noqa: F811
    cog = bot.get_cog("News")
    assert cog.channel(fake_guild()) is None
    assert await cog.announce(fake_guild()) == 0
    assert await cog.send_latest(fake_guild()) is None


async def test_send_latest_marks_as_announced(bot, monkeypatch):  # noqa: F811
    cog, channel = _setup(bot, monkeypatch)
    guild = _guild()
    cog.news = [B, A]
    assert await cog.send_latest(guild) is channel
    assert await cog.announce(guild) == 0  # po nasazení už ji nepošle znovu


async def test_quiet_hours_wait_until_morning(bot, monkeypatch):  # noqa: F811
    cog, channel = _setup(bot, monkeypatch)
    monkeypatch.setattr(type(bot), "guilds", property(lambda self: [_guild()]))
    monkeypatch.setattr(news_cog.calendar, "is_quiet_hours", lambda: True)
    await cog.check()
    assert channel.sent == []
    monkeypatch.setattr(news_cog.calendar, "is_quiet_hours", lambda: False)
    await cog.check()
    assert len(channel.sent) == 1
