"""Nastavení: /nastaveni (panel pro správce serveru) a /soukromi (pro každého člena).

Vzhled a chování podle bota Šafáře (discordbot-KCDII-RP):
- jedna zpráva, kterou vidí jen ten, kdo příkaz zadal (karta z Components V2),
- stránky přepínané tlačítky, každá změna se uloží hned po výběru,
- dole sekce **Kontrola**: co chybí nebo čemu brání oprávnění,
- oprávnění se kontroluje při každém kliknutí, ne jen při otevření panelu.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Callable, Coroutine, Iterator, List, Optional

import discord
from discord import app_commands
from discord.ext import commands

from ..core import calendar
from ..core.permissions import DANGEROUS_PERMISSIONS, join_role_problem, missing_channel_permissions, unsafe_join_role
from ..core.ui import Colors, respond_error
from ..services.freegames import PLATFORMS
from .freegames import platform_label, server_platforms
from .welcome import build_welcome, find_banner

if TYPE_CHECKING:
    from ..core.bot import JesusBot

log = logging.getLogger(__name__)

# Ephemerální zprávu jde upravovat 15 minut od odeslání – panel skončí chvíli před tím.
PANEL_TIMEOUT = 14 * 60

Callback = Callable[[discord.Interaction], Coroutine[Any, Any, None]]


# ──────────────────────────────────────────────────────────────────────────────
#  Co jde nastavit
# ──────────────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class ChannelField:
    kind: str
    label: str
    hint: str
    missing: str  # co se nestane, když kanál chybí
    optional: bool = False
    needs_send: bool = True  # bot do kanálu píše (jinak se kontroluje jen, že existuje)


CHANNEL_FIELDS = [
    ChannelField(
        "blessing", "🙏 Požehnání a zprávy", "ranní a večerní verš, požehnání ke hrám, nové levely, nedělní souhrn",
        "ranní, večerní a nedělní zprávy ani požehnání ke hrám se neposílají",
    ),
    ChannelField(
        "news", "📣 Novinky", "volitelné · přehled změn po aktualizaci bota · bez označování",
        "novinky o botovi se neposílají", optional=True,
    ),
    ChannelField(
        "log", "🛠️ Log pro správce", "volitelné · hlášení o problémech a aktualizacích",
        "hlášení dostává vlastník bota soukromou zprávou", optional=True,
    ),
]


# kanál na stránce Hry zdarma
FREEGAMES_FIELDS = [
    ChannelField(
        "freegames", "📺 Kanál", "sem chodí denní přehled nových her zdarma",
        "přehled her zdarma se neposílá (příkaz /freegames funguje dál)",
    ),
]

# kanály na stránce Nováčci
NEWCOMER_FIELDS = [
    ChannelField(
        "welcome", "🚪 Uvítání", "kanál pro uvítání nových členů a rozloučení",
        "uvítání ani rozloučení se neposílají",
    ),
    ChannelField(
        "rules", "📜 Pravidla", "volitelné · kanál, na který odkazuje tlačítko Pravidla",
        "karta bude bez tlačítka Pravidla", optional=True, needs_send=False,
    ),
]


@dataclass(frozen=True)
class Toggle:
    key: str
    emoji: str
    label: str
    hint: str


MESSAGE_TOGGLES = [
    Toggle("morning.enabled", "🌅", "Ranní zpráva", "9:00 · ranní pozdrav a verš dne, o svátcích tematické přání"),
    Toggle("evening.enabled", "🌙", "Večerní zpráva", "22:00 · verš na dobrou noc"),
    Toggle("weekly.enabled", "📊", "Nedělní souhrn", "19:00 · nejaktivnější hráči a počet získaných XP"),
    Toggle("seasonal.enabled", "🎄", "Svátky", "Vánoce, Velikonoce, Letnice… místo běžného ranního pozdravu"),
]

FREEGAMES_TOGGLE = Toggle("freegames.enabled", "🎁", "Denní přehled", "20:10 · jen nové hry, žádné opakování")
QUIET_TOGGLE = Toggle("blessings.quiet_hours", "🌙", "Noční klid", "22:00–8:00 · bez požehnání ke hrám")
WELCOME_TOGGLE = Toggle("welcome.enabled", "👋", "Uvítací karta", "přivítá každého nováčka kartou s jeho avatarem · označí pouze nového člena")
GOODBYE_TOGGLE = Toggle("welcome.goodbye", "🚶", "Rozloučení", "krátká zpráva bez označení, když někdo odejde")
GUARD_TOGGLE = Toggle(
    "guard.enabled", "🛡️", "Ochrana proti spamu",
    "spam do víc kanálů naráz a záplavy zpráv · jasné případy vyřeší sám, hlásí do logu",
)
# co ochrana potřebuje, aby mohla zasáhnout (bez toho jen hlásí); vyhazovat jen kvůli tlačítku v hlášení
GUARD_NEEDS = ("moderate_members", "manage_messages", "ban_members")

USER_TOGGLES = [
    Toggle("levelup", "🎉", "Oznámení levelu", "pošle oznámení do kanálu při dosažení nového levelu"),
]

BLESSING_MODES = {
    "daily": ("1× denně na hráče", "doporučeno · méně zpráv v kanálu"),
    "every": ("Při každé hře", "nejvýš 1× za hodinu na stejnou hru"),
    "digest": ("Jen večerní souhrn", "ve 22:00 jedna zpráva, kdo co hrál"),
    "off": ("Vypnuto", "žádná požehnání ke hrám"),
}
TONES = {
    "cisty": ("Čistý", "bez sprostých slov"),
    "drsny": ("Drsný", "sarkasmus a občas i sprosté slovo"),
}
DAILY_CAPS = [5, 10, 15, 25, 50, 0]  # 0 = bez limitu

PAGES = {
    "kanaly": ("Kanály", "📺"),
    "zpravy": ("Zprávy", "🔔"),
    "hry": ("Požehnání ke hrám", "🎮"),
    "hryzdarma": ("Hry zdarma", "🎁"),
    "novacci": ("Nováčci", "👋"),
}


# ──────────────────────────────────────────────────────────────────────────────
#  Kontrola
# ──────────────────────────────────────────────────────────────────────────────
def _channel_used(bot: JesusBot, guild_id: int, kind: str) -> bool:
    s = bot.settings
    if kind == "blessing":
        return any(s.guild(guild_id, t.key) for t in MESSAGE_TOGGLES) or (
            s.guild(guild_id, "blessings.mode") != "off"
        )
    if kind == "freegames":
        return bool(s.guild(guild_id, "freegames.enabled"))
    if kind == "welcome":
        return bool(s.guild(guild_id, "welcome.enabled") or s.guild(guild_id, "welcome.goodbye"))
    if kind == "rules":
        return bool(s.guild(guild_id, "welcome.enabled"))
    return True


def setup_checks(bot: JesusBot, guild: discord.Guild) -> List[str]:
    """Co v nastavení chybí nebo čemu brání oprávnění. Prázdný seznam = vše v pořádku."""
    s = bot.settings
    issues: List[str] = []
    for f in CHANNEL_FIELDS + FREEGAMES_FIELDS + NEWCOMER_FIELDS:
        used = _channel_used(bot, guild.id, f.kind)
        cid = s.channel_id(guild.id, f.kind)
        if cid is None:
            fallback = bot.guild_channel(guild, f.kind)  # kanál podle jména z v2
            if fallback is not None:
                issues.append(f"-# {f.label}: používám {fallback.mention} podle názvu z verze 2. Vyber ho zde, aby nastavení fungovalo i po přejmenování.")
                missing = missing_channel_permissions(fallback)
                if missing:
                    issues.append(f"⚠️ {f.label}: v {fallback.mention} bot potřebuje tato oprávnění: {', '.join(missing)}.")
            elif used:
                issues.append(f"-# {f.label}: není vybraný – {f.missing}." if f.optional else f"⚠️ {f.label}: kanál není vybraný – {f.missing}.")
            continue
        channel = guild.get_channel(cid)
        if channel is None:
            if used or not f.optional:
                issues.append(f"⚠️ {f.label}: kanál už neexistuje – vyber jiný.")
            continue
        missing = missing_channel_permissions(channel) if f.needs_send else []
        if missing and used:
            issues.append(f"⚠️ {f.label}: v {channel.mention} bot potřebuje tato oprávnění: {', '.join(missing)}.")
        elif f.kind == "welcome" and used and find_banner(calendar.today()) is not None and guild.me is not None \
                and not channel.permissions_for(guild.me).attach_files:
            issues.append(f"-# {f.label}: bot v {channel.mention} nesmí přikládat soubory – karta bude bez obrázku.")

    rid = s.role_id(guild.id, "roles.join")
    if rid is not None:
        problem = join_role_problem(guild, guild.get_role(rid))
        if problem:
            issues.append(f"⚠️ 👋 Role pro nováčky: {problem}")

    issues += guard_checks(bot, guild)

    ping = s.role_id(guild.id, "freegames.role")
    if ping is not None and s.guild(guild.id, "freegames.enabled"):
        role = guild.get_role(ping)
        channel = bot.guild_channel(guild, "freegames")
        if role is None:
            issues.append("⚠️ 🎁 Role k označení: role už neexistuje – vyber jinou, nebo ji zruš.")
        elif channel is not None and guild.me is not None and not getattr(role, "mentionable", True) \
                and not channel.permissions_for(guild.me).mention_everyone:
            issues.append(
                f"⚠️ 🎁 Role k označení: {role.mention} nejde označit – zapni u ní „Povolit všem @zmínit tuto roli“, "
                "nebo dej botovi v kanálu oprávnění Zmínit @everyone."
            )
    return issues


def guard_checks(bot: JesusBot, guild: discord.Guild) -> List[str]:
    """Ochrana proti spamu: oprávnění bota, kam jdou hlášení a jestli jde označit moderátory."""
    s = bot.settings
    if not s.guild(guild.id, "guard.enabled"):
        return []
    issues: List[str] = []
    me = guild.me
    perms = me.guild_permissions if me is not None else discord.Permissions.none()
    missing = [DANGEROUS_PERMISSIONS[p] for p in GUARD_NEEDS if not getattr(perms, p, False)]
    if missing:
        issues.append(f"⚠️ 🛡️ Ochrana proti spamu: bot nemá oprávnění {', '.join(missing)} – bez nich spam jen nahlásí.")
    elif not perms.kick_members:
        issues.append("-# 🛡️ Ochrana proti spamu: tlačítko Vyhodit v hlášení bude fungovat, až bot dostane oprávnění vyhazovat členy.")
    log_channel = guild.get_channel(s.channel_id(guild.id, "log") or 0)
    if log_channel is None:
        issues.append("-# 🛡️ Ochrana proti spamu: bez kanálu 🛠️ Log pro správce zasáhne potichu, bez hlášení.")
    rid = s.role_id(guild.id, "roles.moderator")
    if rid is not None:
        role = guild.get_role(rid)
        if role is None:
            issues.append("⚠️ 👮 Role moderátorů: role už neexistuje – vyber jinou, nebo ji zruš.")
        elif log_channel is not None and me is not None and not getattr(role, "mentionable", True) \
                and not log_channel.permissions_for(me).mention_everyone:
            issues.append(
                f"⚠️ 👮 Role moderátorů: {role.mention} nejde označit – zapni u ní „Povolit všem @zmínit tuto roli“, "
                "nebo dej botovi v logu oprávnění Zmínit @everyone."
            )
    return issues


# ──────────────────────────────────────────────────────────────────────────────
#  Stavební kostky
# ──────────────────────────────────────────────────────────────────────────────
def _toggle_section(toggle: Toggle, on: bool, callback: Callback) -> discord.ui.Section:
    button = discord.ui.Button(
        label="Zapnuto" if on else "Vypnuto",
        style=discord.ButtonStyle.success if on else discord.ButtonStyle.secondary,
    )
    button.callback = callback
    return discord.ui.Section(f"**{toggle.emoji} {toggle.label}**\n-# {toggle.hint}", accessory=button)


def _select(options: List[discord.SelectOption], callback: Callback, placeholder: str) -> discord.ui.ActionRow:
    sel: discord.ui.Select = discord.ui.Select(options=options, placeholder=placeholder, min_values=1, max_values=1)
    sel.callback = callback
    return discord.ui.ActionRow(sel)


def _header(title: str, subtitle: str, notice: Optional[str]) -> discord.ui.TextDisplay:
    text = f"## {title}\n-# {subtitle}"
    if notice:
        text += f"\n\n{notice}"
    return discord.ui.TextDisplay(text)


# ──────────────────────────────────────────────────────────────────────────────
#  Panel správce
# ──────────────────────────────────────────────────────────────────────────────
class SettingsPanel(discord.ui.LayoutView):
    def __init__(self, bot: JesusBot, guild: discord.Guild, page: str = "kanaly", notice: Optional[str] = None) -> None:
        super().__init__(timeout=PANEL_TIMEOUT)
        self.bot = bot
        self.guild = guild
        self.page = page if page in PAGES else "kanaly"

        label = PAGES[self.page][0]
        container = discord.ui.Container(accent_colour=Colors.GOLD)
        container.add_item(_header(
            f"⚙️ Nastavení Ježíš Bota · {label.lower()}",
            "Změny se ukládají automaticky. Tento panel vidíš jen ty.",
            notice,
        ))
        container.add_item(discord.ui.Separator())
        for item in getattr(self, f"_page_{self.page}")():
            container.add_item(item)
        container.add_item(discord.ui.Separator())
        checks = setup_checks(bot, guild)
        container.add_item(discord.ui.TextDisplay(
            "### Kontrola\n" + "\n".join(checks) if checks else "✅ Vše je nastavené a bot má potřebná oprávnění."
        ))
        self.add_item(container)

        nav = discord.ui.ActionRow()
        for key, (title, emoji) in PAGES.items():
            current = key == self.page
            b = discord.ui.Button(
                label=title, emoji=emoji, disabled=current,
                style=discord.ButtonStyle.primary if current else discord.ButtonStyle.secondary,
            )
            b.callback = self._goto(key)
            nav.add_item(b)
        self.add_item(nav)

    # ── stránky ──
    def _page_kanaly(self) -> Iterator[discord.ui.Item]:
        for f in CHANNEL_FIELDS:
            yield from self._channel_picker(f)
        s = self.bot.settings
        yield _toggle_section(GUARD_TOGGLE, bool(s.guild(self.guild.id, GUARD_TOGGLE.key)), self._on_toggle(GUARD_TOGGLE))
        rid = s.role_id(self.guild.id, "roles.moderator")
        current = self.guild.get_role(rid) if rid else None
        yield discord.ui.TextDisplay(
            "**👮 Role moderátorů** · volitelné · bot ji označí v logu, jen když ochrana zasáhne\n"
            "-# Členy s touto rolí ochrana nehlídá. Bot tuto roli nikomu nepřiděluje."
        )
        mod_sel = discord.ui.RoleSelect(
            placeholder="Nikoho neoznačovat", min_values=0, max_values=1,
            default_values=[discord.Object(current.id, type=discord.Role)] if current is not None else [],
        )
        mod_sel.callback = self._on_mod_role(mod_sel)
        yield discord.ui.ActionRow(mod_sel)
        send = discord.ui.Button(label="Poslat poslední novinky", emoji="📣", style=discord.ButtonStyle.secondary)
        send.callback = self._on_send_news
        yield discord.ui.ActionRow(send)
        yield discord.ui.TextDisplay("-# Kanál pro hry zdarma je na stránce 🎁 Hry zdarma, pro uvítání a pravidla na 👋 Nováčci.")

    def _page_zpravy(self) -> Iterator[discord.ui.Item]:
        yield discord.ui.TextDisplay(
            "-# Ranní, večerní a nedělní zprávy jdou do kanálu 🙏 Požehnání a zprávy. Hry zdarma mají svou stránku 🎁."
        )
        for t in MESSAGE_TOGGLES:
            yield _toggle_section(t, bool(self.bot.settings.guild(self.guild.id, t.key)), self._on_toggle(t))

    def _page_hry(self) -> Iterator[discord.ui.Item]:
        s = self.bot.settings
        gid = self.guild.id
        mode = s.guild(gid, "blessings.mode")
        yield discord.ui.TextDisplay("**🎮 Četnost požehnání ke hrám**")
        yield _select(
            [discord.SelectOption(label=lbl, value=k, description=desc, default=k == mode) for k, (lbl, desc) in BLESSING_MODES.items()],
            self._on_choice("blessings.mode", lambda v: v, lambda v: BLESSING_MODES[v][0]),
            "Vyber režim…",
        )
        tone = s.guild(gid, "tone")
        yield discord.ui.TextDisplay("**🗣️ Tón hlášek**\n-# Čistý režim je bez vulgarit. Drsný přidává ostřejší humor a sprostá slova.")
        yield _select(
            [discord.SelectOption(label=lbl, value=k, description=desc, default=k == tone) for k, (lbl, desc) in TONES.items()],
            self._on_choice("tone", lambda v: v, lambda v: TONES[v][0]),
            "Vyber tón…",
        )
        cap = int(s.guild(gid, "blessings.daily_cap") or 0)
        caps = DAILY_CAPS if cap in DAILY_CAPS else sorted([c for c in DAILY_CAPS if c] + [cap]) + [0]
        yield discord.ui.TextDisplay("**🔢 Denní limit na server**\n-# Maximální počet požehnání ke hrám za den.")
        yield _select(
            [discord.SelectOption(label=self._cap_label(c), value=str(c), default=c == cap) for c in caps],
            self._on_choice("blessings.daily_cap", int, lambda v: self._cap_label(int(v))),
            "Vyber limit…",
        )
        yield _toggle_section(QUIET_TOGGLE, bool(s.guild(gid, QUIET_TOGGLE.key)), self._on_toggle(QUIET_TOGGLE))

    def _page_hryzdarma(self) -> Iterator[discord.ui.Item]:
        s = self.bot.settings
        gid = self.guild.id
        yield _toggle_section(FREEGAMES_TOGGLE, bool(s.guild(gid, FREEGAMES_TOGGLE.key)), self._on_toggle(FREEGAMES_TOGGLE))
        for f in FREEGAMES_FIELDS:
            yield from self._channel_picker(f)
        chosen = server_platforms(s.guild(gid, "freegames.platforms"))
        yield discord.ui.TextDisplay("**🛒 Obchody** · z nichž bot posílá nabídky (platí i pro /freegames na tomto serveru)")
        sel: discord.ui.Select = discord.ui.Select(
            options=[discord.SelectOption(label=platform_label(p), value=p, default=p in chosen) for p in PLATFORMS],
            placeholder="Vyber obchody…", min_values=1, max_values=len(PLATFORMS),
        )
        sel.callback = self._on_platforms(sel)
        yield discord.ui.ActionRow(sel)

        rid = s.role_id(gid, "freegames.role")
        current = self.guild.get_role(rid) if rid else None
        yield discord.ui.TextDisplay(
            "**🔔 Role k označení** · volitelné · bot ji označí jen u nových her\n"
            "-# Bez výběru nikoho neoznačí. Bot tuto roli nepřiděluje. Členové si ji mohou vybrat sami, například přes Kanály a role."
        )
        role_sel = discord.ui.RoleSelect(
            placeholder="Nikoho neoznačovat", min_values=0, max_values=1,
            default_values=[discord.Object(current.id, type=discord.Role)] if current is not None else [],
        )
        role_sel.callback = self._on_ping_role(role_sel)
        yield discord.ui.ActionRow(role_sel)
        yield discord.ui.TextDisplay("-# 🔜 Hry, které budou zdarma brzy (Epic), se zobrazí pouze v přehledu, nikoli v samostatné zprávě.")

    def _page_novacci(self) -> Iterator[discord.ui.Item]:
        rid = self.bot.settings.role_id(self.guild.id, "roles.join")
        current = self.guild.get_role(rid) if rid else None
        yield discord.ui.TextDisplay(
            "**👋 Role pro nováčky** · volitelné · bot ji přidělí novým členům\n"
            "-# Bot jiné role nepřiděluje ani nevytváří. Role nesmí mít správcovská oprávnění a musí být "
            "v seznamu rolí níže než role bota. Když má server zapnuté ověření pravidel, dostane ji nováček "
            "až po jejich odsouhlasení."
        )
        sel = discord.ui.RoleSelect(
            placeholder="Bez role pro nové členy", min_values=0, max_values=1,
            default_values=[discord.Object(current.id, type=discord.Role)] if current is not None else [],
        )
        sel.callback = self._on_join_role(sel)
        yield discord.ui.ActionRow(sel)
        yield discord.ui.Separator(visible=False)

        s = self.bot.settings
        gid = self.guild.id
        yield _toggle_section(WELCOME_TOGGLE, bool(s.guild(gid, WELCOME_TOGGLE.key)), self._on_toggle(WELCOME_TOGGLE))
        for f in NEWCOMER_FIELDS:
            yield from self._channel_picker(f)
        yield _toggle_section(GOODBYE_TOGGLE, bool(s.guild(gid, GOODBYE_TOGGLE.key)), self._on_toggle(GOODBYE_TOGGLE))

        yield discord.ui.TextDisplay("-# Uvítací text je stejný na všech serverech. Jeho podobu si můžeš prohlédnout v náhledu.")
        preview = discord.ui.Button(label="Náhled uvítání", emoji="👀", style=discord.ButtonStyle.secondary)
        preview.callback = self._on_preview
        yield discord.ui.ActionRow(preview)

    def _channel_picker(self, f: ChannelField) -> Iterator[discord.ui.Item]:
        yield discord.ui.TextDisplay(f"**{f.label}** · {f.hint}")
        current = self.guild.get_channel(self.bot.settings.channel_id(self.guild.id, f.kind) or 0)
        sel = discord.ui.ChannelSelect(
            channel_types=[discord.ChannelType.text, discord.ChannelType.news],
            placeholder="Vyber kanál…" if not f.optional else "Nepovinné – vyber kanál…",
            min_values=0, max_values=1,
            default_values=[discord.Object(current.id, type=discord.abc.GuildChannel)] if current is not None else [],
        )
        sel.callback = self._on_channel(f, sel)
        yield discord.ui.ActionRow(sel)

    @staticmethod
    def _cap_label(cap: int) -> str:
        return f"{cap} za den" if cap else "Bez limitu"

    # ── reakce ──
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.guild is None or not interaction.permissions.manage_guild:
            await respond_error(interaction, "Nastavení smí měnit jen správci serveru.")
            return False
        return True

    async def _rerender(self, interaction: discord.Interaction, *, page: Optional[str] = None, notice: Optional[str] = None) -> None:
        guild = interaction.guild or self.guild
        view = SettingsPanel(self.bot, guild, page or self.page, notice)
        self.stop()
        await interaction.response.edit_message(view=view)

    def _goto(self, page: str) -> Callback:
        async def callback(interaction: discord.Interaction) -> None:
            await self._rerender(interaction, page=page)

        return callback

    def _on_channel(self, f: ChannelField, sel: discord.ui.ChannelSelect) -> Callback:
        async def callback(interaction: discord.Interaction) -> None:
            value = sel.values[0].id if sel.values else None
            await self.bot.settings.set_guild(self.guild.id, f"channel.{f.kind}", value)
            log.info("Nastavení %s: channel.%s = %s (%s)", self.guild.id, f.kind, value, interaction.user.id)
            notice = f"-# ✅ {f.label}: <#{value}>" if value else f"-# ✅ {f.label}: zrušeno"
            await self._rerender(interaction, notice=notice)
            news = self.bot.get_cog("News")
            if f.kind == "news" and value and news is not None:
                await news.announce(self.guild)  # novinky čekaly na kanál – vyjdou hned

        return callback

    def _on_toggle(self, t: Toggle) -> Callback:
        async def callback(interaction: discord.Interaction) -> None:
            value = not bool(self.bot.settings.guild(self.guild.id, t.key))
            await self.bot.settings.set_guild(self.guild.id, t.key, value)
            log.info("Nastavení %s: %s = %s (%s)", self.guild.id, t.key, value, interaction.user.id)
            await self._rerender(interaction, notice=f"-# ✅ {t.label}: {'zapnuto' if value else 'vypnuto'}")

        return callback

    def _on_choice(self, key: str, convert: Callable[[str], Any], describe: Callable[[str], str]) -> Callback:
        async def callback(interaction: discord.Interaction) -> None:
            raw = (interaction.data or {}).get("values", [None])[0]  # type: ignore[union-attr]
            if raw is None:
                await self._rerender(interaction)
                return
            await self.bot.settings.set_guild(self.guild.id, key, convert(str(raw)))
            log.info("Nastavení %s: %s = %s (%s)", self.guild.id, key, raw, interaction.user.id)
            await self._rerender(interaction, notice=f"-# ✅ Uloženo: {describe(str(raw))}")

        return callback

    def _on_platforms(self, sel: discord.ui.Select) -> Callback:
        async def callback(interaction: discord.Interaction) -> None:
            chosen = [p for p in PLATFORMS if p in sel.values]
            value = None if not chosen or len(chosen) == len(PLATFORMS) else chosen
            await self.bot.settings.set_guild(self.guild.id, "freegames.platforms", value)
            log.info("Nastavení %s: freegames.platforms = %s (%s)", self.guild.id, value, interaction.user.id)
            label = "všechny obchody" if value is None else ", ".join(platform_label(p) for p in chosen)
            await self._rerender(interaction, notice=f"-# ✅ Hry zdarma: {label}")

        return callback

    def _on_ping_role(self, sel: discord.ui.RoleSelect) -> Callback:
        async def callback(interaction: discord.Interaction) -> None:
            role = sel.values[0] if sel.values else None
            if role is not None and (role.is_default() or role.managed):
                await self._rerender(interaction, notice="❌ Tuto roli nelze použít k označování. Vyber roli, kterou si členové mohou zvolit sami.")
                return
            await self.bot.settings.set_guild(self.guild.id, "freegames.role", role.id if role else None)
            log.info("Nastavení %s: freegames.role = %s (%s)", self.guild.id, role.id if role else None, interaction.user.id)
            notice = (
                f"-# ✅ U nových her bot označí {role.mention}." if role else "-# ✅ U her zdarma bot nikoho neoznačí."
            )
            await self._rerender(interaction, notice=notice)

        return callback

    def _on_mod_role(self, sel: discord.ui.RoleSelect) -> Callback:
        async def callback(interaction: discord.Interaction) -> None:
            role = sel.values[0] if sel.values else None
            if role is not None and (role.is_default() or role.managed):
                await self._rerender(interaction, notice="❌ Tuto roli nelze použít. Vyber roli, kterou mají moderátoři.")
                return
            await self.bot.settings.set_guild(self.guild.id, "roles.moderator", role.id if role else None)
            log.info("Nastavení %s: roles.moderator = %s (%s)", self.guild.id, role.id if role else None, interaction.user.id)
            notice = (
                f"-# ✅ V hlášeních ochrany bot označí {role.mention}." if role
                else "-# ✅ V hlášeních ochrany bot nikoho neoznačí."
            )
            await self._rerender(interaction, notice=notice)

        return callback

    async def _on_send_news(self, interaction: discord.Interaction) -> None:
        news = self.bot.get_cog("News")
        try:
            channel = await news.send_latest(self.guild) if news is not None else None
        except discord.HTTPException as e:
            log.warning("Ruční odeslání novinek na %s selhalo: %s", self.guild.id, e)
            channel = None
        notice = (
            f"-# ✅ 📣 Poslední novinky byly odeslány do {channel.mention}." if channel is not None
            else "❌ Novinky se nepodařilo odeslat. Vyber kanál 📣 Novinky a zkontroluj oprávnění bota."
        )
        await self._rerender(interaction, notice=notice)

    async def _on_preview(self, interaction: discord.Interaction) -> None:
        member = interaction.user
        if not isinstance(member, discord.Member):
            await respond_error(interaction, "Náhled je dostupný pouze na serveru.")
            return
        notice = discord.ui.TextDisplay("-# 👀 Náhled uvítací karty (bez označení):")
        view, files = build_welcome(self.bot, member, before=[notice])
        await interaction.response.send_message(view=view, files=files, ephemeral=True)

    def _on_join_role(self, sel: discord.ui.RoleSelect) -> Callback:
        async def callback(interaction: discord.Interaction) -> None:
            role = sel.values[0] if sel.values else None
            if role is not None:
                unsafe = unsafe_join_role(self.guild, role)
                if unsafe:
                    await self._rerender(interaction, notice=f"❌ {unsafe}")
                    return
            await self.bot.settings.set_guild(self.guild.id, "roles.join", role.id if role else None)
            log.info("Nastavení %s: roles.join = %s (%s)", self.guild.id, role.id if role else None, interaction.user.id)
            notice = (
                f"-# ✅ Nováčci dostanou roli {role.mention}." if role
                else "-# ✅ Role pro nováčky byla odebrána z nastavení. Bot už ji nebude přidělovat."
            )
            await self._rerender(interaction, notice=notice)

        return callback


# ──────────────────────────────────────────────────────────────────────────────
#  Soukromí člena
# ──────────────────────────────────────────────────────────────────────────────
class PrivacyPanel(discord.ui.LayoutView):
    def __init__(self, bot: JesusBot, user_id: int, notice: Optional[str] = None) -> None:
        super().__init__(timeout=PANEL_TIMEOUT)
        self.bot = bot
        self.user_id = user_id
        container = discord.ui.Container(accent_colour=Colors.INFO)
        container.add_item(_header(
            "🔒 Tvoje soukromí",
            "Nastavení platí na všech serverech, kde Ježíš Bot působí. Tento panel vidíš jen ty.",
            notice,
        ))
        container.add_item(discord.ui.Separator())
        for t in USER_TOGGLES:
            container.add_item(_toggle_section(t, bool(bot.settings.user(user_id, t.key)), self._on_toggle(t)))
        container.add_item(discord.ui.Separator())
        container.add_item(discord.ui.TextDisplay(
            "-# Odehrané hodiny se počítají všem, kdo hrají. Požehnání ke hrám nastavuje správce serveru."
        ))
        self.add_item(container)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.user_id

    def _on_toggle(self, t: Toggle) -> Callback:
        async def callback(interaction: discord.Interaction) -> None:
            value = not bool(self.bot.settings.user(self.user_id, t.key))
            await self.bot.settings.set_user(self.user_id, t.key, value)
            view = PrivacyPanel(self.bot, self.user_id, f"-# ✅ {t.label}: {'zapnuto' if value else 'vypnuto'}")
            self.stop()
            await interaction.response.edit_message(view=view)

        return callback


# ──────────────────────────────────────────────────────────────────────────────
#  Příkazy
# ──────────────────────────────────────────────────────────────────────────────
class SetupPanel(commands.Cog):
    def __init__(self, bot: JesusBot) -> None:
        self.bot = bot

    @app_commands.command(name="nastaveni", description="Nastavení bota na serveru – kanály, zprávy, požehnání a uvítání (pro správce)")
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.guild_only()
    async def nastaveni(self, interaction: discord.Interaction) -> None:
        assert interaction.guild is not None
        if not interaction.permissions.manage_guild:
            await respond_error(interaction, "Nastavení smí měnit jen správci serveru.")
            return
        await interaction.response.send_message(view=SettingsPanel(self.bot, interaction.guild), ephemeral=True)

    @app_commands.command(name="soukromi", description="Tvoje nastavení – oznámení nového levelu")
    async def soukromi(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(view=PrivacyPanel(self.bot, interaction.user.id), ephemeral=True)


async def setup(bot: JesusBot) -> None:
    await bot.add_cog(SetupPanel(bot))
