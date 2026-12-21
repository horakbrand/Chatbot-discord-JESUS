"""Uvítací karta, rozloučení a stránka Nováčci v /nastaveni – bez připojení k Discordu."""

from __future__ import annotations

import datetime as dt
import json

import discord
import pytest

from jesusbot.cogs.setup_panel import SettingsPanel, WelcomeTextModal, setup_checks
from jesusbot.cogs.welcome import (
    WELCOME_MAX,
    Burst,
    Newcomer,
    clean_welcome_text,
    default_welcome_text,
    find_banner,
    goodbye_view,
    is_winter,
    render_welcome_text,
    welcome_view,
)
from jesusbot.core.ui import fmt_date

from .test_bot import bot  # noqa: F401  (fixture s plně načteným botem)
from .test_setup_panel import _assert_fits, fake_guild

NEWCOMER = Newcomer(mention="<@123>", avatar_url="https://cdn.discordapp.com/embed/avatars/0.png", people=42,
                    joined=dt.date(2026, 12, 21))


def _card(**kw) -> discord.ui.LayoutView:
    args = dict(guild_id=999, guild_name="Farnost", newcomer=NEWCOMER, template=default_welcome_text(), color=0x27AE60)
    args.update(kw)
    return welcome_view(**args)


def _dump(view: discord.ui.LayoutView) -> str:
    return json.dumps(view.to_components(), ensure_ascii=False)


# ── text ─────────────────────────────────────────────────────────────────────
def test_render_replaces_only_known_placeholders():
    out = render_welcome_text("Ahoj {user} na {server}! {user.id} {0} {name}", "<@1>", "Můj *server*")
    assert out.startswith("Ahoj <@1> na Můj \\*server\\*!")
    # žádné str.format → nic jiného se nevyhodnotí ani nespadne, zůstane jako text
    assert "{user.id}" in out and "{0}" in out and "{name}" in out


def test_clean_welcome_text():
    assert clean_welcome_text(None) is None
    assert clean_welcome_text("   ") is None
    assert clean_welcome_text(default_welcome_text()) is None  # beze změny = výchozí
    assert clean_welcome_text("  Vítej, {user}!  ") == "Vítej, {user}!"
    assert len(clean_welcome_text("x" * 5000)) == WELCOME_MAX


def test_fmt_date_czech():
    assert fmt_date(dt.date(2026, 12, 21)) == "21. prosince 2026"
    assert fmt_date(dt.date(2027, 1, 6)) == "6. ledna 2027"


# ── karty ────────────────────────────────────────────────────────────────────
def test_welcome_card_fits_and_mentions_newcomer():
    view = _card()
    _assert_fits(view)
    data = _dump(view)
    assert "<@123>" in data and "Vítej na serveru Farnost" in data
    assert "21. prosince 2026 · je nás už 42" in data
    assert "Pravidla" not in data  # bez kanálu pravidel žádné tlačítko


def test_welcome_card_with_rules_banner_and_long_text():
    view = _card(rules_channel_id=555, banner_name="vitej.jpg", template="A" * WELCOME_MAX + " {user}",
                 before=[discord.ui.TextDisplay("-# náhled")])
    _assert_fits(view)
    data = _dump(view)
    assert "https://discord.com/channels/999/555" in data
    assert "attachment://vitej.jpg" in data


def test_goodbye_has_no_mention():
    view = goodbye_view(display_name="Pepa *Novák*", username="pepa", joined=dt.date(2025, 3, 1), left=dt.date(2026, 12, 21))
    _assert_fits(view)
    data = _dump(view)
    assert "<@" not in data
    assert "Pepa \\\\*Novák\\\\*" in data and "na serveru od 1. března 2025" in data


