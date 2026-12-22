"""Migrace dat z v2 – nejdůležitější testy celého projektu: data se nesmí rozbít."""

from __future__ import annotations

import hashlib
import json
import sqlite3

import pytest

from jesusbot.core import db as dbmod
from jesusbot.core import legacy

from .conftest import LEGACY_SAMPLE


def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_import_preserves_everything(conn, legacy_file, tmp_path):
    before = _sha(legacy_file)
    report = legacy.ensure_imported(conn, legacy_file, tmp_path / "storage" / "backups")
    assert report is not None

    # originál zůstal beze změny a existuje jeho kopie
    assert _sha(legacy_file) == before
    copies = list((tmp_path / "storage" / "backups" / "legacy").glob("bot_data.pre-v3-*.json"))
    assert len(copies) == 1 and _sha(copies[0]) == before

    xp = {r["user_id"]: r["xp"] for r in conn.execute("SELECT user_id, xp FROM users")}
    assert xp[111111111111111111] == 1530
    assert xp[222222222222222222] == 40
    assert xp[444444444444444444] == 0  # záporné XP → 0, ne pád
    assert 555555555555555555 not in xp  # rozbitý záznam přeskočen

    row = conn.execute("SELECT streak_count, streak_last, streak_best FROM users WHERE user_id = 111111111111111111").fetchone()
    assert tuple(row) == (12, "2026-12-20", 12)

    hours = {(r[0], r[1]): r[2] for r in conn.execute("SELECT user_id, game, hours FROM game_hours")}
    assert hours[(111111111111111111, "Counter-Strike 2")] == pytest.approx(120.5)
    assert hours[(111111111111111111, "Minecraft")] == pytest.approx(3.25)
    assert hours[(222222222222222222, "Valheim")] == pytest.approx(10)
    assert (111111111111111111, "Vadná hra") not in hours
    assert len(hours) == 3

    weekly = {r[0]: r[1] for r in conn.execute("SELECT user_id, hours FROM weekly_hours")}
    assert weekly == {111111111111111111: 12.5, 222222222222222222: 4.0}

    counters = {r[0]: r[1] for r in conn.execute("SELECT key, value FROM counters WHERE scope = 'global'")}
    assert counters["songs_total"] == 812
    assert counters["hours_total"] == pytest.approx(980.75)
    assert counters["weekly_xp"] == 230

    gs = {(r[0], r[1]): json.loads(r[2]) for r in conn.execute("SELECT guild_id, key, value FROM guild_settings")}
    assert gs[(987654321098765432, "channel.blessing")] == 123456789012345678
    assert (987654321098765432, "channel.freegames") not in gs
    assert gs[(876543210987654321, "channel.freegames")] == 234567890123456789
    assert gs[(987654321098765432, "legacy")] is True

    assert report.xp_sum == 1570
    assert len(report.skipped) >= 4


def test_import_runs_only_once(conn, legacy_file, tmp_path):
    backups = tmp_path / "storage" / "backups"
    assert legacy.ensure_imported(conn, legacy_file, backups) is not None
    conn.execute("UPDATE users SET xp = xp + 100 WHERE user_id = 111111111111111111")
    # druhý start: JSON se už nečte a nic se nepřepíše
    assert legacy.ensure_imported(conn, legacy_file, backups) is None
    assert conn.execute("SELECT xp FROM users WHERE user_id = 111111111111111111").fetchone()[0] == 1630
    with pytest.raises(legacy.LegacyImportError):
        legacy.import_into(conn, LEGACY_SAMPLE)


def test_import_refuses_non_empty_db(conn):
    conn.execute("INSERT INTO users(user_id, xp) VALUES(1, 5)")
    with pytest.raises(legacy.LegacyImportError):
        legacy.import_into(conn, LEGACY_SAMPLE)
    # nic se nezapsalo, ani značka importu
    assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM meta WHERE key = ?", (legacy.META_KEY,)).fetchone()[0] == 0


