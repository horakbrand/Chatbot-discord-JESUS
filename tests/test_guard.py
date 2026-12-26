"""Ochrana proti spamu – rozpoznání, zásahy, hlášení do logu a tlačítka, bez připojení k Discordu."""

from __future__ import annotations

import datetime as dt
from types import SimpleNamespace

import discord

from jesusbot.cogs.guard import (
    BAN_DELETE_SECONDS,
    MUTE_LONG,
    MUTE_SHORT,
    SpamTracker,
    choose_action,
    is_exempt,
    is_newcomer,
    verdict,
)
from jesusbot.cogs.setup_panel import SettingsPanel, setup_checks

from .test_bot import bot  # noqa: F401  (fixture s plně načteným botem)
from .test_setup_panel import _assert_fits

NOW = 1_800_000_000.0  # pevný čas, ať testy nezávisí na hodinách
GID, LOG, MOD = 4242, 900, 77
ALL_PERMS = discord.Permissions(moderate_members=True, manage_messages=True, ban_members=True, kick_members=True,
                                send_messages=True, embed_links=True, view_channel=True, read_message_history=True)


def _ago(seconds: float) -> dt.datetime:
    return dt.datetime.fromtimestamp(NOW - seconds, dt.timezone.utc)


class Role:
    def __init__(self, rid: int, position: int, *, mentionable: bool = True) -> None:
        self.id, self.position, self.mentionable, self.managed = rid, position, mentionable, False
        self.mention = f"<@&{rid}>"

    def is_default(self) -> bool:
        return False

    def __gt__(self, other: Role) -> bool:
        return self.position > other.position


class Channel:
    def __init__(self, guild: Guild, cid: int) -> None:
        self.guild, self.id, self.mention = guild, cid, f"<#{cid}>"
        self.sent: list = []
        self.deleted: list = []

    def permissions_for(self, _member) -> discord.Permissions:
        return self.guild.me.guild_permissions

    async def send(self, **kwargs) -> None:
        self.sent.append(kwargs)

    async def delete_messages(self, messages, *, reason=None) -> None:
        self.deleted += [m.id for m in messages]


class Guild:
    def __init__(self, perms: discord.Permissions = ALL_PERMS) -> None:
        self.id, self.owner_id = GID, 1
        self.me = SimpleNamespace(guild_permissions=perms, top_role=Role(2, position=10))
        self.channels = {cid: Channel(self, cid) for cid in (LOG, 101, 102, 103, 104, 105)}
        self.roles = {MOD: Role(MOD, position=5)}
        self.members: dict = {}
        self.text_channels: list = []  # fallback podle jmen z v2 (bot.guild_channel)
        self.banned: list = []
        self.unbanned: list = []

    def get_channel(self, cid):
        return self.channels.get(cid)

    get_channel_or_thread = get_channel

    def get_role(self, rid):
        return self.roles.get(rid)

    def get_member(self, uid):
        return self.members.get(uid)

    async def ban(self, user, *, reason=None, delete_message_seconds=None) -> None:
        self.banned.append((user.id, delete_message_seconds))

    async def unban(self, user, *, reason=None) -> None:
        self.unbanned.append(user.id)


class Member:
    def __init__(self, guild: Guild, uid: int = 10, *, joined: float = 400 * 86400, created: float = 900 * 86400,
                 perms: discord.Permissions = discord.Permissions.none(), roles=()) -> None:
        self.guild, self.id, self.bot = guild, uid, False
        self.display_name, self.mention = f"Hráč {uid}", f"<@{uid}>"
        self.joined_at, self.created_at = _ago(joined), _ago(created)
        self.guild_permissions, self.roles, self.top_role = perms, list(roles), Role(3, position=1)
        self.timeouts: list = []
        self.kicked = False
        guild.members[uid] = self

    async def timeout(self, until, *, reason=None) -> None:
        self.timeouts.append(until)

    async def kick(self, *, reason=None) -> None:
        self.kicked = True


async def _setup(bot, *, mod_role: bool = True) -> Guild:  # noqa: F811
    guild = Guild()
    await bot.settings.set_guild(GID, "channel.log", LOG)
    if mod_role:
        await bot.settings.set_guild(GID, "roles.moderator", MOD)
    return guild


async def _spam(cog, member, channels, *, start: float = 0.0, step: float = 1.0):
    """Člen napíše po jedné zprávě do každého kanálu. Vrátí poslední akci ochrany."""
    action = None
    for i, cid in enumerate(channels):
        result = await cog.check(member, cid, 5000 + i, now=NOW + start + i * step)
        action = result or action
    return action


