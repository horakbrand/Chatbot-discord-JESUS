from __future__ import annotations

import json
import pathlib

import pytest

from jesusbot.core import db as dbmod

# Data ve formátu bot_data.json z v2.8.3 – včetně vadných položek, které v2 občas zapsala.
LEGACY_SAMPLE = {
    "verse_streak": {
        "111111111111111111": {"count": 12, "last_date": "2026-12-20"},
        "222222222222222222": {"count": 3, "last_date": "2026-11-01"},
        "333333333333333333": {"count": "abc", "last_date": "2026-12-01"},  # vadné
    },
    "game_activity": {
        "111111111111111111": {
            "games": {"Counter-Strike 2": 120.5, "Minecraft": 3.25, "Vadná hra": "NaN?"},
            "last_update": "2026-12-20T21:15:00.123456",
        },
        "222222222222222222": {"games": {"Valheim": 10}, "last_update": "2026-12-19T10:00:00"},
        "not-a-user": {"games": {"X": 1}},  # vadné ID
    },
    "user_xp": {
        "111111111111111111": {"xp": 1530, "level": "🟩 Věřící"},
        "222222222222222222": {"xp": 40, "level": "🌱 Nováček"},
        "444444444444444444": {"xp": -5, "level": "?"},  # záporné → 0
        "555555555555555555": "rozbité",  # vadné
    },
    "stats": {
        "songs_played_total": 812,
        "xp_total": 15000,
        "game_hours_total": 980.75,
        "weekly_songs_played": 14,
        "weekly_xp_gained": 230,
        "weekly_game_hours": 31.5,
        "last_weekly_reset": "2026-12-14T19:00:00",
    },
    "weekly_user_hours": {"111111111111111111": 12.5, "222222222222222222": 4},
    "987654321098765432": {"config": {"blessing_channel": 123456789012345678, "freegames_channel": None}},
    "876543210987654321": {"config": {"blessing_channel": None, "freegames_channel": 234567890123456789}},
}


@pytest.fixture
def legacy_file(tmp_path: pathlib.Path) -> pathlib.Path:
    p = tmp_path / "bot_data.json"
    p.write_text(json.dumps(LEGACY_SAMPLE, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


@pytest.fixture
def conn(tmp_path: pathlib.Path):
    c = dbmod.open_sync(tmp_path / "storage" / "jesusbot.db", tmp_path / "storage" / "backups")
    yield c
    c.close()
