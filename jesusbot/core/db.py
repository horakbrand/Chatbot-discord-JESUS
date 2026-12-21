"""SQLite úložiště (náhrada za bot_data.json).

Proč SQLite:
- atomické transakce → při výpadku proudu na Pi se nic nepoškodí napůl,
- WAL + synchronous=NORMAL → malé zápisy místo přepisování celého JSONu (šetří SD kartu),
- data se dají číst/opravovat i ručně (`sqlite3 storage/jesusbot.db`).

Všechny operace běží v JEDNOM dedikovaném vlákně (sqlite spojení se nesdílí mezi vlákny),
takže event loop nikdy neblokují a zápisy jsou automaticky serializované.
"""

from __future__ import annotations

import asyncio
import datetime
import functools
import logging
import pathlib
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Iterable, List, Optional, Sequence, TypeVar

log = logging.getLogger("jesusbot.db")
T = TypeVar("T")

# ── Schéma ───────────────────────────────────────────────────────────────────
# Každá migrace je seznam SQL příkazů. NIKDY needituj starou migraci – přidej novou.
MIGRATIONS: dict = {
    1: [
        """CREATE TABLE IF NOT EXISTS meta (
            key   TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )""",
        """CREATE TABLE IF NOT EXISTS guild_settings (
            guild_id INTEGER NOT NULL,
            key      TEXT    NOT NULL,
            value    TEXT    NOT NULL,
            PRIMARY KEY (guild_id, key)
        )""",
        """CREATE TABLE IF NOT EXISTS user_settings (
            user_id INTEGER NOT NULL,
            key     TEXT    NOT NULL,
            value   TEXT    NOT NULL,
            PRIMARY KEY (user_id, key)
        )""",
        """CREATE TABLE IF NOT EXISTS users (
            user_id      INTEGER PRIMARY KEY,
            xp           INTEGER NOT NULL DEFAULT 0 CHECK (xp >= 0),
            streak_count INTEGER NOT NULL DEFAULT 0 CHECK (streak_count >= 0),
            streak_last  TEXT,
            streak_best  INTEGER NOT NULL DEFAULT 0,
            created_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""",
        """CREATE TABLE IF NOT EXISTS game_hours (
            user_id     INTEGER NOT NULL,
            game        TEXT    NOT NULL,
            hours       REAL    NOT NULL DEFAULT 0 CHECK (hours >= 0),
            last_played TEXT,
            PRIMARY KEY (user_id, game)
        )""",
        """CREATE TABLE IF NOT EXISTS weekly_hours (
            user_id INTEGER PRIMARY KEY,
            hours   REAL NOT NULL DEFAULT 0 CHECK (hours >= 0)
        )""",
        """CREATE TABLE IF NOT EXISTS counters (
            scope TEXT NOT NULL,
            key   TEXT NOT NULL,
            value REAL NOT NULL DEFAULT 0,
            PRIMARY KEY (scope, key)
        )""",
        """CREATE TABLE IF NOT EXISTS cooldowns (
            key   TEXT PRIMARY KEY,
            until REAL NOT NULL
        )""",
        """CREATE TABLE IF NOT EXISTS posted_items (
            guild_id  INTEGER NOT NULL,
            kind      TEXT    NOT NULL,
            item_key  TEXT    NOT NULL,
            posted_at TEXT    NOT NULL,
            PRIMARY KEY (guild_id, kind, item_key)
        )""",
        """CREATE TABLE IF NOT EXISTS daily_games (
            guild_id INTEGER NOT NULL,
            user_id  INTEGER NOT NULL,
            game     TEXT    NOT NULL,
            day      TEXT    NOT NULL,
            PRIMARY KEY (guild_id, user_id, game, day)
        )""",
        """CREATE TABLE IF NOT EXISTS prayer_requests (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id   INTEGER NOT NULL,
            channel_id INTEGER,
            message_id INTEGER,
            author_id  INTEGER NOT NULL,
            anonymous  INTEGER NOT NULL DEFAULT 0,
            text       TEXT    NOT NULL,
            created_at TEXT    NOT NULL,
            answered   INTEGER NOT NULL DEFAULT 0
        )""",
        """CREATE TABLE IF NOT EXISTS prayer_supporters (
            request_id INTEGER NOT NULL REFERENCES prayer_requests(id) ON DELETE CASCADE,
            user_id    INTEGER NOT NULL,
            PRIMARY KEY (request_id, user_id)
        )""",
        """CREATE TABLE IF NOT EXISTS music_resume (
            guild_id         INTEGER PRIMARY KEY,
            voice_channel_id INTEGER NOT NULL,
            text_channel_id  INTEGER,
            queue            TEXT    NOT NULL,
            saved_at         REAL    NOT NULL
        )""",
        "CREATE INDEX IF NOT EXISTS idx_game_hours_game ON game_hours(game)",
        "CREATE INDEX IF NOT EXISTS idx_daily_games_day ON daily_games(day)",
    ],
}
SCHEMA_VERSION = max(MIGRATIONS)


