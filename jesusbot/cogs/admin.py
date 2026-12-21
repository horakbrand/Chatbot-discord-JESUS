"""Správa: nápověda, verze, diagnostika, nastavení serveru a uživatele, zálohy."""

from __future__ import annotations

import datetime as dt
import logging
import platform
import sys
import time
from typing import TYPE_CHECKING, Optional

import discord
from discord import app_commands
from discord.ext import commands, tasks

from .. import CODENAME, RELEASE_DATE, REPO_URL, __version__
from ..core import calendar
from ..core.logs import recent_problems
from ..core.settings import CHANNEL_KINDS
from ..core.ui import Colors, embed, error_embed, ok_embed, respond, truncate

if TYPE_CHECKING:
    from ..core.bot import JesusBot

log = logging.getLogger(__name__)

MODES = {
    "off": "vypnuto",
    "daily": "1× denně na hráče",
    "every": "při každé hře (max 1× za hodinu)",
    "digest": "jen večerní souhrn",
}
TONES = {"cisty": "čistý", "drsny": "drsný (jako ve v2)"}

HELP_SECTIONS = [
    ("📖 Víra", [
        ("/verse [téma]", "verš dne a tvoje denní série"),
        ("/modlitba [název]", "Otče náš, ranní, před zkouškou, za nemocné…"),
        ("/bless [uživatel]", "požehnání pro tebe nebo kamaráda"),
        ("/rollblessing", "hoď si na vzácné požehnání (1× za hodinu)"),
    ]),
    ("🎵 Hudba", [
        ("/play <odkaz nebo název>", "YouTube video, playlist i vyhledávání (také /yt)"),
        ("/skip · /pause · /resume · /stop", "ovládání (nebo tlačítka pod přehrávačem)"),
        ("/queue · /np · /shuffle · /remove · /loop", "fronta a opakování"),
        ("/leave · /voicetest", "odpojení a test zvuku"),
    ]),
    ("🎮 Hry a statistiky", [
        ("/biblicquiz", "kvíz – sám nebo s ostatními"),
        ("/versfight <soupeř>", "veršový duel, hlasují ostatní"),
        ("/profile · /leaderboard", "tvůj level, XP, hry a žebříček serveru"),
        ("/serverstats · /weeklysummary", "statistiky serveru a týdne"),
        ("/freegames", "hry zdarma (Epic, Steam, GOG, PS Plus)"),
    ]),
    ("⚙️ Nastavení", [
        ("/nastaveni", "tvoje soukromí: požehnání, sledování her, oznámení"),
        ("/setchannel · /config", "pro adminy: kanály a chování bota"),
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
        e = embed("✝️ Ježíš Bot – co umím", "Všechny příkazy začínají lomítkem `/`. Odpovědi s chybami vidíš jen ty.", Colors.GOLD)
        for title, items in HELP_SECTIONS:
            e.add_field(name=title, value="\n".join(f"`{c}` – {d}" for c, d in items), inline=False)
        e.add_field(name="🖱️ Tip", value="Pravým klikem na uživatele → **Aplikace** → 🙏 Požehnat / 👤 Profil.", inline=False)
        e.set_footer(text=f"v{__version__} „{CODENAME}“ · ✝️ Ježíš Bot")
        return e

    @app_commands.command(name="help", description="Co bot umí – přehled příkazů")
    async def help(self, interaction: discord.Interaction) -> None:
        await respond(interaction, embed=self.help_embed(), ephemeral=True)

    @app_commands.command(name="commands", description="Přehled všech příkazů (stejné jako /help)")
    async def commands_cmd(self, interaction: discord.Interaction) -> None:
        await respond(interaction, embed=self.help_embed(), ephemeral=True)

    # ── /version ──
    @app_commands.command(name="version", description="Verze bota")
    async def version(self, interaction: discord.Interaction) -> None:
        up = int(time.time() - self.bot.started_at)
        days, rem = divmod(up, 86400)
        hours, rem = divmod(rem, 3600)
        e = embed(f"✝️ Ježíš Bot v{__version__}", f"„{CODENAME}“ · vydáno {RELEASE_DATE}", Colors.GOLD)
        e.add_field(name="⏱️ Běží", value=f"{days} d {hours} h {rem // 60} min")
        e.add_field(name="🌍 Serverů", value=str(len(self.bot.guilds)))
        e.add_field(name="🐍 Python", value=platform.python_version())
        e.add_field(name="📚 Odkazy", value=f"[GitHub]({REPO_URL}) · [Změny]({REPO_URL}/blob/main/docs/CHANGELOG.md)", inline=False)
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
        rep = bot.legacy_report
        if rep is not None:
            e.add_field(name="📦 Převod dat z v2", value=truncate(rep.summary(), 300), inline=False)
        problems = recent_problems(5)
        if problems:
            e.add_field(name="⚠️ Poslední varování", value="\n".join(f"`{truncate(p, 110)}`" for p in problems), inline=False)
        await respond(interaction, embed=e, ephemeral=True)

    # ── /setchannel ──
    @app_commands.command(name="setchannel", description="Nastav kanál pro zprávy bota (pro adminy)")
    @app_commands.describe(typ="K čemu kanál slouží", kanal="Kanál (prázdné = zrušit nastavení)")
    @app_commands.choices(typ=[app_commands.Choice(name=label, value=key) for key, label in CHANNEL_KINDS.items()])
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.guild_only()
    async def setchannel(
        self, interaction: discord.Interaction, typ: app_commands.Choice[str], kanal: Optional[discord.TextChannel] = None
    ) -> None:
        assert interaction.guild is not None
        if kanal is not None and not self.bot.can_send(kanal):
            await respond(interaction, embed=error_embed(f"Do {kanal.mention} nemůžu psát – zkontroluj oprávnění (psát zprávy, vkládat odkazy)."), ephemeral=True)
            return
        await self.bot.settings.set_guild(interaction.guild.id, f"channel.{typ.value}", kanal.id if kanal else None)
        if kanal:
            await respond(interaction, embed=ok_embed(f"**{typ.name}** → {kanal.mention}"))
        else:
            await respond(interaction, embed=ok_embed(f"**{typ.name}** – nastavení zrušeno."))

    # ── /config ──
    @app_commands.command(name="config", description="Nastavení bota na serveru – zobrazit nebo změnit (pro adminy)")
    @app_commands.describe(
        pozehnani_ke_hram="Jak často posílat požehnání, když někdo začne hrát",
        ton="Tón hlášek ke hrám",
        limit_za_den="Max. počet požehnání ke hrám za den (0 = bez limitu)",
        nocni_klid="Žádná automatická požehnání 22:00–8:00",
        ranni_zprava="Ranní zpráva s veršem v 9:00",
        vecerni_zprava="Večerní zpráva ve 22:00",
        tydenni_souhrn="Nedělní souhrn v 19:00",
        hry_zdarma="Denní přehled nových her zdarma",
        svatky="Sváteční pozdravy (Vánoce, Velikonoce…)",
        role="Přidělovat role za hraní (jen existující role)",
    )
    @app_commands.choices(
        pozehnani_ke_hram=[app_commands.Choice(name=v, value=k) for k, v in MODES.items()],
        ton=[app_commands.Choice(name=v, value=k) for k, v in TONES.items()],
        role=[
            app_commands.Choice(name="automaticky (když role na serveru existují)", value="auto"),
            app_commands.Choice(name="zapnout", value="on"),
            app_commands.Choice(name="vypnout", value="off"),
        ],
    )
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.guild_only()
    async def config(
        self,
        interaction: discord.Interaction,
        pozehnani_ke_hram: Optional[app_commands.Choice[str]] = None,
        ton: Optional[app_commands.Choice[str]] = None,
        limit_za_den: Optional[app_commands.Range[int, 0, 200]] = None,
        nocni_klid: Optional[bool] = None,
        ranni_zprava: Optional[bool] = None,
        vecerni_zprava: Optional[bool] = None,
        tydenni_souhrn: Optional[bool] = None,
        hry_zdarma: Optional[bool] = None,
        svatky: Optional[bool] = None,
        role: Optional[app_commands.Choice[str]] = None,
    ) -> None:
        guild = interaction.guild
        assert guild is not None
        s = self.bot.settings
        changes = {
            "blessings.mode": pozehnani_ke_hram.value if pozehnani_ke_hram else None,
            "tone": ton.value if ton else None,
            "blessings.daily_cap": limit_za_den,
            "blessings.quiet_hours": nocni_klid,
            "morning.enabled": ranni_zprava,
            "evening.enabled": vecerni_zprava,
            "weekly.enabled": tydenni_souhrn,
            "freegames.enabled": hry_zdarma,
            "seasonal.enabled": svatky,
        }
        changed = 0
        for key, value in changes.items():
            if value is not None:
                await s.set_guild(guild.id, key, value)
                changed += 1
        if role is not None:
            await s.set_guild(guild.id, "roles.enabled", {"auto": None, "on": True, "off": False}[role.value])
            changed += 1

        def yn(key: str) -> str:
            return "✅" if s.guild(guild.id, key) else "❌"

        e = embed("⚙️ Nastavení serveru", f"Změněno: {changed}" if changed else "Změny uděláš parametry tohoto příkazu.", Colors.INFO)
        chans = []
        for kind, label in CHANNEL_KINDS.items():
            ch = self.bot.guild_channel(guild, kind)
            chans.append(f"{label}: {ch.mention if ch else '—'}")
        e.add_field(name="📺 Kanály (/setchannel)", value="\n".join(chans), inline=False)
        cap = s.guild(guild.id, "blessings.daily_cap")
        e.add_field(
            name="🎮 Požehnání ke hrám",
            value=f"Režim: **{MODES.get(s.guild(guild.id, 'blessings.mode'), '?')}**\n"
                  f"Tón: **{TONES.get(s.guild(guild.id, 'tone'), '?')}**\n"
                  f"Limit: **{cap or 'bez limitu'}** za den · noční klid {yn('blessings.quiet_hours')}",
            inline=False,
        )
        e.add_field(
            name="🕘 Automatické zprávy",
            value=f"{yn('morning.enabled')} ranní · {yn('evening.enabled')} večerní · {yn('weekly.enabled')} týdenní souhrn\n"
                  f"{yn('freegames.enabled')} hry zdarma · {yn('seasonal.enabled')} svátky",
            inline=False,
        )
        roles = s.guild(guild.id, "roles.enabled")
        e.add_field(name="🏅 Role za hraní", value={None: "automaticky", True: "zapnuto", False: "vypnuto"}.get(roles, "?"))
        await respond(interaction, embed=e, ephemeral=True)

    # ── /nastaveni (uživatel) ──
    @app_commands.command(name="nastaveni", description="Tvoje nastavení – požehnání ke hrám, sledování her, oznámení")
    @app_commands.describe(
        pozehnani="Dostávat požehnání, když začneš hrát",
        sledovani_her="Bot smí počítat, kolik hodin hraješ (pro profil a žebříčky)",
        oznameni_levelu="Oznámit, když dosáhneš nového levelu",
    )
    async def nastaveni(
        self,
        interaction: discord.Interaction,
        pozehnani: Optional[bool] = None,
        sledovani_her: Optional[bool] = None,
        oznameni_levelu: Optional[bool] = None,
    ) -> None:
        s = self.bot.settings
        uid = interaction.user.id
        for key, value in (("blessings", pozehnani), ("tracking", sledovani_her), ("levelup", oznameni_levelu)):
            if value is not None:
                await s.set_user(uid, key, value)

        def yn(key: str) -> str:
            return "✅ zapnuto" if s.user(uid, key) else "❌ vypnuto"

        e = embed("🔧 Tvoje nastavení", None, Colors.INFO)
        e.add_field(name="🙏 Požehnání ke hrám", value=yn("blessings"))
        e.add_field(name="🎮 Sledování her", value=yn("tracking"))
        e.add_field(name="🎉 Oznámení levelu", value=yn("levelup"))
        e.set_footer(text="Změníš parametry tohoto příkazu, např. /nastaveni pozehnani:False")
        await respond(interaction, embed=e, ephemeral=True)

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
