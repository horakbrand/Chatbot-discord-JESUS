"""Ochrana proti spamu: napadené účty, záplavy zpráv, nové účty a nájezdy na server.

Bot zprávy nečte (Message Content intent je vypnutý, slibují to i zásady soukromí). Vidí jen,
kdo kam a kdy píše, a to stačí na nejčastější případ na malém serveru: napadený účet pošle
„free Nitro / Steam dárek“ do všech kanálů během pár vteřin. Obsah zpráv (podvodné odkazy,
@everyone) hlídá Discord AutoMod v nastavení serveru.

Co bot udělá sám – jen jasné případy (rozhodnutí 26. 12. 2026):
- nováček (na serveru < 24 h nebo účet mladší 7 dní) spamuje → ban, Discord smaže jeho zprávy
  za poslední hodinu,
- dlouholetý člen píše do 4+ kanálů za 20 s (nejspíš napadený účet) → umlčení na 1 den
  a smazání těch zpráv; o banu nebo vyhození rozhodne moderátor tlačítkem v hlášení,
- záplava (10+ zpráv za 15 s) → umlčení na 10 minut.
Správce, moderátory, vlastníka serveru a boty nehlídá. Když na zásah nemá oprávnění, jen nahlásí.

Hlášení jdou do 🛠️ Log pro správce. Role moderátorů z /nastaveni se označí jen tam, kde je
potřeba pozornost (ban, napadený účet, nájezd) – ne u záplavy ani u nového účtu.
Paměť: kdo kam psal za posledních 20 s, jen v RAM, nic se neukládá.
"""

from __future__ import annotations

import datetime as dt
import logging
import time
from collections import defaultdict, deque
from typing import TYPE_CHECKING, Any, Deque, Dict, List, Optional, Sequence, Tuple

import discord
from discord.ext import commands

from ..core.ui import Colors, embed, plural, respond_error

if TYPE_CHECKING:
    from ..core.bot import JesusBot

log = logging.getLogger(__name__)

SPREAD_WINDOW = 20.0  # s – zprávy ve víc kanálech
SPREAD_CHANNELS = 4
SPREAD_CHANNELS_NEWCOMER = 3
FLOOD_WINDOW = 15.0  # s – záplava zpráv
FLOOD_MESSAGES = 10
NEWCOMER_MEMBER = 24 * 3600  # na serveru méně než den
NEWCOMER_ACCOUNT = 7 * 24 * 3600  # účet mladší než týden
MUTE_LONG = dt.timedelta(days=1)
MUTE_SHORT = dt.timedelta(minutes=10)
BAN_DELETE_SECONDS = 3600  # ban smaže zprávy za poslední hodinu
AFTERMATH = 60.0  # s – po zásahu bot další zprávy z té vlny rovnou maže
REPORT_COOLDOWN = 600.0  # s – stejného člověka znovu řeší nejdřív za 10 minut
RAID_WINDOW = 120.0
RAID_JOINS = 5
RAID_COOLDOWN = 600.0
RAID_LIST = 10
ALLOWED_TYPES = (discord.MessageType.default, discord.MessageType.reply)

Key = Tuple[int, int]  # (server, člen)


# ──────────────────────────────────────────────────────────────────────────────
#  Rozpoznání (bez Discordu, testuje se samostatně)
# ──────────────────────────────────────────────────────────────────────────────
class SpamTracker:
    """Kdo kam psal za posledních pár vteřin – jen čísla kanálů a zpráv, žádný obsah."""

    def __init__(self) -> None:
        self._log: Dict[Key, Deque[Tuple[float, int, int]]] = {}

    def add(self, key: Key, channel_id: int, message_id: int, now: float) -> Tuple[int, int]:
        """Zapíše zprávu. Vrátí (počet kanálů za SPREAD_WINDOW, počet zpráv za FLOOD_WINDOW)."""
        q = self._log.setdefault(key, deque())
        q.append((now, channel_id, message_id))
        horizon = now - max(SPREAD_WINDOW, FLOOD_WINDOW)
        while q and q[0][0] < horizon:
            q.popleft()
        channels = len({c for t, c, _ in q if t >= now - SPREAD_WINDOW})
        messages = sum(1 for t, _, _ in q if t >= now - FLOOD_WINDOW)
        if len(self._log) > 2000:
            self.sweep(now)
        return channels, messages

    def take(self, key: Key) -> List[Tuple[int, int]]:
        """Co člen napsal v posledních vteřinách jako (kanál, zpráva) – a zapomene to."""
        return [(c, m) for _, c, m in self._log.pop(key, ())]

    def sweep(self, now: float) -> None:
        horizon = now - max(SPREAD_WINDOW, FLOOD_WINDOW)
        for key in [k for k, q in self._log.items() if not q or q[-1][0] < horizon]:
            del self._log[key]


