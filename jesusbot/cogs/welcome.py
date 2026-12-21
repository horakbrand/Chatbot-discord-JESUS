"""Nováčci: volitelná role, uvítací karta a rozloučení (vše v /nastaveni → Nováčci).

Role pro nováčky je JEDINÁ role, kterou bot přiděluje. Žádné role za hraní ani jiné
odměny (v2 je vytvářela a rozdávala sama, v3 to záměrně nedělá).

Uvítací karta (vzor: bot Šafář, src/ui/welcome.ts):
- Components V2: nahoře obrázek z jesusbot/assets/ (v zimě zimní), pod ním text s avatarem
  nováčka, datum a počet lidí, tlačítko 📜 Pravidla,
- označí jen nováčka, nikoho jiného (ani @everyone napsané v textu),
- přijde ve stejnou chvíli jako role: hned po připojení, nebo až po odsouhlasení pravidel,
  když je má server zapnuté,
- při nájezdu (hodně lidí naráz) bot přestane vítat, ať nezahltí kanál.

Rozloučení je krátký text bez označení – člověk už na serveru není.
"""

from __future__ import annotations

import datetime as dt
import logging
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Deque, Dict, Iterable, List, Optional, Set, Tuple

import discord
from discord.ext import commands

from ..core import calendar
from ..core.permissions import join_role_problem
from ..core.settings import GUILD_DEFAULTS
from ..core.ui import Colors, fmt_date, truncate

if TYPE_CHECKING:
    from ..core.bot import JesusBot

log = logging.getLogger(__name__)

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
BANNER_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")

WELCOME_MAX = 600  # délka vlastního textu uvítání (modal i uložení)
BURST_LIMIT = 10  # nejvýš tolik uvítání (a zvlášť rozloučení)…
BURST_WINDOW = 600  # …za 10 minut na server


# ──────────────────────────────────────────────────────────────────────────────
#  Text, obrázek, limit
# ──────────────────────────────────────────────────────────────────────────────
def default_welcome_text() -> str:
    return str(GUILD_DEFAULTS["welcome.message"])


def clean_welcome_text(raw: Optional[str]) -> Optional[str]:
    """Text z modalu → co uložit. None = výchozí text (prázdné pole nebo beze změny)."""
    text = (raw or "").strip()
    if not text or text == default_welcome_text():
        return None
    return text[:WELCOME_MAX]


def render_welcome_text(template: str, mention: str, guild_name: str) -> str:
    """Dosadí {user} a {server}. Jen prosté nahrazení – žádné str.format (bezpečné pro cizí text)."""
    return template.replace("{user}", mention).replace("{server}", discord.utils.escape_markdown(guild_name))


def is_winter(day: dt.date) -> bool:
    """Zimní obrázek od 1. prosince do Tří králů (jako u Šafáře)."""
    return day.month == 12 or (day.month == 1 and day.day <= 6)


def find_banner(day: dt.date, assets_dir: Path = ASSETS_DIR) -> Optional[Path]:
    """Obrázek nahoru do karty: v zimě vitej-zima.*, jinak (a když zimní chybí) vitej.*"""
    names = ["vitej-zima", "vitej"] if is_winter(day) else ["vitej"]
    for name in names:
        for ext in BANNER_EXTENSIONS:
            path = assets_dir / f"{name}{ext}"
            if path.is_file():
                return path
    return None


class Burst:
    """Nejvýš `limit` událostí za `window` sekund na klíč (server). Drží se jen v paměti."""

    def __init__(self, limit: int = BURST_LIMIT, window: float = BURST_WINDOW) -> None:
        self.limit = limit
        self.window = window
        self._events: Dict[object, Deque[float]] = {}

    def allow(self, key: object, now: Optional[float] = None) -> bool:
        now = time.monotonic() if now is None else now
        q = self._events.setdefault(key, deque())
        while q and now - q[0] > self.window:
            q.popleft()
        if len(q) >= self.limit:
            return False
        q.append(now)
        return True


# ──────────────────────────────────────────────────────────────────────────────
#  Karty
# ──────────────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Newcomer:
    mention: str
    avatar_url: str
    people: int  # lidí na serveru bez botů, včetně nováčka
    joined: dt.date


