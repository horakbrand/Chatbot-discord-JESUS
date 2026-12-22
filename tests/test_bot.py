"""Kouřový test celého bota bez připojení k Discordu.

Spustí skutečný setup_hook (databáze, import dat, načtení všech cogů) – jen synchronizaci
příkazů nahradí prázdnou funkcí – a pak zkontroluje, že příkazy projdou limity Discordu.
Chyba tady = bot by na Raspberry Pi nenaběhl nebo by Discord odmítl příkazy.
"""

from __future__ import annotations

import json
import re

import discord
import pytest
from discord import app_commands

from jesusbot.cogs.admin import HELP_SECTIONS
from jesusbot.core.bot import EXTENSIONS, JesusBot
from jesusbot.core.config import Config

from .conftest import LEGACY_SAMPLE

NAME_RE = re.compile(r"^[-_\w]{1,32}$")


@pytest.fixture
async def bot(tmp_path, monkeypatch):
    legacy = tmp_path / "bot_data.json"
    legacy.write_text(json.dumps(LEGACY_SAMPLE), encoding="utf-8")
    cfg = Config(token="test", data_dir=tmp_path / "storage", legacy_data_file=legacy)
    b = JesusBot(cfg)

    async def no_sync() -> None:
        return None

    monkeypatch.setattr(b, "_sync_commands", no_sync)
    await b._async_setup_hook()  # to, co jinak udělá login(): smyčka + ready event
    await b.setup_hook()
    yield b
    await b.close()


def _all_commands(bot: JesusBot):
    return bot.tree.get_commands()


async def test_all_extensions_load(bot: JesusBot):
    assert bot.failed_extensions == {}
    loaded = set(bot.extensions)
    assert set(EXTENSIONS) <= loaded


async def test_legacy_data_imported_on_startup(bot: JesusBot):
    assert bot.legacy_report is not None
    xp = await bot.db.fetchval("SELECT xp FROM users WHERE user_id = ?", (111111111111111111,))
    assert xp == 1530
    # originál zůstal beze změny
    assert json.loads(bot.config.legacy_data_file.read_text(encoding="utf-8")) == LEGACY_SAMPLE


async def test_commands_fit_discord_limits(bot: JesusBot):
    cmds = _all_commands(bot)
    chat = [c for c in cmds if isinstance(c, (app_commands.Command, app_commands.Group))]
    menus = [c for c in cmds if isinstance(c, app_commands.ContextMenu)]

    assert len(chat) <= 100
    assert len([m for m in menus if m.type is discord.AppCommandType.user]) <= 5
    assert len([m for m in menus if m.type is discord.AppCommandType.message]) <= 5
    assert len({c.name for c in chat}) == len(chat), "duplicitní jméno příkazu"

    for cmd in chat:
        payload = cmd.to_dict(bot.tree)  # stejná data jako při sync
        assert NAME_RE.match(cmd.name) and cmd.name == cmd.name.lower(), cmd.name
        assert 1 <= len(cmd.description) <= 100, f"/{cmd.name}: popis {len(cmd.description)} znaků"
        options = payload.get("options", [])
        assert len(options) <= 25, cmd.name
        total = len(cmd.name) + len(cmd.description)
        seen_optional = False
        for opt in options:
            assert NAME_RE.match(opt["name"]) and opt["name"] == opt["name"].lower(), f"/{cmd.name} {opt['name']}"
            assert 1 <= len(opt["description"]) <= 100, f"/{cmd.name} {opt['name']}: popis"
            if opt.get("required"):
                assert not seen_optional, f"/{cmd.name}: povinný parametr za nepovinným"
            else:
                seen_optional = True
            choices = opt.get("choices", [])
            assert len(choices) <= 25, f"/{cmd.name} {opt['name']}: moc voleb"
            for ch in choices:
                assert 1 <= len(ch["name"]) <= 100
            total += len(opt["name"]) + len(opt["description"]) + sum(len(c["name"]) + len(str(c["value"])) for c in choices)
        assert total <= 4000, f"/{cmd.name}: {total} znaků celkem"

    for menu in menus:
        menu.to_dict(bot.tree)
        assert 1 <= len(menu.name) <= 32


async def test_help_lists_only_existing_commands(bot: JesusBot):
    existing = {c.name for c in _all_commands(bot)}
    mentioned = set()
    for _, items in HELP_SECTIONS:
        for usage, _desc in items:
            mentioned.update(re.findall(r"/([a-z0-9_-]+)", usage))
    missing = mentioned - existing
    assert not missing, f"/help zmiňuje neexistující příkazy: {sorted(missing)}"


async def test_persistent_music_panel_registered(bot: JesusBot):
    ids = {
        item.custom_id
        for view in bot.persistent_views
        for item in view.children
        if isinstance(item, discord.ui.Button)
    }
    assert {"jesus:music:toggle", "jesus:music:skip", "jesus:music:stop"} <= ids


async def test_admin_commands_hidden_from_regular_members(bot: JesusBot):
    admin_only = {"diag", "nastaveni"}
    for cmd in _all_commands(bot):
        if cmd.name in admin_only:
            perms = cmd.default_permissions
            assert perms is not None and perms.manage_guild, f"/{cmd.name} musí mít default_permissions"


async def test_no_game_role_commands_or_settings(bot: JesusBot):
    names = {c.name for c in _all_commands(bot)}
    assert not names & {"config", "setchannel"}, "nastavení je jen v panelu /nastaveni"
    from jesusbot.core.settings import GUILD_DEFAULTS

    assert "roles.enabled" not in GUILD_DEFAULTS
    assert GUILD_DEFAULTS["roles.join"] is None  # role pro nováčky je ve výchozím stavu vypnutá


async def test_removed_v2_commands_stay_removed(bot: JesusBot):
    """Rozhodnutí 21. 12. 2026: zbytečné příkazy z v2 jsou pryč (a /commands = /help)."""
    names = {c.name for c in _all_commands(bot)}
    removed = {"verse", "bless", "rollblessing", "versfight", "commands"}
    assert not names & removed, sorted(names & removed)
    assert not any("Požehnat" in n for n in names), "kontextové menu Požehnat je zrušené"


async def test_close_saves_state_and_closes_db(bot: JesusBot):
    await bot.close()
    assert bot.db._conn is None  # WAL checkpoint proběhl a spojení je zavřené
    with pytest.raises(RuntimeError):
        await bot.db.fetchval("SELECT 1")