# ── obrázek a limit ──────────────────────────────────────────────────────────
def test_banner_winter_and_fallback(tmp_path):
    assert find_banner(dt.date(2026, 7, 1), tmp_path) is None  # bez obrázku jde karta bez něj
    (tmp_path / "vitej.jpg").write_bytes(b"x")
    assert find_banner(dt.date(2026, 12, 24), tmp_path).name == "vitej.jpg"  # zimní chybí → obyčejný
    (tmp_path / "vitej-zima.png").write_bytes(b"x")
    assert find_banner(dt.date(2026, 12, 24), tmp_path).name == "vitej-zima.png"
    assert find_banner(dt.date(2027, 1, 7), tmp_path).name == "vitej.jpg"
    assert is_winter(dt.date(2027, 1, 6)) and not is_winter(dt.date(2026, 11, 30))


def test_burst_limit():
    b = Burst(limit=3, window=60)
    assert all(b.allow(1, now=t) for t in (0, 1, 2))
    assert not b.allow(1, now=3)  # nájezd → čtvrté uvítání už ne
    assert b.allow(2, now=3)  # jiný server má vlastní limit
    assert b.allow(1, now=100)  # po okně zase OK


# ── panel ────────────────────────────────────────────────────────────────────
async def test_newcomer_page_with_everything_set_fits(bot):  # noqa: F811
    guild = fake_guild()
    s = bot.settings
    for key, value in {
        "welcome.enabled": True, "welcome.goodbye": True, "channel.welcome": 777, "channel.rules": 778,
        "welcome.message": "Ř" * WELCOME_MAX, "roles.join": 500,
    }.items():
        await s.set_guild(guild.id, key, value)
    _assert_fits(SettingsPanel(bot, guild, "novacci", notice="-# ✅ Uloženo"))


async def test_checks_warn_when_welcome_on_without_channel(bot):  # noqa: F811
    guild = fake_guild()
    assert not any("Uvítání" in c for c in setup_checks(bot, guild))  # vypnuté uvítání = nic nehlásit
    assert not any("Pravidla" in c for c in setup_checks(bot, guild))
    await bot.settings.set_guild(guild.id, "welcome.enabled", True)
    checks = setup_checks(bot, guild)
    assert any("Uvítání" in c and "⚠️" in c and "není vybraný" in c for c in checks)
    assert any("Pravidla" in c and "⚠️" not in c for c in checks)  # pravidla jsou nepovinná


async def test_checks_warn_when_banner_cannot_be_attached(bot, monkeypatch, tmp_path):  # noqa: F811
    from types import SimpleNamespace

    import jesusbot.cogs.setup_panel as panel_mod

    guild = fake_guild()
    channel = SimpleNamespace(
        id=777, mention="<#777>", guild=guild,
        permissions_for=lambda _me: discord.Permissions(
            view_channel=True, send_messages=True, embed_links=True, read_message_history=True, attach_files=False,
        ),
    )
    guild.get_channel = lambda cid: channel if cid == 777 else None
    await bot.settings.set_guild(guild.id, "welcome.enabled", True)
    await bot.settings.set_guild(guild.id, "channel.welcome", 777)
    monkeypatch.setattr(panel_mod, "find_banner", lambda _day: None)
    assert not any("přikládat" in c for c in setup_checks(bot, guild))  # bez obrázku to nevadí
    (tmp_path / "vitej.jpg").write_bytes(b"x")
    monkeypatch.setattr(panel_mod, "find_banner", lambda _day: tmp_path / "vitej.jpg")
    assert any("přikládat soubory" in c for c in setup_checks(bot, guild))


async def test_welcome_text_modal_fits(bot):  # noqa: F811
    panel = SettingsPanel(bot, fake_guild(), "novacci")
    modal = WelcomeTextModal(panel, "x" * (WELCOME_MAX + 50))
    payload = modal.to_dict()
    assert len(payload["title"]) <= 45
    label = payload["components"][0]
    assert len(label["label"]) <= 45 and len(label.get("description", "")) <= 100
    assert len(label["component"].get("value", "")) <= WELCOME_MAX
    panel.stop()
    modal.stop()


@pytest.mark.parametrize("month,day,expected", [(12, 1, True), (1, 6, True), (1, 7, False), (6, 15, False)])
def test_is_winter(month, day, expected):
    assert is_winter(dt.date(2026, month, day)) is expected
