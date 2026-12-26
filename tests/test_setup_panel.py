"""Panel /nastaveni, /soukromi a bezpečnost role pro nováčky – bez připojení k Discordu."""

from __future__ import annotations

from types import SimpleNamespace

import discord
import pytest

from jesusbot.cogs.setup_panel import PAGES, PrivacyPanel, SettingsPanel, setup_checks
from jesusbot.core.permissions import dangerous_permissions, join_role_problem, unsafe_join_role

from .test_bot import bot  # noqa: F401  (fixture s plně načteným botem)


class FakeRole:
    """Stačí na kontroly: pozice pro porovnání s rolí bota, oprávnění, managed, @everyone."""

    def __init__(self, name="Člen", position=1, perms=None, managed=False, default=False, rid=500):
        self.name = name
        self.position = position
        self.permissions = perms or discord.Permissions.none()
        self.managed = managed
        self._default = default
        self.id = rid
        self.mention = f"<@&{rid}>"

    def is_default(self):
        return self._default

    def __ge__(self, other):
        return self.position >= other.position


def fake_guild(*, manage_roles=True, top_position=10, roles=()):
    roles = {r.id: r for r in roles}
    me = SimpleNamespace(
        guild_permissions=discord.Permissions(manage_roles=manage_roles),
        top_role=FakeRole("Ježíš Bot", position=top_position, rid=1),
    )
    return SimpleNamespace(
        id=424242424242424242, me=me, text_channels=[], get_channel=lambda _id: None, get_role=roles.get,
    )


# ── bezpečnost role pro nováčky ──────────────────────────────────────────────
def test_safe_role_passes():
    role = FakeRole(perms=discord.Permissions(send_messages=True, connect=True))
    assert unsafe_join_role(fake_guild(), role) is None
    assert join_role_problem(fake_guild(), role) is None


@pytest.mark.parametrize("perms", [
    discord.Permissions(administrator=True),
    discord.Permissions(manage_guild=True),
    discord.Permissions(manage_roles=True),
    discord.Permissions(ban_members=True),
    discord.Permissions(mention_everyone=True),
])
def test_dangerous_role_is_never_given(perms):
    role = FakeRole(perms=perms)
    assert dangerous_permissions(role)
    assert "nelze ji tedy automaticky přidělovat" in unsafe_join_role(fake_guild(), role)


def test_everyone_and_managed_roles_rejected():
    assert unsafe_join_role(fake_guild(), FakeRole(default=True))
    assert unsafe_join_role(fake_guild(), FakeRole(managed=True))


def test_role_above_bot_or_missing_permission():
    high = FakeRole(position=10)
    assert "níž" in join_role_problem(fake_guild(top_position=10), high)
    assert "Spravovat role" in join_role_problem(fake_guild(manage_roles=False), FakeRole())
    assert "neexistuje" in join_role_problem(fake_guild(), None)


# ── panel ────────────────────────────────────────────────────────────────────
def _assert_fits(view: discord.ui.LayoutView):
    assert view.total_children_count <= 40, f"{view.total_children_count} komponent (limit 40)"
    assert view.content_length() <= 4000
    view.to_components()  # stejná data, jaká jdou do Discordu
    view.stop()


@pytest.mark.parametrize("page", list(PAGES))
async def test_every_settings_page_fits_discord_limits(bot, page):  # noqa: F811
    _assert_fits(SettingsPanel(bot, fake_guild(), page))


async def test_settings_page_with_join_role_and_notice(bot):  # noqa: F811
    guild = fake_guild(roles=[FakeRole(rid=500)])
    await bot.settings.set_guild(guild.id, "roles.join", 500)
    _assert_fits(SettingsPanel(bot, guild, "novacci", notice="-# ✅ Uloženo"))


async def test_privacy_panel_fits(bot):  # noqa: F811
    _assert_fits(PrivacyPanel(bot, 111111111111111111))


async def test_checks_report_missing_blessing_channel(bot):  # noqa: F811
    guild = fake_guild()
    checks = setup_checks(bot, guild)
    assert any("Požehnání a zprávy" in c and "není vybraný" in c for c in checks)
    # když je všechno, co kanál používá, vypnuté, není co hlásit
    for key in ("morning.enabled", "evening.enabled", "weekly.enabled", "seasonal.enabled"):
        await bot.settings.set_guild(guild.id, key, False)
    await bot.settings.set_guild(guild.id, "blessings.mode", "off")
    assert not any("Požehnání a zprávy" in c and "⚠️" in c for c in setup_checks(bot, guild))


async def test_checks_report_bad_join_role(bot):  # noqa: F811
    guild = fake_guild(roles=[FakeRole(rid=500, perms=discord.Permissions(administrator=True))])
    await bot.settings.set_guild(guild.id, "roles.join", 500)
    assert any("Role pro nováčky" in c and "správce" in c for c in setup_checks(bot, guild))