def verdict(channels: int, messages: int, newcomer: bool) -> Optional[str]:
    """„spread“ (spam do víc kanálů naráz), „flood“ (záplava zpráv), jinak None."""
    if channels >= (SPREAD_CHANNELS_NEWCOMER if newcomer else SPREAD_CHANNELS):
        return "spread"
    if messages >= FLOOD_MESSAGES:
        return "flood"
    return None


def is_newcomer(member: Any, now: float) -> bool:
    """Na serveru méně než den, nebo účet mladší než týden."""
    joined = getattr(member, "joined_at", None)
    created = getattr(member, "created_at", None)
    return bool(joined and now - joined.timestamp() < NEWCOMER_MEMBER) or bool(
        created and now - created.timestamp() < NEWCOMER_ACCOUNT
    )


def is_exempt(member: Any, mod_role_id: Optional[int]) -> bool:
    """Správce, moderátory, vlastníka serveru a boty ochrana nehlídá."""
    if member.bot or member.id == member.guild.owner_id:
        return True
    p = member.guild_permissions
    if p.administrator or p.manage_guild or p.manage_messages or p.moderate_members or p.ban_members or p.kick_members:
        return True
    return mod_role_id is not None and any(r.id == mod_role_id for r in member.roles)


def bot_can(guild: Any, member: Any, permission: str) -> bool:
    """Smí bot na člena sáhnout (oprávnění a role bota nad rolí člena)?"""
    me = guild.me
    if me is None or member.id == guild.owner_id or not getattr(me.guild_permissions, permission, False):
        return False
    return me.top_role > member.top_role


def choose_action(kind: str, newcomer: bool, *, can_ban: bool, can_mute: bool) -> str:
    """ban | mute_long | mute_short | report. Jasné případy řeší bot sám, jinak jen nahlásí."""
    if newcomer and can_ban:
        return "ban"  # spam hned po příchodu = spam bot
    if can_mute:
        return "mute_long" if kind == "spread" or newcomer else "mute_short"
    return "report"


def needs_ping(kind: str, newcomer: bool) -> bool:
    """Moderátory označí jen u věcí, které potřebují pozornost – ne u záplavy od stálého člena."""
    return kind == "spread" or newcomer


# ──────────────────────────────────────────────────────────────────────────────
#  Hlášení a tlačítka
# ──────────────────────────────────────────────────────────────────────────────
BUTTONS = {
    "ban": ("Zabanovat", "🔨", discord.ButtonStyle.danger),
    "kick": ("Vyhodit", "👢", discord.ButtonStyle.secondary),
    "unmute": ("Zrušit umlčení", "🔓", discord.ButtonStyle.secondary),
    "unban": ("Zrušit ban", "🔓", discord.ButtonStyle.secondary),
}
BUTTON_NEEDS = {
    "ban": ("ban_members", "banovat členy"),
    "kick": ("kick_members", "vyhazovat členy"),
    "unmute": ("moderate_members", "umlčet členy"),
    "unban": ("ban_members", "banovat členy"),
}
BUTTON_DONE = {"ban": "🔨 Zabanováno", "kick": "👢 Vyhozeno ze serveru", "unmute": "🔓 Umlčení zrušeno", "unban": "🔓 Ban zrušen"}
VIEW_BUTTONS = {
    "ban": ("unban",),
    "mute_long": ("ban", "kick", "unmute"),
    "mute_short": ("ban", "kick", "unmute"),
    "report": ("ban", "kick"),
}
KIND_TITLES = {"spread": "🛡️ Spam ve více kanálech", "flood": "🛡️ Záplava zpráv"}


class GuardButton(discord.ui.DynamicItem[discord.ui.Button], template=r"jesus:guard:(?P<action>ban|kick|unmute|unban):(?P<user>\d+)"):
    """Tlačítko v hlášení – funguje i po restartu bota (stav je v custom_id)."""

    def __init__(self, action: str, user_id: int) -> None:
        label, emoji, style = BUTTONS[action]
        super().__init__(discord.ui.Button(label=label, emoji=emoji, style=style, custom_id=f"jesus:guard:{action}:{user_id}"))
        self.action = action
        self.user_id = user_id

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Button, match):  # type: ignore[override]
        return cls(match["action"], int(match["user"]))

    async def callback(self, interaction: discord.Interaction) -> None:
        cog = interaction.client.get_cog("Guard")  # type: ignore[union-attr]
        if cog is None:
            await respond_error(interaction, "Ochrana proti spamu momentálně není dostupná.")
            return
        await cog.handle_button(interaction, self.action, self.user_id)