def test_corrupt_main_file_falls_back_to_v2_backup(conn, legacy_file, tmp_path):
    backup = legacy.backup_candidate(legacy_file)
    backup.write_text(legacy_file.read_text(encoding="utf-8"), encoding="utf-8")
    legacy_file.write_text('{"user_xp": {', encoding="utf-8")  # useknutý JSON
    report = legacy.ensure_imported(conn, legacy_file, tmp_path / "storage" / "backups")
    assert report is not None and report.source.endswith("bot_data_backup.json")
    assert conn.execute("SELECT xp FROM users WHERE user_id = 111111111111111111").fetchone()[0] == 1530


def test_both_files_corrupt_fails_loudly(conn, tmp_path):
    p = tmp_path / "bot_data.json"
    p.write_text("{", encoding="utf-8")
    legacy.backup_candidate(p).write_text("nope", encoding="utf-8")
    with pytest.raises(legacy.LegacyImportError):
        legacy.ensure_imported(conn, p, tmp_path / "storage" / "backups")
    # bez značky – po opravě souboru se import zkusí znovu
    assert conn.execute("SELECT COUNT(*) FROM meta WHERE key = ?", (legacy.META_KEY,)).fetchone()[0] == 0


def test_no_legacy_file_marks_fresh_install(conn, tmp_path):
    assert legacy.ensure_imported(conn, tmp_path / "neexistuje.json", tmp_path / "b") is None
    assert conn.execute("SELECT COUNT(*) FROM meta WHERE key = ?", (legacy.META_KEY,)).fetchone()[0] == 1


def test_failed_verification_rolls_back(conn, monkeypatch):
    real_parse = legacy.parse_legacy

    def broken_parse(data):
        p = real_parse(data)
        p.xp[999] = 10  # očekávaný součet nebude sedět s tím, co se zapíše
        p.streaks.pop(999, None)
        return p

    # simulace chyby: zápis do DB vynechá jednoho uživatele
    monkeypatch.setattr(legacy, "parse_legacy", broken_parse)
    orig_execute = conn.execute

    class Wrapped:
        def __init__(self, c):
            self._c = c

        def execute(self, sql, params=()):
            if sql.startswith("INSERT INTO users") and params and params[0] == 999:
                return None
            return self._c.execute(sql, params)

    with pytest.raises(legacy.LegacyImportError):
        legacy.import_into(Wrapped(conn), LEGACY_SAMPLE)
    assert orig_execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
    assert orig_execute("SELECT COUNT(*) FROM game_hours").fetchone()[0] == 0


def test_export_roundtrip(conn, legacy_file, tmp_path):
    legacy.ensure_imported(conn, legacy_file, tmp_path / "storage" / "backups")
    out = legacy.export_v2(conn)
    assert out["user_xp"]["111111111111111111"]["xp"] == 1530
    assert out["verse_streak"]["111111111111111111"] == {"count": 12, "last_date": "2026-12-20"}
    assert out["game_activity"]["111111111111111111"]["games"]["Counter-Strike 2"] == pytest.approx(120.5)
    assert out["stats"]["songs_played_total"] == 812
    assert out["987654321098765432"]["config"]["blessing_channel"] == 123456789012345678

    # export lze znovu naimportovat do čisté DB se stejným výsledkem
    conn2 = dbmod.open_sync(tmp_path / "second.db")
    try:
        legacy.import_into(conn2, out)
        a = conn.execute("SELECT user_id, xp, streak_count FROM users ORDER BY user_id").fetchall()
        b = conn2.execute("SELECT user_id, xp, streak_count FROM users ORDER BY user_id").fetchall()
        assert [tuple(r) for r in a] == [tuple(r) for r in b]
    finally:
        conn2.close()


def test_schema_newer_than_code_is_refused(tmp_path):
    path = tmp_path / "x.db"
    c = sqlite3.connect(str(path))
    c.execute(f"PRAGMA user_version = {dbmod.SCHEMA_VERSION + 1}")
    c.close()
    with pytest.raises(RuntimeError):
        dbmod.open_sync(path)


def test_backups_keep_pre_migration_files(conn, tmp_path):
    bdir = tmp_path / "bk"
    for i in range(5):
        dbmod.make_backup(conn, bdir, f"daily{i}", keep=2)
    dbmod.make_backup(conn, bdir, "pre-schema-v2", keep=2)
    names = sorted(p.name for p in bdir.glob("*.db"))
    assert any("-pre-" in n for n in names)
    assert len([n for n in names if "-pre-" not in n]) <= 2
