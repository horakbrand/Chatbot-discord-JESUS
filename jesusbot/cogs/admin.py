"""Správa: nápověda, verze, diagnostika, zálohy. Nastavení je v cogs/setup_panel.py."""

from __future__ import annotations

import datetime as dt
import logging
import platform
import sys
import time
from typing import TYPE_CHECKING

import discord
from discord import app_commands
from discord.ext import commands, tasks

from .. import AUTHOR, CODENAME, RELEASE_DATE, REPO_URL, __version__
from ..core import calendar
from ..core.logs import recent_problems
from ..core.ui import Colors, embed, respond, season_color, truncate

if TYPE_CHECKING:
    from ..core.bot import JesusBot

log = logging.getLogger(__name__)

PRIVACY_URL = f"{REPO_URL}/blob/main/privacy-policy.md"
TERMS_URL = f"{REPO_URL}/blob/main/terms-of-service.md"

HELP_SECTIONS = [
    ("📖 Víra", [
        ("/modlitba [název]", "Otče náš, ranní, před zkouškou, za nemocné…"),
    ]),
    ("🎵 Hudba", [
        ("/play <odkaz nebo název>", "YouTube video, playlist i vyhledávání (také /yt)"),
        ("/skip · /pause · /resume · /stop", "ovládání (nebo tlačítka pod přehrávačem)"),
        ("/queue · /np · /shuffle · /remove · /loop", "fronta a opakování"),
        ("/leave · /voicetest", "odpojení a test zvuku"),
    ]),
    ("🎮 Hry a statistiky", [
        ("/biblicquiz", "kvíz – sám nebo s ostatními"),
        ("/minihra vers · kniha · citat · sibenice", "krátké biblické minihry"),
        ("/squadup <hra>", "sežeň partu na hraní – nikoho neoznačí"),
        ("/profile · /leaderboard", "tvůj level, XP, hry a žebříček serveru"),
        ("/serverstats · /weeklysummary", "statistiky serveru a týdne"),
        ("/freegames", "hry zdarma (Epic, Steam, GOG, itch.io, PS Plus)"),
    ]),
    ("⚙️ Nastavení", [
        ("/soukromi", "tvoje soukromí: požehnání ke hrám, sledování her, oznámení levelu"),
        ("/nastaveni", "pro adminy: kanály, zprávy, požehnání ke hrám, hry zdarma, nováčci"),
        ("/diag", "pro adminy: kontrola, jestli vše funguje"),
    ]),
]


