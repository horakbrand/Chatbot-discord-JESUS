"""JesusBot – třída bota: databáze, nastavení, cogy, synchronizace příkazů, restart."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import signal
import time
from typing import Dict, Optional

import discord
from discord import app_commands
from discord.ext import commands

from .. import CODENAME, __version__
from ..content import Content, load_content
from . import calendar, legacy
from .config import Config
from .db import Database
from .settings import Settings
from .ui import Colors, embed, respond_error
from .xp import XPService

log = logging.getLogger("jesusbot")

EXTENSIONS = [
    "jesusbot.cogs.admin",
    "jesusbot.cogs.music",
    "jesusbot.cogs.faith",
    "jesusbot.cogs.presence",
    "jesusbot.cogs.games",
    "jesusbot.cogs.minigames",  # /minihra vers | kniha | citat | sibenice
    "jesusbot.cogs.squad",  # /squadup
    "jesusbot.cogs.stats",
    "jesusbot.cogs.welcome",  # role pro nováčky, uvítací karta, rozloučení
    "jesusbot.cogs.guard",  # ochrana proti spamu, hlášení do logu
    "jesusbot.cogs.setup_panel",
    "jesusbot.cogs.freegames",
    "jesusbot.cogs.news",
    "jesusbot.cogs.maintenance",  # samooprava yt-dlp, hlášení verze a pádů
]


class JesusBot(commands.Bot):
    def __init__(self, config: Config) -> None:
        intents = discord.Intents.default()
        intents.members = True  # uvítání, žebříčky, role
        intents.presences = True  # detekce her (požehnání, statistiky)
        intents.message_content = False  # v3 nepotřebuje číst zprávy → o jeden privilegovaný intent méně
        super().__init__(
            command_prefix=commands.when_mentioned,
            intents=intents,
            help_command=None,
            allowed_mentions=discord.AllowedMentions(everyone=False, roles=False, users=True, replied_user=False),
            activity=discord.CustomActivity(name="🎵 /play · 🎲 /minihra · ❓ /help"),
        )
        self.config = config
        calendar.set_timezone(config.timezone)
        self.db = Database(config.db_path, config.backup_dir)
        self.settings = Settings(self.db)
        self.xp = XPService(self.db)
        # storage/content/*.json = vlastní doplňky správce (hry, hlášky…), které update nepřepíše
        self.content: Content = load_content(extra_dir=config.data_dir / "content")
        self.started_at = time.time()
        self.restart_reason: Optional[str] = None
        self.failed_extensions: Dict[str, str] = {}
        self.legacy_report: Optional[legacy.ImportReport] = None
        self._ready_once = False

    # ── start ────────────────────────────────────────────────────────────────
    async def setup_hook(self) -> None:
        self.config.ensure_dirs()
        await self.db.connect()
        cfg = self.config
        self.legacy_report = await self.db.run(
            lambda conn: legacy.ensure_imported(conn, cfg.legacy_data_file, cfg.backup_dir)
        )
        try:  # statistiky z v2 → jedinému serveru z v2 (jednou); chyba tady start nezastaví
            if await self.db.run(legacy.guild_stats_pending):
                await self.db.backup("pre-guildstats")
                await self.db.run(lambda conn: legacy.ensure_guild_stats(conn, cfg.legacy_data_file))
        except Exception:
            log.exception("Připsání statistik z v2 serveru selhalo – zůstávají jen společné")
        await self.settings.load()

        for ext in EXTENSIONS:
            try:
                await self.load_extension(ext)
            except Exception as e:  # jeden rozbitý modul nesmí shodit celého bota
                self.failed_extensions[ext] = f"{type(e).__name__}: {e}"
                log.exception("Nepodařilo se načíst %s", ext)

        self.tree.on_error = self._on_tree_error
        await self._sync_commands()
        try:  # systemctl stop/restart → čisté vypnutí (uloží frontu hudby, zavře DB), ne zabití procesu
            asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, self._on_sigterm)
        except (NotImplementedError, RuntimeError, AttributeError, ValueError):
            pass  # Windows

    def _on_sigterm(self) -> None:
        log.info("SIGTERM – vypínám bota")
        asyncio.ensure_future(self.close())

    async def _sync_commands(self) -> None:
        """Synchronizuje slash příkazy jen když se změnily (Discord má na sync rate limit)."""
        digest = None
        try:
            payload = [cmd.to_dict(self.tree) for cmd in self.tree.get_commands()]
            digest = hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()
            if digest == await self.db.meta_get("command_hash"):
                log.info("Slash příkazy beze změny – sync přeskočen (%d příkazů)", len(payload))
                return
        except Exception:
            log.debug("Hash příkazů nešel spočítat, synchronizuji vždy", exc_info=True)
        try:
            synced = await self.tree.sync()
            log.info("Synchronizováno %d slash příkazů", len(synced))
            if digest:
                await self.db.meta_set("command_hash", digest)
        except discord.HTTPException:
            log.exception("Synchronizace příkazů selhala")

    async def on_ready(self) -> None:
        if self._ready_once:
            log.info("Znovu připojeno ke Discordu (%d serverů)", len(self.guilds))
            return
        self._ready_once = True
        log.info(
            "✅ Bot je přihlášen jako %s (v%s – %s) na %d serverech", self.user, __version__, CODENAME, len(self.guilds)
        )
        self.dispatch("jesus_ready")

    # ── chyby příkazů ────────────────────────────────────────────────────────
    async def _on_tree_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError) -> None:
        original = getattr(error, "original", error)
        if isinstance(error, app_commands.CommandOnCooldown):
            await respond_error(interaction, f"Zpomal trochu – zkus to znovu za {error.retry_after:.0f} s.")
            return
        if isinstance(error, app_commands.NoPrivateMessage):
            await respond_error(interaction, "Tento příkaz funguje pouze na serveru.")
            return
        if isinstance(error, app_commands.MissingPermissions):
            await respond_error(interaction, "K této akci nemáš potřebné oprávnění.")
            return
        if isinstance(error, app_commands.CheckFailure):
            await respond_error(interaction, str(error) or "Tato akce momentálně není dostupná.")
            return
        cmd = interaction.command.qualified_name if interaction.command else "?"
        log.error("Chyba v příkazu /%s", cmd, exc_info=original)
        await respond_error(interaction, "Něco se pokazilo. Zkus to prosím znovu. Podrobnosti o chybě jsem uložil do logu.")

    # ── pomocníci pro cogy ───────────────────────────────────────────────────
    async def is_owner(self, user: discord.abc.User) -> bool:  # type: ignore[override]
        if user.id in self.config.owner_ids:
            return True
        return await super().is_owner(user)

    async def award_xp(
        self, user_id: int, reason: str, *, amount: Optional[int] = None, guild: Optional[discord.Guild] = None
    ) -> int:
        """Připíše XP a při novém levelu vyšle událost ``jesus_levelup`` (řeší stats cog)."""
        try:
            awarded, new_level = await self.xp.add(user_id, reason, amount=amount, guild_id=guild.id if guild else None)
        except Exception:
            log.exception("Připsání XP selhalo (%s, %s)", user_id, reason)
            return 0
        if new_level is not None:
            self.dispatch("jesus_levelup", guild, user_id, new_level)
        return awarded

    async def bump(self, guild_id: Optional[int], key: str, delta: float = 1) -> None:
        """Zvýší statistiku globálně i pro server (a týdenní variantu, když existuje)."""
        try:
            await self.db.counter_add("global", key, delta)
            if guild_id:
                await self.db.counter_add(f"guild:{guild_id}", key, delta)
        except Exception:
            log.exception("Zápis statistiky %s selhal", key)

    def is_busy(self) -> bool:
        """Hraje se zrovna někde hudba? (restart/aktualizace počká)"""
        return any(vc.is_playing() or vc.is_paused() for vc in self.voice_clients)

    def guild_channel(self, guild: discord.Guild, kind: str) -> Optional[discord.TextChannel]:
        """Nastavený kanál daného typu, s fallbackem na v2 jména kanálů."""
        from .settings import LEGACY_CHANNEL_NAMES

        cid = self.settings.channel_id(guild.id, kind)
        if cid:
            ch = guild.get_channel(cid)
            if isinstance(ch, (discord.TextChannel, discord.Thread)):
                return ch  # type: ignore[return-value]
        name = LEGACY_CHANNEL_NAMES.get(kind)
        if name:
            ch = discord.utils.get(guild.text_channels, name=name)
            if ch:
                return ch
        return None

    def can_send(self, channel: Optional[discord.abc.GuildChannel]) -> bool:
        if channel is None or not hasattr(channel, "permissions_for"):
            return False
        me = channel.guild.me  # type: ignore[union-attr]
        perms = channel.permissions_for(me)  # type: ignore[arg-type]
        return perms.send_messages and perms.embed_links

    async def notify_admins(self, title: str, description: str, *, color: int = Colors.WARN, view=None) -> int:
        """Pošle hlášení do log kanálů všech serverů. Když žádný není, napíše vlastníkovi do DM."""
        sent = 0
        e = embed(title, description, color)
        for guild in self.guilds:
            cid = self.settings.channel_id(guild.id, "log")
            ch = guild.get_channel(cid) if cid else None
            if ch is not None and self.can_send(ch):
                try:
                    await ch.send(embed=e, view=view)  # type: ignore[union-attr]
                    sent += 1
                except discord.HTTPException:
                    log.warning("Hlášení do log kanálu na %s selhalo", guild.name)
        if sent == 0:
            for owner_id in await self._owner_ids():
                try:
                    user = self.get_user(owner_id) or await self.fetch_user(owner_id)
                    await user.send(embed=e, view=view)
                    sent += 1
                except discord.HTTPException:
                    pass
        return sent

    async def _owner_ids(self) -> list:
        ids = set(self.config.owner_ids)
        try:
            app = await self.application_info()
            if app.team:
                ids.update(m.id for m in app.team.members)
            elif app.owner:
                ids.add(app.owner.id)
        except discord.HTTPException:
            pass
        return sorted(ids)

    # ── restart ──────────────────────────────────────────────────────────────
    def request_restart(self, reason: str) -> None:
        """Ukončí bota tak, aby ho launcher hned spustil znovu (po aktualizaci apod.)."""
        if self.restart_reason:
            return
        self.restart_reason = reason
        log.warning("🔄 Restart bota: %s", reason)
        # close() odpojí cogy → hudební cog si v cog_unload uloží frontu a po startu pokračuje
        asyncio.get_running_loop().call_later(1.5, lambda: asyncio.ensure_future(self.close()))

    async def close(self) -> None:
        # Pořadí je důležité: nejdřív cogy (ukládají stav do DB), pak teprve DB.
        await super().close()
        try:
            await self.db.close()
        except Exception:
            log.exception("Zavření databáze selhalo")
