"""Údržba: samooprava yt-dlp (bez sítě a pipu), hlášení verze, hlídání startu, liturgické barvy, hry zdarma v2."""

from __future__ import annotations

import datetime as dt
import json
from types import SimpleNamespace

import discord

from jesusbot import __version__
from jesusbot.cogs.freegames import build_message, ping_for, server_platforms
from jesusbot.cogs.maintenance import changelog_excerpt
from jesusbot.core import bootguard, calendar
from jesusbot.services.freegames import PLATFORMS, FreeGame, _clean_gp_title
from jesusbot.services.updater import UpdateResult, YtdlpUpdater, pip_command

from .test_bot import bot  # noqa: F401  (fixture s plně načteným botem)


# ── updater ──────────────────────────────────────────────────────────────────
class FakePip:
    """Napodobí pip: `versions` = co vrátí dotaz na verzi po sobě, `fail` = pip skončí chybou."""

    def __init__(self, versions, fail=False):
        self.versions = list(versions)
        self.fail = fail
        self.calls = []

    async def __call__(self, cmd, timeout):
        self.calls.append(cmd)
        if "-c" in cmd:
            return 0, self.versions.pop(0) + "\n"
        return (1, "ERROR: no network") if self.fail else (0, "Successfully installed yt-dlp")


def test_pip_command_never_uses_shell_and_nightly_is_pre():
    assert pip_command(False)[-1] == "yt-dlp[default]" and "--pre" not in pip_command(False)
    assert "--pre" in pip_command(True)


async def test_updater_reports_change():
    r = await YtdlpUpdater(FakePip(["2026.01.01", "2026.02.01"])).update()
    assert r.changed and r.channel == "stable" and "2026.01.01 → 2026.02.01" in r.summary()
    r = await YtdlpUpdater(FakePip(["1", "1"], fail=True)).update(pre=True)
    assert not r.changed and not r.ok and "no network" in r.summary()


class FakeUpdater:
    def __init__(self, results):
        self.results = list(results)
        self.calls = []

    async def update(self, pre=False):
        self.calls.append(pre)
        return self.results.pop(0)


async def test_repair_tries_nightly_then_schedules_restart(bot, monkeypatch):  # noqa: F811
    cog = bot.get_cog("Maintenance")
    cog.updater = FakeUpdater([
        UpdateResult("1", "1", "stable", True, ""), UpdateResult("1", "2.dev", "nightly", True, ""),
    ])
    restarts = []
    monkeypatch.setattr(bot, "request_restart", restarts.append)
    result = await cog.repair("test")
    assert cog.updater.calls == [False, True] and result.changed
    pending = json.loads(await bot.db.meta_get("ytdlp_update_pending"))
    assert pending["to"] == "2.dev" and pending["channel"] == "nightly"
    for task in list(cog.tasks):
        await task
    assert restarts and "2.dev" in restarts[0]
    assert (await cog.status())["changed"] is True


async def test_repair_without_change_notifies_once(bot, monkeypatch):  # noqa: F811
    cog = bot.get_cog("Maintenance")
    cog.updater = FakeUpdater([UpdateResult("1", "1", "stable", True, ""), UpdateResult("1", "1", "nightly", True, "")])
    sent = []

    async def notify(title, desc, **kw):
        sent.append(title)
        return 1

    monkeypatch.setattr(bot, "notify_admins", notify)
    await cog.repair("test")
    assert sent == ["🎵 Aktualizace yt-dlp nepomohla"]
    assert await bot.db.meta_get("ytdlp_update_pending") is None


async def test_failure_event_respects_interval_and_kind(bot):  # noqa: F811
    cog = bot.get_cog("Maintenance")
    started = []

    async def fake_repair(reason, **kw):
        started.append(reason)

    cog.repair = fake_repair
    await cog.on_jesus_ytdlp_failure(1, "video", Exception("private video"))
    await cog.on_jesus_ytdlp_failure(1, "youtube", Exception("sign in to confirm"))
    for task in list(cog.tasks):
        await task
    assert len(started) == 1
    await bot.db.meta_set("ytdlp_update_last", str(__import__("time").time()))
    await cog.on_jesus_ytdlp_failure(1, "youtube", Exception("sign in to confirm"))
    assert len(started) == 1  # 6 h ještě neuplynulo


async def test_version_announced_once(bot, monkeypatch):  # noqa: F811
    cog = bot.get_cog("Maintenance")
    sent = []

    async def notify(title, desc, **kw):
        sent.append(title)
        return 1

    monkeypatch.setattr(bot, "notify_admins", notify)
    await cog._announce_version()
    await cog._announce_version()
    assert sent == [f"✅ Nasazena verze {__version__}"]


