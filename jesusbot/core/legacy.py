"""Bezpečný převod dat z v2 (bot_data.json) do SQLite – a zpět.

Zásady (aby se data NIKDY nerozbila):
1. Původní bot_data.json se nikdy nepřepisuje ani nemaže. Před importem se navíc
   zkopíruje do storage/backups/legacy/ s časovou značkou.
2. Import běží v JEDNÉ transakci. Na konci se porovnají počty a součty (XP, hodiny,
   streaky) s původním souborem – když nesedí, celá transakce se vrátí a bot nenastartuje
   s polovičními daty.
3. Import proběhne jen jednou (značka v tabulce meta). Další starty už JSON nečtou.
4. Export zpět do formátu v2 (`python -m jesusbot.tools.legacy export`) umožní kdykoli
   vrátit se na v2.8.x bez ztráty toho, co se mezitím nasbíralo ve v3.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import logging
import math
import pathlib
import shutil
import sqlite3
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Tuple

log = logging.getLogger("jesusbot.legacy")

META_KEY = "legacy_import"
BACKUP_SUFFIX = "_backup"


class LegacyImportError(RuntimeError):
    pass


@dataclass
class ImportReport:
    source: str = ""
    sha256: str = ""
    imported_at: str = ""
    users_xp: int = 0
    xp_sum: int = 0
    streaks: int = 0
    streak_sum: int = 0
    game_rows: int = 0
    hours_sum: float = 0.0
    weekly_rows: int = 0
    guilds: int = 0
    counters: int = 0
    skipped: List[str] = field(default_factory=list)

    def summary(self) -> str:
        return (
            f"{self.users_xp} uživatelů s XP (součet {self.xp_sum}), {self.streaks} streaků, "
            f"{self.game_rows} záznamů her ({self.hours_sum:.1f} h), {self.weekly_rows} týdenních, "
            f"{self.guilds} serverů s nastavením, {self.counters} statistik"
            + (f", přeskočeno {len(self.skipped)} vadných položek" if self.skipped else "")
        )


# ── čtení ────────────────────────────────────────────────────────────────────
def _sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def backup_candidate(path: pathlib.Path) -> pathlib.Path:
    """v2 si zálohu ukládala jako bot_data_backup.json vedle hlavního souboru."""
    return path.with_name(path.stem + BACKUP_SUFFIX + path.suffix)


def read_legacy(path: pathlib.Path) -> Tuple[Optional[dict], Optional[pathlib.Path]]:
    """Vrátí (data, použitý soubor). Když je hlavní soubor poškozený, zkusí v2 zálohu."""
    candidates = [p for p in (path, backup_candidate(path)) if p.exists()]
    if not candidates:
        return None, None
    errors = []
    for p in candidates:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("kořen JSONu není objekt")
            if p != path:
                log.warning("bot_data.json je poškozený – importuji ze zálohy %s", p.name)
            return data, p
        except Exception as e:  # noqa: BLE001 - chceme zachytit cokoli
            errors.append(f"{p.name}: {e}")
    raise LegacyImportError("Nepodařilo se přečíst stará data: " + "; ".join(errors))


# ── sanitizace ───────────────────────────────────────────────────────────────
def _uid(raw: Any) -> Optional[int]:
    s = str(raw).strip()
    return int(s) if s.isdigit() else None


def _nonneg_int(raw: Any) -> Optional[int]:
    try:
        v = float(raw)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(v):
        return None
    return max(0, int(v))


def _nonneg_float(raw: Any) -> Optional[float]:
    try:
        v = float(raw)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(v) or v < 0:
        return None
    return v


def _date(raw: Any) -> Optional[str]:
    if not raw:
        return None
    try:
        return datetime.date.fromisoformat(str(raw)[:10]).isoformat()
    except ValueError:
        return None


@dataclass
class _Parsed:
    xp: Dict[int, int] = field(default_factory=dict)
    streaks: Dict[int, Tuple[int, Optional[str]]] = field(default_factory=dict)
    games: Dict[Tuple[int, str], Tuple[float, Optional[str]]] = field(default_factory=dict)
    weekly: Dict[int, float] = field(default_factory=dict)
    guild_channels: Dict[int, Dict[str, int]] = field(default_factory=dict)
    guild_ids: List[int] = field(default_factory=list)
    counters: Dict[str, float] = field(default_factory=dict)
    last_weekly_reset: Optional[str] = None
    skipped: List[str] = field(default_factory=list)


_STAT_MAP = {
    "songs_played_total": "songs_total",
    "xp_total": "xp_total",
    "game_hours_total": "hours_total",
    "weekly_songs_played": "weekly_songs",
    "weekly_xp_gained": "weekly_xp",
    "weekly_game_hours": "weekly_hours",
}


def parse_legacy(data: dict) -> _Parsed:
    p = _Parsed()

    for raw_uid, entry in (data.get("user_xp") or {}).items():
        uid = _uid(raw_uid)
        xp = _nonneg_int((entry or {}).get("xp", 0)) if isinstance(entry, dict) else None
        if uid is None or xp is None:
            p.skipped.append(f"user_xp[{raw_uid}]")
            continue
        p.xp[uid] = xp

    for raw_uid, entry in (data.get("verse_streak") or {}).items():
        uid = _uid(raw_uid)
        if uid is None or not isinstance(entry, dict):
            p.skipped.append(f"verse_streak[{raw_uid}]")
            continue
        count = _nonneg_int(entry.get("count", 0))
        if count is None:
            p.skipped.append(f"verse_streak[{raw_uid}].count")
            continue
        p.streaks[uid] = (count, _date(entry.get("last_date")))

    for raw_uid, entry in (data.get("game_activity") or {}).items():
        uid = _uid(raw_uid)
        games = entry.get("games") if isinstance(entry, dict) else None
        if uid is None or not isinstance(games, dict):
            p.skipped.append(f"game_activity[{raw_uid}]")
            continue
        last = None
        if isinstance(entry.get("last_update"), str):
            last = entry["last_update"][:19]
        for game, hours in games.items():
            h = _nonneg_float(hours)
            name = str(game).strip()[:200]
            if h is None or not name:
                p.skipped.append(f"game_activity[{raw_uid}][{game}]")
                continue
            key = (uid, name)
            prev = p.games.get(key, (0.0, None))[0]
            p.games[key] = (prev + h, last)

    for raw_uid, hours in (data.get("weekly_user_hours") or {}).items():
        uid = _uid(raw_uid)
        h = _nonneg_float(hours)
        if uid is None or h is None:
            p.skipped.append(f"weekly_user_hours[{raw_uid}]")
            continue
        p.weekly[uid] = h

    stats = data.get("stats") or {}
    if isinstance(stats, dict):
        for old, new in _STAT_MAP.items():
            if old in stats:
                v = _nonneg_float(stats.get(old))
                if v is None:
                    p.skipped.append(f"stats.{old}")
                    continue
                p.counters[new] = v
        if isinstance(stats.get("last_weekly_reset"), str):
            p.last_weekly_reset = stats["last_weekly_reset"]

    # Per-guild konfigurace: v2 je ukládala jako klíče = ID serveru na nejvyšší úrovni.
    for key, value in data.items():
        gid = _uid(key)
        if gid is None or not isinstance(value, dict):
            continue
        p.guild_ids.append(gid)
        cfg = value.get("config") or {}
        if not isinstance(cfg, dict):
            continue
        chans = {}
        for kind in ("blessing", "freegames"):
            cid = _uid(cfg.get(f"{kind}_channel")) if cfg.get(f"{kind}_channel") else None
            if cid:
                chans[kind] = cid
        p.guild_channels[gid] = chans
    return p


# ── import ───────────────────────────────────────────────────────────────────
def import_into(conn: sqlite3.Connection, data: dict, source: str = "", sha: str = "") -> ImportReport:
    """Importuje data v2 do (prázdné) databáze v jedné transakci a ověří výsledek."""
    if conn.execute("SELECT 1 FROM meta WHERE key = ?", (META_KEY,)).fetchone():
        raise LegacyImportError("Stará data už byla importována (značka v meta).")

    parsed = parse_legacy(data)
    report = ImportReport(
        source=source,
        sha256=sha,
        imported_at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        skipped=parsed.skipped,
    )

    conn.execute("BEGIN IMMEDIATE")
    try:
        existing = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if existing:
            raise LegacyImportError(
                f"Databáze už obsahuje {existing} uživatelů – import by data míchal. "
                "Import starých dat je možný jen do prázdné databáze."
            )

        all_users = set(parsed.xp) | set(parsed.streaks)
        for uid in all_users:
            count, last = parsed.streaks.get(uid, (0, None))
            conn.execute(
                "INSERT INTO users(user_id, xp, streak_count, streak_last, streak_best) VALUES(?,?,?,?,?)",
                (uid, parsed.xp.get(uid, 0), count, last, count),
            )
        for (uid, game), (hours, last) in parsed.games.items():
            conn.execute(
                "INSERT INTO game_hours(user_id, game, hours, last_played) VALUES(?,?,?,?)",
                (uid, game, hours, last),
            )
        for uid, hours in parsed.weekly.items():
            conn.execute("INSERT INTO weekly_hours(user_id, hours) VALUES(?,?)", (uid, hours))
        for key, value in parsed.counters.items():
            conn.execute("INSERT INTO counters(scope, key, value) VALUES('global', ?, ?)", (key, value))
        for gid in parsed.guild_ids:
            conn.execute(
                "INSERT OR REPLACE INTO guild_settings(guild_id, key, value) VALUES(?, 'legacy', 'true')", (gid,)
            )
            for kind, cid in parsed.guild_channels.get(gid, {}).items():
                conn.execute(
                    "INSERT OR REPLACE INTO guild_settings(guild_id, key, value) VALUES(?, ?, ?)",
                    (gid, f"channel.{kind}", json.dumps(cid)),
                )
        if parsed.last_weekly_reset:
            conn.execute(
                "INSERT OR REPLACE INTO meta(key, value) VALUES('weekly_last_reset_legacy', ?)",
                (parsed.last_weekly_reset,),
            )

        # ── ověření: co je v DB musí přesně odpovídat tomu, co bylo v JSONu ──
        db_xp_sum = conn.execute("SELECT COALESCE(SUM(xp),0) FROM users").fetchone()[0]
        db_streak_sum = conn.execute("SELECT COALESCE(SUM(streak_count),0) FROM users").fetchone()[0]
        db_game_rows = conn.execute("SELECT COUNT(*) FROM game_hours").fetchone()[0]
        db_hours = conn.execute("SELECT COALESCE(SUM(hours),0) FROM game_hours").fetchone()[0]
        exp_xp = sum(parsed.xp.values())
        exp_streak = sum(c for c, _ in parsed.streaks.values())
        exp_hours = sum(h for h, _ in parsed.games.values())
        if (
            db_xp_sum != exp_xp
            or db_streak_sum != exp_streak
            or db_game_rows != len(parsed.games)
            or abs(db_hours - exp_hours) > 1e-6
        ):
            raise LegacyImportError(
                f"Kontrola importu nesedí (XP {db_xp_sum}/{exp_xp}, streak {db_streak_sum}/{exp_streak}, "
                f"hry {db_game_rows}/{len(parsed.games)}, hodiny {db_hours:.3f}/{exp_hours:.3f})"
            )

        report.users_xp = len(parsed.xp)
        report.xp_sum = int(exp_xp)
        report.streaks = len(parsed.streaks)
        report.streak_sum = int(exp_streak)
        report.game_rows = len(parsed.games)
        report.hours_sum = round(exp_hours, 3)
        report.weekly_rows = len(parsed.weekly)
        report.guilds = len(parsed.guild_ids)
        report.counters = len(parsed.counters)

        conn.execute(
            "INSERT INTO meta(key, value) VALUES(?, ?)", (META_KEY, json.dumps(asdict(report), ensure_ascii=False))
        )
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    return report


def mark_nothing_to_import(conn: sqlite3.Connection) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO meta(key, value) VALUES(?, ?)",
        (META_KEY, json.dumps({"source": None, "note": "žádná stará data k importu"})),
    )


def ensure_imported(conn: sqlite3.Connection, legacy_path: pathlib.Path, backup_dir: pathlib.Path) -> Optional[ImportReport]:
    """Zavolá se při každém startu – import proběhne jen poprvé. Synchronní (DB vlákno)."""
    if conn.execute("SELECT 1 FROM meta WHERE key = ?", (META_KEY,)).fetchone():
        return None

    data, used = read_legacy(legacy_path)
    if data is None or used is None:
        mark_nothing_to_import(conn)
        log.info("Žádný bot_data.json k importu – začínám s čistou databází.")
        return None

    # 1) Kopie originálů (originál zůstává na místě beze změny)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    legacy_backup_dir = backup_dir / "legacy"
    legacy_backup_dir.mkdir(parents=True, exist_ok=True)
    for src in (legacy_path, backup_candidate(legacy_path)):
        if src.exists():
            shutil.copy2(src, legacy_backup_dir / f"{src.stem}.pre-v3-{stamp}{src.suffix}")

    # 2) Import v transakci s kontrolou
    report = import_into(conn, data, source=str(used), sha=_sha256(used))
    log.info("✅ Stará data importována z %s: %s", used.name, report.summary())
    if report.skipped:
        log.warning("Přeskočené vadné položky ze starých dat: %s", ", ".join(report.skipped[:20]))
    return report


# ── statistiky z v2 → statistiky serveru ─────────────────────────────────────
GUILD_STATS_KEY = "legacy_guild_stats"
GUILD_TOTALS = ("songs_total", "xp_total", "hours_total")  # týdenní čísla z v2 jsou dávno pryč


def guild_stats_pending(conn: sqlite3.Connection) -> bool:
    """Proběhl import z v2, ale jeho statistiky se ještě nepřipsaly serveru?"""
    if conn.execute("SELECT 1 FROM meta WHERE key = ?", (GUILD_STATS_KEY,)).fetchone():
        return False
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (META_KEY,)).fetchone()
    if not row:
        return False
    try:
        return bool(json.loads(row[0]).get("source"))
    except (TypeError, ValueError, AttributeError):
        return False


def ensure_guild_stats(conn: sqlite3.Connection, legacy_path: pathlib.Path) -> Optional[Dict[str, Any]]:
    """v2 měla statistiky (skladby, XP, hodiny) jen společné. Když v ní byl jediný server, patří
    celé jemu – připíšou se k jeho číslům (``guild:<id>``), jednou, v jedné transakci.

    S víc servery je rozdělit nejde, s jiným souborem než při importu (třeba po
    ``export_v2.py --replace``) by se čísla započítala dvakrát – pak se nepřipíše nic.
    Globální čísla (a tím export zpět do v2) zůstávají beze změny. Vrátí zapsanou značku.
    """
    if not guild_stats_pending(conn):
        return None
    report = json.loads(conn.execute("SELECT value FROM meta WHERE key = ?", (META_KEY,)).fetchone()[0])
    data, used = read_legacy(legacy_path)
    result: Dict[str, Any] = {"guild": None, "values": {}}
    if data is None or used is None:
        log.warning("Statistiky z v2 nejde připsat serveru: %s chybí (zkusím při dalším startu)", legacy_path.name)
        return None
    if _sha256(used) != report.get("sha256"):
        result["note"] = f"{used.name} se od importu změnil – statistiky zůstávají jen společné"
    else:
        parsed = parse_legacy(data)
        if len(parsed.guild_ids) != 1:
            result["note"] = f"ve v2 bylo {len(parsed.guild_ids)} serverů – statistiky nejde rozdělit"
        else:
            result["guild"] = parsed.guild_ids[0]
            result["values"] = {k: parsed.counters[k] for k in GUILD_TOTALS if parsed.counters.get(k)}

    conn.execute("BEGIN IMMEDIATE")
    try:
        for key, value in result["values"].items():
            conn.execute(
                "INSERT INTO counters(scope, key, value) VALUES(?, ?, ?) "
                "ON CONFLICT(scope, key) DO UPDATE SET value = value + excluded.value",
                (f"guild:{result['guild']}", key, value),
            )
        conn.execute("INSERT INTO meta(key, value) VALUES(?, ?)", (GUILD_STATS_KEY, json.dumps(result, ensure_ascii=False)))
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    if result["guild"]:
        log.info("✅ Statistiky z v2 připsány serveru %s: %s", result["guild"], result["values"])
    else:
        log.info("Statistiky z v2 zůstávají jen společné: %s", result.get("note"))
    return result


# ── export zpět do v2 ────────────────────────────────────────────────────────
def _v2_level(xp: int) -> str:
    # Stejné prahy jako get_user_level() ve v2.8.3, aby v2 po návratu ukazovala to samé.
    for limit, name in (
        (50, "🌱 Nováček"),
        (100, "🔰 Učedník"),
        (200, "📖 Věřící"),
        (350, "📜 Prorok"),
        (500, "⚔️ Bojovník"),
        (750, "🦁 Lev Judův"),
        (1000, "👑 Apoštol"),
    ):
        if xp < limit:
            return name
    return "💎 Messiáš"


def export_v2(conn: sqlite3.Connection) -> dict:
    """Sestaví dict ve formátu bot_data.json z v2.8.3."""
    out: Dict[str, Any] = {"verse_streak": {}, "game_activity": {}, "user_xp": {}, "stats": {}}
    for row in conn.execute("SELECT user_id, xp, streak_count, streak_last FROM users"):
        uid = str(row[0])
        out["user_xp"][uid] = {"xp": int(row[1]), "level": _v2_level(int(row[1]))}
        if row[2] or row[3]:
            out["verse_streak"][uid] = {"count": int(row[2]), "last_date": row[3]}
    now = datetime.datetime.now().isoformat()
    for row in conn.execute("SELECT user_id, game, hours, last_played FROM game_hours"):
        entry = out["game_activity"].setdefault(str(row[0]), {"games": {}, "last_update": row[3] or now})
        entry["games"][row[1]] = float(row[2])
    counters = {r[0]: r[1] for r in conn.execute("SELECT key, value FROM counters WHERE scope = 'global'")}
    for old, new in _STAT_MAP.items():
        v = counters.get(new, 0)
        out["stats"][old] = float(v) if "hours" in new else int(v)
    reset = conn.execute(
        "SELECT value FROM meta WHERE key IN ('weekly_last_reset_at', 'weekly_last_reset_legacy') "
        "ORDER BY key = 'weekly_last_reset_at' DESC LIMIT 1"
    ).fetchone()
    out["stats"]["last_weekly_reset"] = reset[0] if reset else None
    out["weekly_user_hours"] = {str(r[0]): float(r[1]) for r in conn.execute("SELECT user_id, hours FROM weekly_hours")}
    for row in conn.execute(
        "SELECT guild_id, key, value FROM guild_settings WHERE key IN ('channel.blessing', 'channel.freegames')"
    ):
        cfg = out.setdefault(str(row[0]), {}).setdefault("config", {"blessing_channel": None, "freegames_channel": None})
        cfg[row[1].split(".", 1)[1] + "_channel"] = json.loads(row[2])
    return out