class Admin(commands.Cog):
    def __init__(self, bot: JesusBot) -> None:
        self.bot = bot
        self.backup_task.change_interval(time=calendar.local_time(4, 30))

    async def cog_load(self) -> None:
        self.backup_task.start()

    async def cog_unload(self) -> None:
        self.backup_task.cancel()

    # ── /help ──
    def help_embed(self) -> discord.Embed:
        e = embed("✝️ Ježíš Bot – co umím", "Všechny příkazy začínají lomítkem `/`. Odpovědi s chybami vidíš jen ty.", season_color())
        for title, items in HELP_SECTIONS:
            e.add_field(name=title, value="\n".join(f"`{c}` – {d}" for c, d in items), inline=False)
        e.add_field(name="🖱️ Tip", value="Pravým klikem na uživatele → **Aplikace** → 👤 Profil.", inline=False)
        e.add_field(
            name="🔒 Soukromí",
            value=f"[Zásady ochrany soukromí]({PRIVACY_URL}) · [Podmínky]({TERMS_URL}) · sledování her vypneš v /soukromi",
            inline=False,
        )
        e.set_footer(text=f"v{__version__} „{CODENAME}“ · ✝️ Ježíš Bot")
        return e

    @app_commands.command(name="help", description="Co bot umí – přehled příkazů")
    async def help(self, interaction: discord.Interaction) -> None:
        await respond(interaction, embed=self.help_embed(), ephemeral=True)

    # ── /version ──
    @app_commands.command(name="version", description="Verze bota")
    async def version(self, interaction: discord.Interaction) -> None:
        up = int(time.time() - self.bot.started_at)
        days, rem = divmod(up, 86400)
        hours, rem = divmod(rem, 3600)
        e = embed(f"✝️ Ježíš Bot v{__version__}", f"„{CODENAME}“ · vydáno {RELEASE_DATE}", season_color())
        e.add_field(name="⏱️ Běží", value=f"{days} d {hours} h {rem // 60} min")
        e.add_field(name="🌍 Serverů", value=str(len(self.bot.guilds)))
        e.add_field(name="🐍 Python", value=platform.python_version())
        e.add_field(
            name="📚 Odkazy",
            value=f"[GitHub]({REPO_URL}) · [Změny]({REPO_URL}/blob/main/docs/CHANGELOG.md) · "
                  f"[Soukromí]({PRIVACY_URL}) · [Podmínky]({TERMS_URL})",
            inline=False,
        )
        e.set_footer(text=f"Autor: {AUTHOR} · ✝️ Ježíš Bot")
        await respond(interaction, embed=e)

    # ── /diag ──
    @app_commands.command(name="diag", description="Diagnostika bota (pro adminy)")
    @app_commands.describe(test_youtube="Zkusit naostro načíst video z YouTube (trvá pár sekund)")
    @app_commands.default_permissions(manage_guild=True)
    async def diag(self, interaction: discord.Interaction, test_youtube: bool = True) -> None:
        await interaction.response.defer(ephemeral=True, thinking=True)
        bot = self.bot
        e = embed("🩺 Diagnostika", None, Colors.INFO)
        e.add_field(
            name="💻 Systém",
            value=f"{platform.system()} {platform.machine()}\nPython {platform.python_version()}"
                  + ("\n⚠️ yt-dlp chce Python ≥ 3.11" if sys.version_info < (3, 11) else ""),
        )
        e.add_field(name="🌐 Discord", value=f"odezva {bot.latency * 1000:.0f} ms\n{len(bot.guilds)} serverů · {len(bot.voice_clients)} ve voice")
        db_size = bot.config.db_path.stat().st_size / 1024 if bot.config.db_path.exists() else 0
        users = await bot.db.fetchval("SELECT COUNT(*) FROM users", default=0)
        e.add_field(name="💾 Data", value=f"SQLite {db_size:.0f} kB\n{users} uživatelů")

        yt = getattr(bot, "ytdlp", None)
        if yt is not None:
            st = yt.status()
            js = st["js_runtime"] or "❌ chybí"
            if st["js_runtime"] and not st["js_ok"]:
                js += f" ⚠️ (potřeba {st['js_requirement']})"
            lines = [f"yt-dlp **{st['yt_dlp']}**", f"JS runtime: {js}", f"FFmpeg: {'✅' if st['ffmpeg'] else '❌ chybí'}"]
            if test_youtube:
                t0 = time.monotonic()
                try:
                    info = await yt.extract("https://www.youtube.com/watch?v=jNQXAC9IVRw")
                    lines.append(f"Test: ✅ {truncate(info.title, 40)} ({time.monotonic() - t0:.1f} s, {'opus' if info.is_opus else info.acodec})")
                except Exception as ex:
                    lines.append(f"Test: ❌ `{truncate(str(ex), 200)}`")
            elif st["last_error"]:
                lines.append(f"Poslední chyba: `{truncate(st['last_error'], 150)}`")
            e.add_field(name="🎥 YouTube", value="\n".join(lines), inline=False)

        if bot.failed_extensions:
            e.add_field(
                name="❌ Nenačtené moduly",
                value="\n".join(f"`{k.rsplit('.', 1)[-1]}`: {truncate(v, 120)}" for k, v in bot.failed_extensions.items()),
                inline=False,
            )
        maint = bot.get_cog("Maintenance")
        if maint is not None:
            st = await maint.status()
            auto = "zapnutá" if bot.config.auto_update_ytdlp else "vypnutá (`AUTO_UPDATE_YTDLP=false`)"
            lines = [f"Samooprava: {auto}"]
            if st.get("at"):
                lines.append(f"Poslední pokus <t:{int(st['at'])}:R>: {truncate(str(st.get('summary', '?')), 150)}")
            if maint.restart_reason:
                lines.append(f"⏳ Čeká na restart: {truncate(maint.restart_reason, 100)}")
            e.add_field(name="🔧 yt-dlp", value="\n".join(lines), inline=False)
        e.add_field(name="🚀 Verze", value=f"v{__version__} „{CODENAME}“ · naběhla <t:{int(bot.started_at)}:R>", inline=False)
        rep = bot.legacy_report
        if rep is not None:
            e.add_field(name="📦 Převod dat z v2", value=truncate(rep.summary(), 300), inline=False)
        problems = recent_problems(5)
        if problems:
            e.add_field(name="⚠️ Poslední varování", value="\n".join(f"`{truncate(p, 110)}`" for p in problems), inline=False)
        view = None
        try:
            owner = await bot.is_owner(interaction.user)
        except Exception:  # bez odpovědi Discordu (application_info) radši bez tlačítka
            owner = False
        if maint is not None and owner:
            from .maintenance import UpdateButton

            view = UpdateButton(maint)
        await respond(interaction, embed=e, ephemeral=True, view=view)

    # ── XP za používání příkazů (jako ve v2) ──
    @commands.Cog.listener()
    async def on_app_command_completion(self, interaction: discord.Interaction, command) -> None:
        if not interaction.user.bot:
            await self.bot.award_xp(interaction.user.id, "command", guild=interaction.guild)

    # ── denní záloha databáze ──
    @tasks.loop(time=calendar.local_time(4, 30))
    async def backup_task(self) -> None:
        try:
            path = await self.bot.db.backup("daily")
            log.info("Denní záloha databáze: %s", path.name)
        except Exception:
            log.exception("Denní záloha databáze selhala")

    @backup_task.before_loop
    async def _before_backup(self) -> None:
        await self.bot.wait_until_ready()
        # záloha hned po startu, pokud dnešní ještě není (Pi bývá přes noc vypnutý)
        today = dt.date.today().strftime("%Y%m%d")
        if not any(p.name.startswith(f"jesusbot-{today}") for p in self.bot.config.backup_dir.glob("jesusbot-*.db")):
            try:
                await self.bot.db.backup("startup")
            except Exception:
                log.exception("Záloha při startu selhala")


async def setup(bot: JesusBot) -> None:
    await bot.add_cog(Admin(bot))