def people_count(guild: discord.Guild) -> int:
    people = sum(1 for m in guild.members if not m.bot)
    return people or int(guild.member_count or 0)


def newcomer_of(member: discord.Member) -> Newcomer:
    joined = member.joined_at.astimezone(calendar.tz()).date() if member.joined_at else calendar.today()
    return Newcomer(
        mention=member.mention,
        avatar_url=member.display_avatar.with_size(256).url,
        people=people_count(member.guild),
        joined=joined,
    )


def channel_url(guild_id: int, channel_id: int) -> str:
    return f"https://discord.com/channels/{guild_id}/{channel_id}"


def welcome_view(
    *,
    guild_id: int,
    guild_name: str,
    newcomer: Newcomer,
    template: str,
    rules_channel_id: Optional[int] = None,
    banner_name: Optional[str] = None,
    color: Optional[int] = None,
    before: Iterable[discord.ui.Item] = (),
) -> discord.ui.LayoutView:
    """Uvítací karta. `before` jde nad kartu (náhled v panelu)."""
    view = discord.ui.LayoutView(timeout=None)
    for item in before:
        view.add_item(item)
    card = discord.ui.Container(accent_colour=color if color is not None else calendar.season_for().color)
    if banner_name:
        card.add_item(discord.ui.MediaGallery(
            discord.MediaGalleryItem(f"attachment://{banner_name}", description=f"Vítej na serveru {guild_name}"),
        ))
    name = discord.utils.escape_markdown(truncate(guild_name, 80))
    body = truncate(render_welcome_text(template, newcomer.mention, guild_name), WELCOME_MAX + 200)
    card.add_item(discord.ui.Section(
        f"## 👋 Vítej na serveru {name}!\n{body}",
        accessory=discord.ui.Thumbnail(newcomer.avatar_url, description="Profilový obrázek nováčka"),
    ))
    card.add_item(discord.ui.Separator())
    card.add_item(discord.ui.TextDisplay(f"-# {fmt_date(newcomer.joined)} · je nás už {newcomer.people}"))
    if rules_channel_id:
        card.add_item(discord.ui.ActionRow(discord.ui.Button(
            style=discord.ButtonStyle.link, url=channel_url(guild_id, rules_channel_id), label="Pravidla", emoji="📜",
        )))
    view.add_item(card)
    return view


def goodbye_view(*, display_name: str, username: str, joined: Optional[dt.date], left: dt.date) -> discord.ui.LayoutView:
    """Rozloučení: jméno jen textem – označení by u člověka mimo server ukázalo „neznámý uživatel“."""
    since = f" · na serveru od {fmt_date(joined)}" if joined else ""
    name = discord.utils.escape_markdown(truncate(display_name, 40))
    user = discord.utils.escape_markdown(truncate(username, 40))
    view = discord.ui.LayoutView(timeout=None)
    card = discord.ui.Container(accent_colour=Colors.MUTED)
    card.add_item(discord.ui.TextDisplay(
        f"🚶 **{name}** opustil(a) server. Ať tě Bůh provází na cestách! 🙏\n-# @{user}{since} · {fmt_date(left)}"
    ))
    view.add_item(card)
    return view


def build_welcome(
    bot: JesusBot, member: discord.Member, *, before: Iterable[discord.ui.Item] = (), with_banner: bool = True,
) -> Tuple[discord.ui.LayoutView, List[discord.File]]:
    """Karta pro konkrétního člena (ostrá i náhled) + přílohy. Soubor se otevírá pokaždé znovu."""
    guild = member.guild
    s = bot.settings
    banner = find_banner(calendar.today()) if with_banner else None
    rules = s.channel_id(guild.id, "rules")
    view = welcome_view(
        guild_id=guild.id,
        guild_name=guild.name,
        newcomer=newcomer_of(member),
        template=str(s.guild(guild.id, "welcome.message") or default_welcome_text()),
        rules_channel_id=rules if rules and guild.get_channel(rules) is not None else None,
        banner_name=banner.name if banner else None,
        before=before,
    )
    files = [discord.File(banner, filename=banner.name)] if banner else []
    return view, files