def _configure(conn: sqlite3.Connection) -> None:
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=10000")


def backup_to_file(conn: sqlite3.Connection, dest: pathlib.Path) -> pathlib.Path:
    """Konzistentní záloha (sqlite backup API – funguje i za běhu, i s WAL)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    target = sqlite3.connect(str(dest))
    try:
        conn.backup(target)
    finally:
        target.close()
    return dest


def make_backup(conn: sqlite3.Connection, backup_dir: pathlib.Path, reason: str, keep: int = 14) -> pathlib.Path:
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    safe_reason = "".join(c for c in reason if c.isalnum() or c in "-_")[:24] or "manual"
    dest = backup_to_file(conn, backup_dir / f"jesusbot-{stamp}-{safe_reason}.db")
    prune_backups(backup_dir, keep=keep)
    return dest


def prune_backups(backup_dir: pathlib.Path, keep: int = 14) -> None:
    """Smaže nejstarší zálohy nad limit. Zálohy z migrací ("pre-*") se nemažou nikdy."""
    files = sorted(
        (p for p in backup_dir.glob("jesusbot-*.db") if "-pre-" not in p.name),
        key=lambda p: p.stat().st_mtime,
    )
    for old in files[:-keep] if len(files) > keep else []:
        try:
            old.unlink()
        except OSError:
            pass


def migrate(conn: sqlite3.Connection, backup_dir: Optional[pathlib.Path] = None) -> int:
    """Aplikuje chybějící migrace. Před úpravou EXISTUJÍCÍ databáze udělá zálohu."""
    current = conn.execute("PRAGMA user_version").fetchone()[0]
    if current > SCHEMA_VERSION:
        raise RuntimeError(
            f"Databáze má schéma v{current}, ale tahle verze bota zná jen v{SCHEMA_VERSION}. "
            "Spouštíš starší verzi bota nad novějšími daty – aktualizuj bota (nebo obnov zálohu)."
        )
    if current == SCHEMA_VERSION:
        return current
    if current > 0 and backup_dir is not None:
        dest = make_backup(conn, backup_dir, f"pre-schema-v{current + 1}")
        log.info("Záloha před migrací schématu: %s", dest)
    for version in range(current + 1, SCHEMA_VERSION + 1):
        conn.execute("BEGIN IMMEDIATE")
        try:
            for stmt in MIGRATIONS[version]:
                conn.execute(stmt)
            conn.execute(f"PRAGMA user_version = {version}")
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
        log.info("Databáze migrována na schéma v%s", version)
    return SCHEMA_VERSION


def open_sync(path: pathlib.Path, backup_dir: Optional[pathlib.Path] = None) -> sqlite3.Connection:
    """Synchronní spojení pro CLI nástroje (export, záloha, selftest)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), isolation_level=None, timeout=10)
    _configure(conn)
    migrate(conn, backup_dir)
    return conn


