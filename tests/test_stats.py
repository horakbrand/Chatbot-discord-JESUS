"""Statistiky serveru: čísla z v2 pro jediný server z v2, /serverstats a týdenní souhrn."""

from __future__ import annotations

import json
from types import SimpleNamespace

from jesusbot.core import calendar, legacy

from .conftest import LEGACY_SAMPLE
from .test_bot import bot  # noqa: F401  (fixture s plně načteným botem)

V2_GUILD = 987654321098765432
OTHER_V2_GUILD = 876543210987654321


def _guild_counters(conn, gid):
    return {r[0]: r[1] for r in conn.execute("SELECT key, value FROM counters WHERE scope = ?", (f"guild:{gid}",))}


def _one_server_file(tmp_path):
    data = {k: v for k, v in LEGACY_SAMPLE.items() if k != str(OTHER_V2_GUILD)}
    path = tmp_path / "bot_data.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


# ── čísla z v2 → server ──────────────────────────────────────────────────────
def test_v2_stats_go_to_the_only_v2_server(conn, tmp_path):
    path = _one_server_file(tmp_path)
    before = path.read_bytes()
    legacy.ensure_imported(conn, path, tmp_path / "backups")
    assert legacy.guild_stats_pending(conn)

    result = legacy.ensure_guild_stats(conn, path)
    assert result["guild"] == V2_GUILD
    assert _guild_counters(conn, V2_GUILD) == {"songs_total": 812, "xp_total": 15000, "hours_total": 980.75}
    # společná čísla, export do v2 i originál beze změny
    assert legacy.export_v2(conn)["stats"]["songs_played_total"] == 812
    assert path.read_bytes() == before

    # jen jednou – další start už nic nepřičte
    assert not legacy.guild_stats_pending(conn)
    assert legacy.ensure_guild_stats(conn, path) is None
    assert _guild_counters(conn, V2_GUILD)["songs_total"] == 812


def test_v2_stats_add_to_counts_from_v3(conn, tmp_path):
    path = _one_server_file(tmp_path)
    legacy.ensure_imported(conn, path, tmp_path / "backups")
    conn.execute("INSERT INTO counters(scope, key, value) VALUES(?, 'songs_total', 5)", (f"guild:{V2_GUILD}",))
    legacy.ensure_guild_stats(conn, path)
    assert _guild_counters(conn, V2_GUILD)["songs_total"] == 817


def test_v2_stats_not_split_between_two_servers(conn, legacy_file, tmp_path):
    legacy.ensure_imported(conn, legacy_file, tmp_path / "backups")  # LEGACY_SAMPLE má dva servery
    result = legacy.ensure_guild_stats(conn, legacy_file)
    assert result["guild"] is None and "2 serverů" in result["note"]
    assert _guild_counters(conn, V2_GUILD) == {} and _guild_counters(conn, OTHER_V2_GUILD) == {}
    assert not legacy.guild_stats_pending(conn)


def test_v2_stats_skipped_when_file_changed_after_import(conn, tmp_path):
    path = _one_server_file(tmp_path)
    legacy.ensure_imported(conn, path, tmp_path / "backups")
    path.write_text(json.dumps(legacy.export_v2(conn)), encoding="utf-8")  # jako export_v2.py --replace
    result = legacy.ensure_guild_stats(conn, path)
    assert result["guild"] is None and "změnil" in result["note"]
    assert _guild_counters(conn, V2_GUILD) == {}


def test_nothing_to_do_without_v2_data(conn, tmp_path):
    legacy.ensure_imported(conn, tmp_path / "neni.json", tmp_path / "backups")
    assert not legacy.guild_stats_pending(conn)


async def test_startup_gives_v2_stats_to_server(tmp_path):
    from jesusbot.core.bot import JesusBot
    from jesusbot.core.config import Config

    b = JesusBot(Config(token="t", data_dir=tmp_path / "storage", legacy_data_file=_one_server_file(tmp_path)))

    async def no_sync() -> None:
        return None

    b._sync_commands = no_sync
    await b._async_setup_hook()
    await b.setup_hook()
    try:
        assert await b.db.counter_get(f"guild:{V2_GUILD}", "xp_total") == 15000
        assert list(b.config.backup_dir.glob("jesusbot-*-pre-guildstats.db"))  # záloha před zápisem
        assert b.get_cog("Stats")._v2_guild == V2_GUILD
        assert not b.get_cog("Stats").counts_since_v3(V2_GUILD)
    finally:
        await b.close()


# ── /serverstats a týdenní souhrn ────────────────────────────────────────────
def _guild(gid=4242):
    members = [SimpleNamespace(id=uid, bot=False) for uid in (1, 2, 3)] + [SimpleNamespace(id=99, bot=True)]
    return SimpleNamespace(id=gid, name="Farnost", icon=None, member_count=4, members=members,
                           get_member=lambda _uid: None)


def _fields(e):
    return {f.name: f.value for f in e.fields}


async def test_serverstats_embed(bot):  # noqa: F811
    guild = _guild()
    db = bot.db
    today = calendar.today().isoformat()
    for uid, game, hours in [(1, "Minecraft", 10.0), (2, "Minecraft", 5.0), (2, "Valheim", 2.5), (777, "Cizí hra", 99.0)]:
        await db.execute("INSERT INTO game_hours(user_id, game, hours) VALUES(?,?,?)", (uid, game, hours))
    for uid, game in [(1, "Minecraft"), (2, "Minecraft"), (3, "Valheim")]:
        await db.execute("INSERT INTO daily_games(guild_id, user_id, game, day) VALUES(?,?,?,?)", (guild.id, uid, game, today))
    for key, value in {"songs_total": 1234, "xp_total": 5000, "weekly_hours": 3.5, "weekly_songs": 2, "quizzes": 7}.items():
        await db.counter_add(f"guild:{guild.id}", key, value)

    f = _fields(await bot.get_cog("Stats").serverstats_embed(guild))
    assert f["👥 Členové"] == "3"  # bez botů
    assert f["🎮 Hráči"] == "2" and f["🕹️ Her"] == "2"  # člověk mimo server se nepočítá
    assert f["⏱️ Odehráno"] == "17,5 h"
    assert f["🎵 Skladeb"] == "1 234" and f["🧠 Kvízů"] == "7"
    assert "3,5 h" in f["📅 Tento týden"] and "2 skladby" in f["📅 Tento týden"]
    assert "Minecraft – 15,0 h" in f["🔥 Nejhranější hry"]
    assert "Minecraft – 2 hráči" in f["🕹️ Dnes se hraje"] and "Valheim – 1 hráč" in f["🕹️ Dnes se hraje"]

    weekly = _fields(await bot.get_cog("Stats")._weekly_embed(guild))
    assert "Minecraft – 2 hráči" in weekly["🕹️ Hry týdne"]


async def test_serverstats_footer_for_v2_server_without_its_stats(bot):  # noqa: F811
    guild = _guild(OTHER_V2_GUILD)  # LEGACY_SAMPLE má dva servery → čísla z v2 zůstala jen společná
    e = await bot.get_cog("Stats").serverstats_embed(guild)
    assert "od přechodu na verzi 3" in e.footer.text
    e = await bot.get_cog("Stats").serverstats_embed(_guild())
    assert "od přechodu na verzi 3" not in e.footer.text
