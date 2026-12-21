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
from ..core.permissions import join_role_problem, missing_channel_permissions, unsafe_join_role
from ..core.ui import Colors, respond_error, truncate
from ..services.freegames import PLATFORMS
from .freegames import platform_label, server_platforms
from .welcome import WELCOME_MAX, build_welcome, clean_welcome_text, default_welcome_text, find_banner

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
        "news", "📣 Novinky", "nepovinné · co je v botovi nového, po každé aktualizaci · nikoho neoznačí",
        "novinky o botovi se neposílají", optional=True,
    ),
    ChannelField(
        "log", "🛠️ Log pro správce", "nepovinné · hlášení o problémech a aktualizacích",
        "hlášení chodí vlastníkovi bota do soukromé zprávy", optional=True,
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
        "welcome", "🚪 Uvítání", "sem přijde uvítací karta a rozloučení",
        "uvítání ani rozloučení se neposílají",
    ),
    ChannelField(
        "rules", "📜 Pravidla", "nepovinné · kam vede tlačítko Pravidla na uvítací kartě",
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
    Toggle("morning.enabled", "🌅", "Ranní zpráva", "9:00 · pozdrav a verš dne, o svátcích sváteční přání"),
    Toggle("evening.enabled", "🌙", "Večerní zpráva", "22:00 · verš na dobrou noc"),
    Toggle("weekly.enabled", "📊", "Nedělní souhrn", "19:00 · kdo nejvíc hrál a kolik XP padlo"),
    Toggle("seasonal.enabled", "🎄", "Svátky", "Vánoce, Velikonoce, Letnice… místo běžného ranního pozdravu"),
]

FREEGAMES_TOGGLE = Toggle("freegames.enabled", "🎁", "Denní přehled", "20:10 · jen nové hry, žádné opakování")
QUIET_TOGGLE = Toggle("blessings.quiet_hours", "🌙", "Noční klid", "22:00–8:00 žádná požehnání ke hrám")
WELCOME_TOGGLE = Toggle("welcome.enabled", "👋", "Uvítací karta", "přivítá každého nováčka kartou s jeho avatarem · označí jen jeho")
GOODBYE_TOGGLE = Toggle("welcome.goodbye", "🚶", "Rozloučení", "krátká zpráva bez označení, když někdo odejde")

USER_TOGGLES = [
    Toggle("blessings", "🙏", "Požehnání ke hrám", "bot ti popřeje, když začneš hrát"),
    Toggle("tracking", "🎮", "Sledování her", "počítá odehrané hodiny pro profil a žebříčky"),
    Toggle("levelup", "🎉", "Oznámení levelu", "oznámí v kanálu, když dosáhneš nového levelu"),
]