# ── rozpoznání ───────────────────────────────────────────────────────────────
def test_tracker_counts_channels_and_messages_in_window():
    t = SpamTracker()
    key = (1, 2)
    assert t.add(key, 101, 1, NOW) == (1, 1)
    assert t.add(key, 102, 2, NOW + 1) == (2, 2)
    assert t.add(key, 102, 3, NOW + 2) == (2, 3)
    # o půl minuty později je všechno staré zapomenuté
    assert t.add(key, 103, 4, NOW + 40) == (1, 1)
    assert t.take(key) == [(103, 4)] and t.take(key) == []


def test_verdict_thresholds():
    assert verdict(4, 4, newcomer=False) == "spread"
    assert verdict(3, 3, newcomer=False) is None  # odpověď do tří kanálů je ještě normální
    assert verdict(3, 3, newcomer=True) == "spread"
    assert verdict(1, 10, newcomer=False) == "flood"
    assert verdict(1, 9, newcomer=False) is None


def test_newcomer_and_exempt():
    guild = Guild()
    assert is_newcomer(Member(guild, joined=3600), NOW)
    assert is_newcomer(Member(guild, created=3 * 86400), NOW)
    assert not is_newcomer(Member(guild), NOW)
    assert is_exempt(Member(guild, perms=discord.Permissions(manage_messages=True)), None)
    assert is_exempt(Member(guild, roles=[Role(MOD, 5)]), MOD)
    assert is_exempt(Member(guild, uid=guild.owner_id), None)
    assert not is_exempt(Member(guild), MOD)


def test_choose_action_only_obvious_cases_are_bans():
    assert choose_action("spread", True, can_ban=True, can_mute=True) == "ban"
    assert choose_action("flood", True, can_ban=True, can_mute=True) == "ban"
    assert choose_action("spread", False, can_ban=True, can_mute=True) == "mute_long"  # napadený kamarád: ne ban
    assert choose_action("flood", False, can_ban=True, can_mute=True) == "mute_short"
    assert choose_action("spread", True, can_ban=False, can_mute=True) == "mute_long"
    assert choose_action("spread", False, can_ban=False, can_mute=False) == "report"


# ── zásahy ───────────────────────────────────────────────────────────────────
async def test_hacked_account_is_muted_messages_deleted_and_mods_pinged(bot):  # noqa: F811
    guild = await _setup(bot)
    cog = bot.get_cog("Guard")
    member = Member(guild)
    assert await _spam(cog, member, [101, 102, 103, 104]) == "mute_long"
    assert member.timeouts == [MUTE_LONG]
    assert sorted(m for c in (101, 102, 103, 104) for m in guild.channels[c].deleted) == [5000, 5001, 5002, 5003]
    (report,) = guild.channels[LOG].sent
    assert report["content"] == f"<@&{MOD}>"
    assert report["allowed_mentions"].roles == [guild.roles[MOD]] and report["allowed_mentions"].users is False
    assert "napadený účet" in report["embed"].description
    assert [c.custom_id for c in report["view"].children] == [f"jesus:guard:{a}:10" for a in ("ban", "kick", "unmute")]
    # zbytek vlny spamu bot rovnou smaže a podruhé nehlásí
    await cog.check(member, 105, 6000, now=NOW + 10)
    assert guild.channels[105].deleted == [6000] and len(guild.channels[LOG].sent) == 1


async def test_spam_bot_right_after_joining_is_banned(bot):  # noqa: F811
    guild = await _setup(bot)
    member = Member(guild, joined=600, created=2 * 86400)
    assert await _spam(bot.get_cog("Guard"), member, [101, 102, 103]) == "ban"
    assert guild.banned == [(10, BAN_DELETE_SECONDS)] and member.timeouts == []
    report = guild.channels[LOG].sent[0]
    assert "Zabanováno" in report["embed"].description
    assert [c.custom_id for c in report["view"].children] == ["jesus:guard:unban:10"]


async def test_flood_from_regular_member_is_short_mute_without_ping(bot):  # noqa: F811
    guild = await _setup(bot)
    member = Member(guild)
    assert await _spam(bot.get_cog("Guard"), member, [101] * 10, step=0.5) == "mute_short"
    assert member.timeouts == [MUTE_SHORT] and guild.channels[101].deleted == []
    report = guild.channels[LOG].sent[0]
    assert "content" not in report and report["allowed_mentions"].roles is False


async def test_no_permissions_means_report_only(bot):  # noqa: F811
    guild = await _setup(bot)
    guild.me.guild_permissions = discord.Permissions(send_messages=True, embed_links=True, view_channel=True)
    member = Member(guild)
    assert await _spam(bot.get_cog("Guard"), member, [101, 102, 103, 104]) == "report"
    assert member.timeouts == [] and guild.banned == []
    report = guild.channels[LOG].sent[0]
    assert "nemá oprávnění" in report["embed"].description
    assert [c.custom_id for c in report["view"].children] == ["jesus:guard:ban:10", "jesus:guard:kick:10"]