def incident_view(action: str, user_id: int) -> Optional[discord.ui.View]:
    names = VIEW_BUTTONS.get(action, ())
    if not names:
        return None
    view = discord.ui.View(timeout=None)
    for name in names:
        view.add_item(GuardButton(name, user_id))
    return view


def _who(member: Any) -> str:
    name = discord.utils.escape_markdown(member.display_name)
    facts = []
    if getattr(member, "created_at", None):
        facts.append(f"účet založen <t:{int(member.created_at.timestamp())}:R>")
    if getattr(member, "joined_at", None):
        facts.append(f"na serveru od <t:{int(member.joined_at.timestamp())}:R>")
    return f"**{name}** ({member.mention})" + (f" · {', '.join(facts)}" if facts else "")


def incident_embed(member: Any, kind: str, action: str, *, channels: int, messages: int,
                   deleted: int, newcomer: bool) -> discord.Embed:
    lines = [_who(member)]
    if kind == "spread":
        lines.append(f"Během {SPREAD_WINDOW:.0f} s napsal(a) {plural(messages, 'zprávu', 'zprávy', 'zpráv')} "
                     f"do {plural(channels, 'kanálu', 'kanálů', 'kanálů')}.")
    else:
        lines.append(f"Během {FLOOD_WINDOW:.0f} s napsal(a) {plural(messages, 'zprávu', 'zprávy', 'zpráv')}.")
    if action == "ban":
        lines.append("🔨 **Zabanováno** – spam hned po příchodu na server. Zprávy za poslední hodinu jsou smazané.")
    elif action in ("mute_long", "mute_short"):
        span = "1 den" if action == "mute_long" else "10 minut"
        done = f"🔇 **Umlčeno na {span}**"
        if deleted:
            done += f", smazáno {plural(deleted, 'zpráva', 'zprávy', 'zpráv')}"
        lines.append(done + ".")
    else:
        lines.append("⚠️ Bot nemá oprávnění zasáhnout (umlčet nebo banovat členy), jen to hlásí."
                     + (f" Smazal {plural(deleted, 'zprávu', 'zprávy', 'zpráv')}." if deleted else ""))
    if kind == "spread" and not newcomer:
        lines.append("-# Nejspíš napadený účet. Dej mu vědět jinou cestou, ať si změní heslo a odhlásí ostatní zařízení.")
    color = Colors.ERROR if action == "ban" or needs_ping(kind, newcomer) else Colors.WARN
    return embed(KIND_TITLES[kind], "\n".join(lines), color)