BLESSING_MODES = {
    "daily": ("1× denně na hráče", "doporučeno · nikoho nezahltí"),
    "every": ("Při každé hře", "nejvýš 1× za hodinu na stejnou hru"),
    "digest": ("Jen večerní souhrn", "ve 22:00 jedna zpráva, kdo co hrál"),
    "off": ("Vypnuto", "žádná požehnání ke hrám"),
}
TONES = {
    "cisty": ("Čistý", "bez sprostých slov"),
    "drsny": ("Drsný", "jako ve v2 · občas od plic"),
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
                issues.append(f"-# {f.label}: používám {fallback.mention} podle názvu z v2. Vyber ho tady, ať to vydrží i přejmenování.")
                missing = missing_channel_permissions(fallback)
                if missing:
                    issues.append(f"⚠️ {f.label}: v {fallback.mention} bot potřebuje {', '.join(missing)}.")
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
            issues.append(f"⚠️ {f.label}: v {channel.mention} bot potřebuje {', '.join(missing)}.")
        elif f.kind == "welcome" and used and find_banner(calendar.today()) is not None and guild.me is not None \
                and not channel.permissions_for(guild.me).attach_files:
            issues.append(f"-# {f.label}: bot v {channel.mention} nesmí přikládat soubory – karta bude bez obrázku.")

    rid = s.role_id(guild.id, "roles.join")
    if rid is not None:
        problem = join_role_problem(guild, guild.get_role(rid))
        if problem:
            issues.append(f"⚠️ 👋 Role pro nováčky: {problem}")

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
            "Změny se ukládají hned po výběru. Tuto zprávu vidíš jen ty.",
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
        send = discord.ui.Button(label="Poslat nejnovější novinky", emoji="📣", style=discord.ButtonStyle.secondary)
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
        yield discord.ui.TextDisplay("**🎮 Kdy požehnat, když někdo začne hrát**")
        yield _select(
            [discord.SelectOption(label=lbl, value=k, description=desc, default=k == mode) for k, (lbl, desc) in BLESSING_MODES.items()],
            self._on_choice("blessings.mode", lambda v: v, lambda v: BLESSING_MODES[v][0]),
            "Vyber režim…",
        )
        tone = s.guild(gid, "tone")
        yield discord.ui.TextDisplay("**🗣️ Tón hlášek**\n-# Čistý tón používá jen slušné hlášky, drsný přidá i ty od plic.")
        yield _select(
            [discord.SelectOption(label=lbl, value=k, description=desc, default=k == tone) for k, (lbl, desc) in TONES.items()],
            self._on_choice("tone", lambda v: v, lambda v: TONES[v][0]),
            "Vyber tón…",
        )
        cap = int(s.guild(gid, "blessings.daily_cap") or 0)
        caps = DAILY_CAPS if cap in DAILY_CAPS else sorted([c for c in DAILY_CAPS if c] + [cap]) + [0]
        yield discord.ui.TextDisplay("**🔢 Denní limit na server**\n-# Kolik požehnání ke hrám bot za den nejvýš pošle.")
        yield _select(
            [discord.SelectOption(label=self._cap_label(c), value=str(c), default=c == cap) for c in caps],
            self._on_choice("blessings.daily_cap", int, lambda v: self._cap_label(int(v))),
            "Vyber limit…",
        )
        yield _toggle_section(QUIET_TOGGLE, bool(s.guild(gid, QUIET_TOGGLE.key)), self._on_toggle(QUIET_TOGGLE))
        yield discord.ui.TextDisplay("-# Každý člen si požehnání může vypnout sám příkazem /soukromi.")

    def _page_hryzdarma(self) -> Iterator[discord.ui.Item]:
        s = self.bot.settings
        gid = self.guild.id
        yield _toggle_section(FREEGAMES_TOGGLE, bool(s.guild(gid, FREEGAMES_TOGGLE.key)), self._on_toggle(FREEGAMES_TOGGLE))
        for f in FREEGAMES_FIELDS:
            yield from self._channel_picker(f)
        chosen = server_platforms(s.guild(gid, "freegames.platforms"))
        yield discord.ui.TextDisplay("**🛒 Obchody** · ze kterých posílat hry (platí i pro /freegames na tomhle serveru)")
        sel: discord.ui.Select = discord.ui.Select(
            options=[discord.SelectOption(label=platform_label(p), value=p, default=p in chosen) for p in PLATFORMS],
            placeholder="Vyber obchody…", min_values=1, max_values=len(PLATFORMS),
        )
        sel.callback = self._on_platforms(sel)
        yield discord.ui.ActionRow(sel)

        rid = s.role_id(gid, "freegames.role")
        current = self.guild.get_role(rid) if rid else None
        yield discord.ui.TextDisplay(
            "**🔔 Role k označení** · nepovinné · bot ji označí jen u nových her\n"
            "-# Bez výběru nikoho neoznačí. Roli bot nikomu nedává – lidi si ji berou sami (třeba přes Kanály a role)."
        )
        role_sel = discord.ui.RoleSelect(
            placeholder="Nikoho neoznačovat", min_values=0, max_values=1,
            default_values=[discord.Object(current.id, type=discord.Role)] if current is not None else [],
        )
        role_sel.callback = self._on_ping_role(role_sel)
        yield discord.ui.ActionRow(role_sel)
        yield discord.ui.TextDisplay("-# 🔜 Hry, které budou zdarma brzy (Epic), jsou jen řádek v přehledu – samostatně nechodí.")

    def _page_novacci(self) -> Iterator[discord.ui.Item]:
        rid = self.bot.settings.role_id(self.guild.id, "roles.join")
        current = self.guild.get_role(rid) if rid else None
        yield discord.ui.TextDisplay(
            "**👋 Role pro nováčky** · nepovinné · bot ji dá každému, kdo se nově připojí\n"
            "-# Jinou roli bot nedává ani nevytváří. Role nesmí mít správcovská oprávnění a musí být "
            "v seznamu rolí níž než role bota. Když má server zapnuté ověření pravidel, dostane ji nováček "
            "až po jejich odsouhlasení."
        )
        sel = discord.ui.RoleSelect(
            placeholder="Žádná role – nováčci nic nedostanou", min_values=0, max_values=1,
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

        custom = s.guild_is_set(gid, "welcome.message")
        text = str(s.guild(gid, "welcome.message") or default_welcome_text())
        quoted = "\n".join(f"> {line}" if line.strip() else ">" for line in truncate(text, 300).splitlines())
        yield discord.ui.TextDisplay(
            f"**✏️ Text uvítání** · {'vlastní' if custom else 'výchozí'}\n{quoted}\n"
            "-# `{user}` = označení nováčka, `{server}` = název serveru"
        )
        edit = discord.ui.Button(label="Upravit text", emoji="✏️", style=discord.ButtonStyle.secondary)
        edit.callback = self._on_edit_welcome
        preview = discord.ui.Button(label="Náhled uvítání", emoji="👀", style=discord.ButtonStyle.secondary)
        preview.callback = self._on_preview
        yield discord.ui.ActionRow(edit, preview)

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
                await self._rerender(interaction, notice="❌ Tuhle roli bot označovat nebude – vyber roli, kterou si lidi berou sami.")
                return
            await self.bot.settings.set_guild(self.guild.id, "freegames.role", role.id if role else None)
            log.info("Nastavení %s: freegames.role = %s (%s)", self.guild.id, role.id if role else None, interaction.user.id)
            notice = (
                f"-# ✅ U nových her bot označí {role.mention}." if role else "-# ✅ U her zdarma bot nikoho neoznačí."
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
            f"-# ✅ 📣 Nejnovější novinky poslány do {channel.mention}." if channel is not None
            else "❌ Novinky nejde poslat – vyber kanál 📣 Novinky a zkontroluj, že do něj bot smí psát."
        )
        await self._rerender(interaction, notice=notice)

    async def _on_edit_welcome(self, interaction: discord.Interaction) -> None:
        current = str(self.bot.settings.guild(self.guild.id, "welcome.message") or default_welcome_text())
        await interaction.response.send_modal(WelcomeTextModal(self, current))

    async def _on_preview(self, interaction: discord.Interaction) -> None:
        member = interaction.user
        if not isinstance(member, discord.Member):
            await respond_error(interaction, "Náhled jde jen na serveru.")
            return
        notice = discord.ui.TextDisplay("-# 👀 Náhled – takhle uvidí uvítání nováček (tady bez označení):")
        view, files = build_welcome(self.bot, member, before=[notice])
        await interaction.response.send_message(view=view, files=files, ephemeral=True)

    async def save_welcome_text(self, interaction: discord.Interaction, raw: Optional[str]) -> None:
        value = clean_welcome_text(raw)
        await self.bot.settings.set_guild(self.guild.id, "welcome.message", value)
        log.info("Nastavení %s: welcome.message = %s (%s)", self.guild.id, "vlastní" if value else "výchozí", interaction.user.id)
        notice = "-# ✅ Text uvítání uložen." if value else "-# ✅ Text uvítání: výchozí."
        try:
            await self._rerender(interaction, notice=notice)
        except discord.HTTPException:
            # panel je starší než 15 min (modal byl dlouho otevřený) – uloženo je, jen ho nejde překreslit
            await respond_error(interaction, "Text je uložený, ale panel už vypršel – otevři `/nastaveni` znovu.")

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
                else "-# ✅ Role pro nováčky zrušena – bot nebude dávat žádnou roli."
            )
            await self._rerender(interaction, notice=notice)

        return callback


class WelcomeTextModal(discord.ui.Modal):
    """Úprava textu uvítací karty. Prázdné pole = výchozí text."""

    def __init__(self, panel: SettingsPanel, current: str) -> None:
        super().__init__(title="Text uvítání", timeout=PANEL_TIMEOUT)
        self.panel = panel
        self.text: discord.ui.TextInput = discord.ui.TextInput(
            style=discord.TextStyle.paragraph, default=current[:WELCOME_MAX], max_length=WELCOME_MAX, required=False,
            placeholder="Jsme rádi, že jsi tu, {user}!",
        )
        self.add_item(discord.ui.Label(
            text="Text pod nadpisem karty",
            description="{user} = označení nováčka, {server} = název serveru · prázdné = výchozí text",
            component=self.text,
        ))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return await self.panel.interaction_check(interaction)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.panel.save_welcome_text(interaction, self.text.value)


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
            "Platí na všech serverech s Ježíš Botem. Tuto zprávu vidíš jen ty.",
            notice,
        ))
        container.add_item(discord.ui.Separator())
        for t in USER_TOGGLES:
            container.add_item(_toggle_section(t, bool(bot.settings.user(user_id, t.key)), self._on_toggle(t)))
        container.add_item(discord.ui.Separator())
        container.add_item(discord.ui.TextDisplay(
            "-# Vypnuté sledování jen zastaví počítání nových hodin – to, co už máš v profilu, zůstane."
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

    @app_commands.command(name="nastaveni", description="Nastavení bota na serveru – kanály, zprávy, požehnání, nováčci (pro adminy)")
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.guild_only()
    async def nastaveni(self, interaction: discord.Interaction) -> None:
        assert interaction.guild is not None
        if not interaction.permissions.manage_guild:
            await respond_error(interaction, "Nastavení smí měnit jen správci serveru.")
            return
        await interaction.response.send_message(view=SettingsPanel(self.bot, interaction.guild), ephemeral=True)

    @app_commands.command(name="soukromi", description="Tvoje soukromí – požehnání ke hrám, sledování her, oznámení levelu")
    async def soukromi(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(view=PrivacyPanel(self.bot, interaction.user.id), ephemeral=True)


async def setup(bot: JesusBot) -> None:
    await bot.add_cog(SetupPanel(bot))