class Database:
    """Asynchronní obal nad jedním sqlite spojením v dedikovaném vlákně."""

    def __init__(self, path: pathlib.Path, backup_dir: Optional[pathlib.Path] = None) -> None:
        self.path = path
        self.backup_dir = backup_dir
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="sqlite")
        self._conn: Optional[sqlite3.Connection] = None

    # ── interní ──
    async def _run(self, fn: Callable[..., T], *args: Any) -> T:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(self._executor, functools.partial(fn, *args))

    @property
    def conn(self) -> sqlite3.Connection:
        if self._conn is None:
            raise RuntimeError("Databáze není připojená")
        return self._conn

    def _open(self) -> None:
        self._conn = open_sync(self.path, self.backup_dir)

    # ── veřejné API ──
    async def connect(self) -> None:
        await self._run(self._open)
        log.info("Databáze připojena: %s (schéma v%s)", self.path, SCHEMA_VERSION)

    async def close(self) -> None:
        if self._conn is None:
            return

        def _close() -> None:
            assert self._conn is not None
            try:
                self._conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            finally:
                self._conn.close()
                self._conn = None

        await self._run(_close)
        self._executor.shutdown(wait=True)

    async def execute(self, sql: str, params: Sequence[Any] = ()) -> int:
        return await self._run(lambda: self.conn.execute(sql, params).rowcount)

    async def executemany(self, sql: str, rows: Iterable[Sequence[Any]]) -> None:
        rows = list(rows)
        if not rows:
            return

        def _do() -> None:
            c = self.conn
            c.execute("BEGIN IMMEDIATE")
            try:
                c.executemany(sql, rows)
                c.execute("COMMIT")
            except Exception:
                c.execute("ROLLBACK")
                raise

        await self._run(_do)

    async def fetchone(self, sql: str, params: Sequence[Any] = ()) -> Optional[sqlite3.Row]:
        return await self._run(lambda: self.conn.execute(sql, params).fetchone())

    async def fetchall(self, sql: str, params: Sequence[Any] = ()) -> List[sqlite3.Row]:
        return await self._run(lambda: self.conn.execute(sql, params).fetchall())

    async def fetchval(self, sql: str, params: Sequence[Any] = (), default: Any = None) -> Any:
        row = await self.fetchone(sql, params)
        return default if row is None or row[0] is None else row[0]

    async def transaction(self, fn: Callable[[sqlite3.Connection], T]) -> T:
        """Spustí fn(conn) v jedné transakci – buď projde celé, nebo nic."""

        def _do() -> T:
            c = self.conn
            c.execute("BEGIN IMMEDIATE")
            try:
                result = fn(c)
                c.execute("COMMIT")
                return result
            except Exception:
                c.execute("ROLLBACK")
                raise

        return await self._run(_do)

    async def run(self, fn: Callable[[sqlite3.Connection], T]) -> T:
        """Spustí fn(conn) v DB vlákně bez transakce (pro čtení/vlastní řízení)."""
        return await self._run(lambda: fn(self.conn))

    async def backup(self, reason: str = "manual", keep: int = 14) -> pathlib.Path:
        if self.backup_dir is None:
            raise RuntimeError("backup_dir není nastavený")
        return await self._run(make_backup, self.conn, self.backup_dir, reason, keep)

    # ── malé pomocníky ──
    async def meta_get(self, key: str, default: Optional[str] = None) -> Optional[str]:
        return await self.fetchval("SELECT value FROM meta WHERE key = ?", (key,), default)

    async def meta_set(self, key: str, value: str) -> None:
        await self.execute(
            "INSERT INTO meta(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )

    async def counter_add(self, scope: str, key: str, delta: float) -> None:
        await self.execute(
            "INSERT INTO counters(scope, key, value) VALUES(?, ?, ?) "
            "ON CONFLICT(scope, key) DO UPDATE SET value = value + excluded.value",
            (scope, key, delta),
        )

    async def counter_get(self, scope: str, key: str) -> float:
        return float(await self.fetchval("SELECT value FROM counters WHERE scope = ? AND key = ?", (scope, key), 0))

    async def cooldown_left(self, key: str, now: float) -> float:
        until = await self.fetchval("SELECT until FROM cooldowns WHERE key = ?", (key,), 0)
        return max(0.0, float(until) - now)

    async def cooldown_set(self, key: str, until: float) -> None:
        await self.execute(
            "INSERT INTO cooldowns(key, until) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET until = excluded.until",
            (key, until),
        )