# ──────────────────────────────────────────────────────────────────────────────
#  Cog
# ──────────────────────────────────────────────────────────────────────────────
class Welcome(commands.Cog):
    def __init__(self, bot: JesusBot) -> None:
        self.bot = bot
        self._warned: Set[tuple] = set()  # (server, co, den) – varování do logu jen 1× denně
        self._welcomes = Burst()
        self._goodbyes = Burst()

    async def cog_load(self) -> None:
        banner = find_banner(calendar.today())
        log.info("Obrázek do uvítání: %s", banner.name if banner else "žádný (jesusbot/assets/vitej.jpg)")

    def _warn_once(self, guild: discord.Guild, what: str, message: str, *args: object) -> None:
        key = (guild.id, what, calendar.today().isoformat())
        if key not in self._warned:
            self._warned.add(key)
            log.warning(message, *args)

    # ── události ──
    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        if member.bot:
            return
        if member.pending:
            return  # server má ověření pravidel → role i uvítání až po odsouhlasení (on_member_update)
        await self.newcomer_arrived(member)

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member) -> None:
        if before.pending and not after.pending and not after.bot:
            await self.newcomer_arrived(after)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member) -> None:
        if member.bot or member.pending:
            return  # kdo neodsouhlasil pravidla, ten nebyl ani přivítaný
        await self.send_goodbye(member)

    async def newcomer_arrived(self, member: discord.Member) -> None:
        await self.give_join_role(member)
        await self.send_welcome(member)

    # ── role ──
    async def give_join_role(self, member: discord.Member) -> bool:
        guild = member.guild
        role_id = self.bot.settings.role_id(guild.id, "roles.join")
        if role_id is None:
            return False
        role = guild.get_role(role_id)
        problem = join_role_problem(guild, role)
        if problem:
            self._warn_once(guild, "role", "Roli pro nováčky na %s nejde přidělit: %s", guild.name, problem)
            return False
        assert role is not None
        if role in member.roles:
            return False
        try:
            await member.add_roles(role, reason="Ježíš Bot – role pro nováčky (/nastaveni)")
        except discord.HTTPException as e:
            log.warning("Přidání role nováčkovi na %s selhalo: %s", guild.name, e)
            return False
        log.info("Nováček %s na %s dostal roli %s", member.id, guild.name, role.name)
        return True

    # ── uvítání a rozloučení ──
    def _welcome_channel(self, guild: discord.Guild) -> Optional[discord.TextChannel]:
        channel = self.bot.guild_channel(guild, "welcome")
        if channel is None or not self.bot.can_send(channel):
            self._warn_once(guild, "welcome", "Uvítání na %s: kanál není vybraný nebo do něj bot nesmí psát", guild.name)
            return None
        return channel

    async def send_welcome(self, member: discord.Member) -> bool:
        guild = member.guild
        if not self.bot.settings.guild(guild.id, "welcome.enabled"):
            return False
        channel = self._welcome_channel(guild)
        if channel is None:
            return False
        if not self._welcomes.allow(guild.id):
            self._warn_once(guild, "burst", "Uvítání na %s: moc nováčků naráz (nájezd?) – další nevítám", guild.name)
            return False
        can_attach = channel.permissions_for(guild.me).attach_files
        view, files = build_welcome(self.bot, member, with_banner=can_attach)
        try:
            await channel.send(
                view=view, files=files,
                allowed_mentions=discord.AllowedMentions(everyone=False, roles=False, users=[member], replied_user=False),
            )
        except discord.HTTPException as e:
            log.warning("Uvítání na %s selhalo: %s", guild.name, e)
            return False
        finally:
            for f in files:
                f.close()
        log.info("Uvítán nováček %s na %s", member.id, guild.name)
        return True

    async def send_goodbye(self, member: discord.Member) -> bool:
        guild = member.guild
        if not self.bot.settings.guild(guild.id, "welcome.goodbye"):
            return False
        channel = self._welcome_channel(guild)
        if channel is None or not self._goodbyes.allow(guild.id):
            return False
        joined = member.joined_at.astimezone(calendar.tz()).date() if member.joined_at else None
        view = goodbye_view(display_name=member.display_name, username=member.name, joined=joined, left=calendar.today())
        try:
            await channel.send(view=view, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException as e:
            log.warning("Rozloučení na %s selhalo: %s", guild.name, e)
            return False
        return True


async def setup(bot: JesusBot) -> None:
    await bot.add_cog(Welcome(bot))
