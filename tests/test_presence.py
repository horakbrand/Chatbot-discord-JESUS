"""Hry a Medal: „X with Medal“ je pořád hra X (žádné druhé požehnání, hodiny dohromady)."""

from __future__ import annotations

from types import SimpleNamespace

import discord
import pytest

from jesusbot.cogs.presence import clean_game_name, merge_medal_names, playing_activity, same_game

from .test_bot import bot  # noqa: F401  (fixture s plně načteným botem)


def _member(*names: str, kind=discord.ActivityType.playing) -> SimpleNamespace:
    return SimpleNamespace(activities=[SimpleNamespace(type=kind, name=n) for n in names])


@pytest.mark.parametrize("raw,expected", [
    ("Left 4 Dead 2", "Left 4 Dead 2"),
    ("Left 4 Dead 2 with Medal", "Left 4 Dead 2"),
    ("Roblox with Medal", "Roblox"),
    ("Mewgenics  WITH medal.tv ", "Mewgenics"),
    ("Medal", None),  # samotný nahrávač není hra
    ("Medal.tv", None),
    ("Medal of Honor", "Medal of Honor"),  # hra s „Medal“ v názvu zůstane
])
def test_clean_game_name(raw, expected):
    assert clean_game_name(raw) == expected


def test_playing_activity_prefers_discord_detection():
    assert playing_activity(_member("Left 4 Dead 2 with Medal", "Left 4 Dead 2")) == "Left 4 Dead 2"
    assert playing_activity(_member("ROBLOX", "Roblox with Medal")) == "ROBLOX"
    assert playing_activity(_member("Roblox with Medal")) == "Roblox"
    assert playing_activity(_member("Medal")) is None
    assert playing_activity(_member("Spotify", kind=discord.ActivityType.listening)) is None


def test_medal_switch_is_not_a_new_game():
    before = playing_activity(_member("Left 4 Dead 2"))
    after = playing_activity(_member("Left 4 Dead 2 with Medal"))
    assert same_game(before, after)
    assert same_game("ROBLOX", playing_activity(_member("Roblox with Medal")))
    assert not same_game("Left 4 Dead 2", "Warframe")
    assert not same_game(None, "Warframe")


def test_merge_medal_names(conn):
    conn.executemany(
        "INSERT INTO game_hours(user_id, game, hours, last_played) VALUES(?,?,?,?)",
        [
            (1, "Left 4 Dead 2", 2.0, "2026-12-20T10:00:00"),
            (1, "Left 4 Dead 2 with Medal", 1.5, "2026-12-22T11:20:00"),
            (1, "ROBLOX", 3.0, "2026-12-22T09:02:00"),
            (1, "Roblox with Medal", 0.5, "2026-12-21T10:00:00"),
            (2, "Mewgenics with Medal", 1.0, "2026-12-22T10:02:00"),
            (2, "Medal of Honor", 4.0, None),
        ],
    )
    conn.executemany(
        "INSERT INTO daily_games(guild_id, user_id, game, day) VALUES(?,?,?,?)",
        [(9, 1, "Left 4 Dead 2", "2026-12-22"), (9, 1, "Left 4 Dead 2 with Medal", "2026-12-22"),
         (9, 2, "Mewgenics with Medal", "2026-12-22")],
    )
    conn.execute("BEGIN")
    assert merge_medal_names(conn) == 5
    conn.execute("COMMIT")
    hours = {(r[0], r[1]): (r[2], r[3]) for r in conn.execute("SELECT user_id, game, hours, last_played FROM game_hours")}
    assert hours == {
        (1, "Left 4 Dead 2"): (3.5, "2026-12-22T11:20:00"),  # sečtené, poslední hraní novější
        (1, "ROBLOX"): (3.5, "2026-12-22T09:02:00"),  # přičtené k existujícímu názvu
        (2, "Mewgenics"): (1.0, "2026-12-22T10:02:00"),
        (2, "Medal of Honor"): (4.0, None),
    }
    daily = sorted(tuple(r) for r in conn.execute("SELECT user_id, game FROM daily_games"))
    assert daily == [(1, "Left 4 Dead 2"), (2, "Mewgenics")]


async def test_startup_merge_makes_backup(bot):  # noqa: F811
    await bot.db.execute(
        "INSERT INTO game_hours(user_id, game, hours, last_played) VALUES(?,?,?,?)", (5, "Warframe with Medal", 2.0, None),
    )
    await bot.get_cog("Presence")._merge_medal()
    assert await bot.db.fetchval("SELECT hours FROM game_hours WHERE user_id = 5 AND game = 'Warframe'") == 2.0
    assert list(bot.db.backup_dir.glob("*-pre-medal.db"))
    # podruhé už není co slučovat → žádná další záloha
    await bot.get_cog("Presence")._merge_medal()
    assert len(list(bot.db.backup_dir.glob("*-pre-medal.db"))) == 1