def test_changelog_excerpt():
    text = "# Změny\n\n## [3.0.0] – 2026-12-22\n- nové\n- další\n\n## [2.8.3]\n- staré\n"
    assert changelog_excerpt("3.0.0", text) == "- nové\n- další"
    assert changelog_excerpt("9.9.9", text) == ""
    assert changelog_excerpt(__version__), "CHANGELOG musí mít sekci pro aktuální verzi"


# ── hlídání startu ───────────────────────────────────────────────────────────
def test_bootguard_reports_crash_but_not_clean_restart(tmp_path):
    bootguard.mark_start(tmp_path)
    bootguard.mark_stopped(tmp_path)  # čisté vypnutí
    bootguard.mark_start(tmp_path)
    assert bootguard.mark_ready(tmp_path) is None

    bootguard.mark_crash(tmp_path, "RuntimeError: rozbité")
    bootguard.mark_start(tmp_path)
    report = bootguard.mark_ready(tmp_path)
    assert report["failures"] == 1 and "rozbité" in report["last_error"]
    assert bootguard.mark_ready(tmp_path) is None  # nahlásí se jen jednou


def test_bootguard_silent_failures_need_three(tmp_path):
    for _ in range(3):
        bootguard.mark_start(tmp_path)  # třeba výpadek proudu – nic se nezapsalo
    assert bootguard.mark_ready(tmp_path) is None  # 2 pády bez chyby → ticho
    for _ in range(3):
        bootguard.mark_start(tmp_path)
    assert bootguard.mark_ready(tmp_path)["failures"] == 3


# ── liturgické barvy ─────────────────────────────────────────────────────────
def test_liturgical_colors():
    assert calendar.liturgical_color(dt.date(2026, 12, 1)) == calendar.SEASONS["advent"].color
    assert calendar.liturgical_color(dt.date(2026, 12, 25)) == calendar.SEASONS["christmas"].color
    assert calendar.liturgical_color(dt.date(2026, 7, 15)) == calendar.SEASONS["ordinary"].color
    easter = calendar.easter(2026)
    assert calendar.liturgical_color(easter + dt.timedelta(days=49)) == calendar.RED  # Letnice
    assert calendar.liturgical_color(easter - dt.timedelta(days=2)) == calendar.RED  # Velký pátek
    assert calendar.liturgical_color(easter) == calendar.SEASONS["easter"].color


# ── hry zdarma v2 ────────────────────────────────────────────────────────────
NOW = dt.datetime(2026, 12, 22, 12, tzinfo=dt.timezone.utc)


def _game(source, title, upcoming=False):
    return FreeGame(source=source, id=title, title=title, url=f"https://example.com/{title}",
                    starts_at=NOW + dt.timedelta(days=2) if upcoming else None,
                    ends_at=NOW + dt.timedelta(days=5), upcoming=upcoming)


def test_server_platforms():
    assert server_platforms(None) == set(PLATFORMS)
    assert server_platforms(["epic", "nesmysl"]) == {"epic"}
    assert server_platforms([]) == set(PLATFORMS)


def test_upcoming_is_a_line_not_an_embed():
    msg = build_message([_game("epic", "Teď"), _game("epic", "Brzy", upcoming=True)], "🎁")
    assert len(msg) == 2  # hlavička + 1 hra
    assert msg[0].fields and "Brzy" in msg[0].fields[0].value
    only_soon = build_message([], "🎁", upcoming=[_game("epic", "Brzy", upcoming=True)])
    assert len(only_soon) == 1 and "Na další nabídky" in only_soon[0].description


def test_ping_only_chosen_role():
    role = SimpleNamespace(id=5, mention="<@&5>", is_default=lambda: False)
    guild = SimpleNamespace(get_role=lambda rid: role if rid == 5 else None)
    text, mentions = ping_for(guild, 5)
    assert text == "<@&5>" and mentions.to_dict()["parse"] == [] and mentions.to_dict()["roles"] == [5]
    text, mentions = ping_for(guild, None)
    assert text is None and mentions.to_dict() == discord.AllowedMentions.none().to_dict()


def test_itchio_titles_cleaned():
    assert _clean_gp_title("Will Glow the Wisp (itchio) Giveaway") == "Will Glow the Wisp"


async def test_freegames_ping_role_checked_in_panel(bot):  # noqa: F811
    from jesusbot.cogs.setup_panel import setup_checks

    from .test_setup_panel import fake_guild

    guild = fake_guild()
    assert not any("Role k označení" in c for c in setup_checks(bot, guild))
    await bot.settings.set_guild(guild.id, "freegames.role", 999)
    assert any("Role k označení" in c and "neexistuje" in c for c in setup_checks(bot, guild))
