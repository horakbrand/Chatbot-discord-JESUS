from __future__ import annotations

import datetime as dt

import pytest

from jesusbot.core import calendar
from jesusbot.core.db import Database
from jesusbot.core.settings import Settings
from jesusbot.core.ui import plural, progress_bar
from jesusbot.core.xp import XPService, level_info, xp_for_level


@pytest.mark.parametrize(
    "year,expected",
    [(2024, dt.date(2024, 3, 31)), (2025, dt.date(2025, 4, 20)), (2026, dt.date(2026, 4, 5)), (2027, dt.date(2027, 3, 28))],
)
def test_easter(year, expected):
    assert calendar.easter(year) == expected


@pytest.mark.parametrize(
    "year,expected",
    [(2024, dt.date(2024, 12, 1)), (2025, dt.date(2025, 11, 30)), (2026, dt.date(2026, 11, 29)), (2027, dt.date(2027, 11, 28))],
)
def test_first_advent(year, expected):
    assert calendar.first_advent(year) == expected


def test_seasons():
    assert calendar.season_for(dt.date(2026, 12, 21)).key == "advent"
    assert calendar.season_for(dt.date(2026, 12, 25)).key == "christmas"
    assert calendar.season_for(dt.date(2027, 1, 3)).key == "christmas"
    assert calendar.season_for(dt.date(2026, 3, 1)).key == "lent"
    assert calendar.season_for(dt.date(2026, 4, 1)).key == "holyweek"
    assert calendar.season_for(dt.date(2026, 4, 5)).key == "easter"
    assert calendar.season_for(dt.date(2026, 8, 1)).key == "ordinary"


def test_feasts():
    assert calendar.feast_for(dt.date(2026, 4, 5)).name == "Velikonoční neděle"
    assert calendar.feast_for(dt.date(2026, 12, 24)) is not None
    assert calendar.feast_for(dt.date(2026, 9, 28)) is not None
    assert calendar.feast_for(dt.date(2026, 8, 12)) is None


def test_week_key_and_quiet_hours():
    assert calendar.week_key(dt.date(2026, 12, 21)) == "2026-W52"
    assert calendar.is_quiet_hours(dt.datetime(2026, 1, 1, 23, 0))
    assert calendar.is_quiet_hours(dt.datetime(2026, 1, 1, 7, 59))
    assert not calendar.is_quiet_hours(dt.datetime(2026, 1, 1, 8, 0))


def test_levels():
    assert level_info(0).level == 0
    assert level_info(xp_for_level(1) - 1).level == 0
    assert level_info(xp_for_level(1)).level == 1
    info = level_info(1530)
    assert info.floor <= 1530 < info.ceiling
    assert 0 <= info.progress < 1
    assert level_info(10**9).title  # vysoké XP nespadne a má titul
    assert level_info(-50).xp == 0


def test_ui_helpers():
    assert plural(1, "hra", "hry", "her") == "1 hra"
    assert plural(3, "hra", "hry", "her") == "3 hry"
    assert plural(5, "hra", "hry", "her") == "5 her"
    assert plural(0, "hra", "hry", "her") == "0 her"
    assert len(progress_bar(0.5, 10)) == 10


@pytest.fixture
async def database(tmp_path):
    d = Database(tmp_path / "t.db", tmp_path / "bk")
    await d.connect()
    yield d
    await d.close()


async def test_xp_service_cooldowns_are_per_reason(database):
    xp = XPService(database)
    awarded, _ = await xp.add(1, "music", guild_id=10)
    assert awarded > 0
    again, _ = await xp.add(1, "music", guild_id=10)
    assert again == 0  # cooldown hudby
    quiz, _ = await xp.add(1, "game", amount=10, guild_id=10)
    assert quiz == 10  # jiný druh aktivity → cooldown hudby ho neblokuje (bug #5 z v2)
    assert await xp.get(1) == awarded + 10
    assert await database.counter_get("guild:10", "xp_total") == awarded + 10


async def test_xp_levelup_is_reported(database):
    xp = XPService(database)
    _, lvl = await xp.add(2, "game", amount=xp_for_level(1))
    assert lvl is not None and lvl.level == 1
    _, lvl = await xp.add(2, "game", amount=1)
    assert lvl is None


async def test_settings_roundtrip(database):
    s = Settings(database)
    await s.load()
    assert s.guild(1, "tone") == "drsny"  # výchozí = chování v2
    await s.set_guild(1, "tone", "cisty")
    await s.set_guild(1, "channel.blessing", 1234)
    s2 = Settings(database)
    await s2.load()
    assert s2.guild(1, "tone") == "cisty"
    assert s2.channel_id(1, "blessing") == 1234
    await s2.set_guild(1, "tone", None)
    assert s2.guild(1, "tone") == "drsny"