async def test_moderators_and_disabled_guard_are_left_alone(bot):  # noqa: F811
    guild = await _setup(bot)
    cog = bot.get_cog("Guard")
    assert await _spam(cog, Member(guild, uid=11, roles=[guild.roles[MOD]]), [101, 102, 103, 104]) is None
    await bot.settings.set_guild(GID, "guard.enabled", False)
    assert await _spam(cog, Member(guild, uid=12), [101, 102, 103, 104]) is None
    assert guild.channels[LOG].sent == []


async def test_normal_chat_is_fine(bot):  # noqa: F811
    guild = await _setup(bot)
    member = Member(guild, joined=600)  # i nováček smí normálně psát
    assert await _spam(bot.get_cog("Guard"), member, [101, 101, 102, 101, 102], step=3) is None
    assert guild.channels[LOG].sent == []


# ── příchody ─────────────────────────────────────────────────────────────────
async def test_raid_and_new_account_reports(bot):  # noqa: F811
    guild = await _setup(bot)
    cog = bot.get_cog("Guard")
    assert await cog.joined(Member(guild, uid=20, joined=0, created=2 * 86400), now=NOW) == "new"
    new_report = guild.channels[LOG].sent[-1]
    assert "Nový účet" in new_report["embed"].title and "content" not in new_report
    assert await cog.joined(Member(guild, uid=21, joined=0), now=NOW + 1) is None  # starý účet = nic
    results = [await cog.joined(Member(guild, uid=30 + i, joined=0), now=NOW + 2 + i) for i in range(3)]
    assert results == [None, None, "raid"]
    raid = guild.channels[LOG].sent[-1]
    assert "Nájezd" in raid["embed"].title and raid["content"] == f"<@&{MOD}>"
    # během nájezdu už jednotlivé účty nehlásí
    assert await cog.joined(Member(guild, uid=40, joined=0, created=3600), now=NOW + 10) is None


# ── tlačítka ─────────────────────────────────────────────────────────────────
class Interaction:
    def __init__(self, guild: Guild, perms: discord.Permissions) -> None:
        self.guild, self.permissions = guild, perms
        self.user = SimpleNamespace(id=1, mention="<@1>")
        self.message = SimpleNamespace(embeds=[discord.Embed(title="🛡️ Spam ve více kanálech", description="…")])
        self.edited: dict = {}
        self.errors: list = []
        outer = self

        class Response:
            def is_done(self) -> bool:
                return False

            async def send_message(self, **kwargs) -> None:
                outer.errors.append(kwargs["embed"].description)

            async def edit_message(self, **kwargs) -> None:
                outer.edited = kwargs

        self.response = Response()


async def test_buttons_check_permissions_and_act(bot):  # noqa: F811
    guild = await _setup(bot)
    cog = bot.get_cog("Guard")
    member = Member(guild)

    nobody = Interaction(guild, discord.Permissions.none())
    await cog.handle_button(nobody, "ban", member.id)
    assert guild.banned == [] and "banovat členy" in nobody.errors[0]

    mod = Interaction(guild, ALL_PERMS)
    await cog.handle_button(mod, "ban", member.id)
    assert guild.banned == [(member.id, BAN_DELETE_SECONDS)]
    assert "Zabanováno" in mod.edited["embed"].description and mod.edited["view"] is None

    await cog.handle_button(Interaction(guild, ALL_PERMS), "unmute", member.id)
    assert member.timeouts == [None]
    await cog.handle_button(Interaction(guild, ALL_PERMS), "kick", member.id)
    assert member.kicked
    gone = Interaction(guild, ALL_PERMS)
    await cog.handle_button(gone, "kick", 999)
    assert "už na serveru není" in gone.errors[0]


# ── panel ────────────────────────────────────────────────────────────────────
async def test_panel_shows_guard_and_moderator_role(bot):  # noqa: F811
    guild = await _setup(bot)
    _assert_fits(SettingsPanel(bot, guild, "kanaly"))
    assert not any("Ochrana" in c or "moderátorů" in c for c in setup_checks(bot, guild))
    guild.me.guild_permissions = discord.Permissions(send_messages=True, embed_links=True, view_channel=True)
    guild.roles[MOD].mentionable = False
    checks = setup_checks(bot, guild)
    assert any("Ochrana proti spamu" in c and "umlčet členy" in c for c in checks)
    assert any("Role moderátorů" in c and "nejde označit" in c for c in checks)