def raid_embed(joins: Sequence[Tuple[float, int, Optional[float]]]) -> discord.Embed:
    minutes = int(RAID_WINDOW // 60)
    lines = [f"Za poslední {minutes} minuty přišlo na server {plural(len(joins), 'člověk', 'lidé', 'lidí')}:"]
    for _ts, uid, created in list(joins)[-RAID_LIST:]:
        lines.append(f"• <@{uid}>" + (f" · účet založen <t:{int(created)}:R>" if created else ""))
    if len(joins) > RAID_LIST:
        lines.append(f"-# … a {len(joins) - RAID_LIST} dalších")
    lines.append("-# Pokud je neznáte, pozastav v nastavení serveru pozvánky. Kdo začne spamovat, "
                 "toho bot zabanuje sám.")
    return embed("🚨 Nájezd na server?", "\n".join(lines), Colors.ERROR)


def new_account_embed(member: Any) -> discord.Embed:
    return embed(
        "ℹ️ Nový účet",
        f"Na server přišel účet mladší než týden: {_who(member)}\n"
        "-# Jen pro informaci, bot nic nedělá. Kdyby začal spamovat, zasáhne sám.",
        Colors.INFO,
    )


# ──────────────────────────────────────────────────────────────────────────────
#  Cog
# ──────────────────────────────────────────────────────────────────────────────
class Guard(commands.Cog):
    def __init__(self, bot: JesusBot) -> None:
        self.bot = bot
        self.tracker = SpamTracker()
        self._acted: Dict[Key, Tuple[float, bool]] = {}  # (kdy, mazat další zprávy)
        self._joins: Dict[int, Deque[Tuple[float, int, Optional[float]]]] = {}
        self._raid_at: Dict[int, float] = {}

    async def cog_load(self) -> None:
        self.bot.add_dynamic_items(GuardButton)

    async def cog_unload(self) -> None:
        self.bot.remove_dynamic_items(GuardButton)

    # ── zprávy ──
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.guild is None or message.webhook_id is not None or message.type not in ALLOWED_TYPES:
            return
        if not isinstance(message.author, discord.Member) or message.author.bot:
            return
        try:
            await self.check(message.author, message.channel.id, message.id)
        except Exception:
            log.exception("Ochrana proti spamu: kontrola zprávy %s selhala", message.id)

    async def check(self, member: Any, channel_id: int, message_id: int, now: Optional[float] = None) -> Optional[str]:
        """Zapíše zprávu a při spamu zasáhne. Vrátí provedenou akci (pro testy a log), jinak None."""
        guild = member.guild
        s = self.bot.settings
        if not s.guild(guild.id, "guard.enabled"):
            return None
        now = time.time() if now is None else now
        key = (guild.id, member.id)
        acted = self._acted.get(key)
        if acted is not None and now - acted[0] < REPORT_COOLDOWN:
            if acted[1] and now - acted[0] < AFTERMATH:
                await self._delete(guild, [(channel_id, message_id)])  # zbytek téže vlny spamu
            return None
        if is_exempt(member, s.role_id(guild.id, "roles.moderator")):
            return None
        channels, messages = self.tracker.add(key, channel_id, message_id, now)
        newcomer = is_newcomer(member, now)
        kind = verdict(channels, messages, newcomer)
        if kind is None:
            return None

        recent = self.tracker.take(key)
        action = choose_action(kind, newcomer, can_ban=bot_can(guild, member, "ban_members"),
                               can_mute=bot_can(guild, member, "moderate_members"))
        wipe = action != "ban" and (kind == "spread" or newcomer)
        self._acted[key] = (now, wipe)  # ještě před prvním await – souběžné zprávy už nezasáhnou podruhé
        if len(self._acted) > 500:
            self._acted = {k: v for k, v in self._acted.items() if now - v[0] < REPORT_COOLDOWN}

        reason = f"Ježíš Bot: {'spam ve více kanálech' if kind == 'spread' else 'záplava zpráv'}"
        if action != "report" and not await self._apply(guild, member, action, reason):
            action = "report"
        deleted = await self._delete(guild, recent) if wipe else 0
        log.info("Ochrana %s: %s → %s (%s, %d kanálů, %d zpráv)", guild.id, kind, action, member.id, channels, len(recent))
        await self._report(
            guild,
            incident_embed(member, kind, action, channels=channels, messages=len(recent), deleted=deleted, newcomer=newcomer),
            ping=needs_ping(kind, newcomer),
            view=incident_view(action, member.id),
        )
        return action

    async def _apply(self, guild: Any, member: Any, action: str, reason: str) -> bool:
        try:
            if action == "ban":
                await guild.ban(member, reason=reason, delete_message_seconds=BAN_DELETE_SECONDS)
            elif action == "mute_long":
                await member.timeout(MUTE_LONG, reason=reason)
            elif action == "mute_short":
                await member.timeout(MUTE_SHORT, reason=reason)
            return True
        except discord.HTTPException as e:
            log.warning("Ochrana %s: %s pro %s se nepovedl: %s", guild.id, action, member.id, e)
            return False

    async def _delete(self, guild: Any, items: Sequence[Tuple[int, int]]) -> int:
        by_channel: Dict[int, List[int]] = defaultdict(list)
        for cid, mid in items:
            by_channel[cid].append(mid)
        deleted = 0
        for cid, mids in by_channel.items():
            channel = guild.get_channel_or_thread(cid)
            if channel is None or not hasattr(channel, "delete_messages"):
                continue
            try:
                await channel.delete_messages([discord.Object(m) for m in mids], reason="Ježíš Bot: spam")
                deleted += len(mids)
            except discord.HTTPException as e:
                log.warning("Ochrana %s: mazání spamu v %s selhalo: %s", guild.id, cid, e)
        return deleted

    async def _report(self, guild: Any, e: discord.Embed, *, ping: bool, view: Optional[discord.ui.View] = None) -> None:
        cid = self.bot.settings.channel_id(guild.id, "log")
        channel = guild.get_channel(cid) if cid else None
        if channel is None or not self.bot.can_send(channel):
            log.info("Ochrana %s: hlášení „%s“ nemá kam jít (🛠️ Log pro správce)", guild.id, e.title)
            return
        role = None
        if ping:
            rid = self.bot.settings.role_id(guild.id, "roles.moderator")
            role = guild.get_role(rid) if rid else None
        kwargs: Dict[str, Any] = {"embed": e}
        if role is not None:
            kwargs["content"] = role.mention
            kwargs["allowed_mentions"] = discord.AllowedMentions(everyone=False, users=False, roles=[role], replied_user=False)
        else:
            kwargs["allowed_mentions"] = discord.AllowedMentions.none()
        if view is not None:
            kwargs["view"] = view
        try:
            await channel.send(**kwargs)
        except discord.HTTPException as ex:
            log.warning("Ochrana %s: hlášení se nepodařilo poslat: %s", guild.id, ex)

    # ── příchody ──
    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        try:
            await self.joined(member)
        except Exception:
            log.exception("Ochrana proti spamu: kontrola příchodu %s selhala", member.id)

    async def joined(self, member: Any, now: Optional[float] = None) -> Optional[str]:
        """Nájezd (hodně příchodů naráz) nebo nový účet → hlášení. Vrátí „raid“, „new“, nebo None."""
        guild = member.guild
        if member.bot or not self.bot.settings.guild(guild.id, "guard.enabled"):
            return None
        now = time.time() if now is None else now
        created = member.created_at.timestamp() if getattr(member, "created_at", None) else None
        joins = self._joins.setdefault(guild.id, deque())
        joins.append((now, member.id, created))
        while joins and joins[0][0] < now - RAID_WINDOW:
            joins.popleft()
        raid_recent = now - self._raid_at.get(guild.id, -RAID_COOLDOWN) < RAID_COOLDOWN
        if len(joins) >= RAID_JOINS and not raid_recent:
            self._raid_at[guild.id] = now
            log.info("Ochrana %s: nájezd – %d příchodů za %.0f s", guild.id, len(joins), RAID_WINDOW)
            await self._report(guild, raid_embed(joins), ping=True)
            return "raid"
        if raid_recent:
            return None  # nájezd už je nahlášený, jednotlivé účty by log jen zahltily
        if created is not None and now - created < NEWCOMER_ACCOUNT:
            await self._report(guild, new_account_embed(member), ping=False)
            return "new"
        return None

    # ── tlačítka v hlášení ──
    async def handle_button(self, interaction: discord.Interaction, action: str, user_id: int) -> None:
        guild = interaction.guild
        if guild is None:
            return
        permission, label = BUTTON_NEEDS[action]
        if not getattr(interaction.permissions, permission, False):
            await respond_error(interaction, f"Na tohle potřebuješ oprávnění {label}.")
            return
        reason = f"Ježíš Bot – hlášení ochrany, potvrdil(a) {interaction.user} ({interaction.user.id})"
        gone = "Tenhle člen už na serveru není." if action != "unban" else "Ban už neplatí."
        try:
            if action == "ban":
                await guild.ban(discord.Object(user_id), reason=reason, delete_message_seconds=BAN_DELETE_SECONDS)
            elif action == "unban":
                await guild.unban(discord.Object(user_id), reason=reason)
            else:
                member = guild.get_member(user_id)
                if member is None:
                    await respond_error(interaction, gone)
                    return
                if action == "kick":
                    await member.kick(reason=reason)
                else:
                    await member.timeout(None, reason=reason)
        except discord.NotFound:
            await respond_error(interaction, gone)
            return
        except discord.Forbidden:
            await respond_error(interaction, "Bot na to nemá oprávnění, nebo je jeho role v seznamu rolí níž než role člena.")
            return
        except discord.HTTPException as e:
            log.warning("Ochrana %s: tlačítko %s pro %s selhalo: %s", guild.id, action, user_id, e)
            await respond_error(interaction, "Discord akci odmítl. Zkus to prosím znovu.")
            return
        log.info("Ochrana %s: %s %s (%s)", guild.id, action, user_id, interaction.user.id)
        message = interaction.message
        e = message.embeds[0] if message is not None and message.embeds else embed("🛡️ Hlášení ochrany", "", Colors.WARN)
        e.description = (e.description or "") + f"\n\n{BUTTON_DONE[action]} · {interaction.user.mention}"
        await interaction.response.edit_message(embed=e, view=None)


async def setup(bot: JesusBot) -> None:
    await bot.add_cog(Guard(bot))
