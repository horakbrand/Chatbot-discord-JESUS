"""Víra: verše se sérií, požehnání, modlitby, ranní a večerní zprávy."""

from __future__ import annotations

import datetime as dt
import logging
import random
import time
from typing import TYPE_CHECKING, List, Optional

import discord
from discord import app_commands
from discord.ext import commands, tasks

from ..content import Verse
from ..core import calendar
from ..core.ui import Colors, embed, error_embed, respond, truncate

if TYPE_CHECKING:
    from ..core.bot import JesusBot

log = logging.getLogger(__name__)

STREAK_MILESTONES = {
    1: "✨ První den! Pokračuj zítra.",
    3: "🌟 3 dny! Bůh tě vidí a chválí.",
    7: "⭐ Týden! Tvá věrnost je krásná.",
    14: "💫 Dva týdny! Sláva tobě věrnému!",
    30: "🏆 Měsíc věry! Bůh tě požehná.",
    60: "👑 Dva měsíce! Jsi příkladem víry.",
    90: "🎖️ Tři měsíce! Nebeské zástupy tě chválí!",
    180: "🕊️ Půl roku! Neuvěřitelná věrnost.",
    365: "🌈 Celý rok! Tvá věrnost je vzorem pro všechny!",
}
ROLL_COOLDOWN = 3600


def verse_embed(content, verse: Verse, title: str = "📖 Verš dne", color: int = Colors.GOLD) -> discord.Embed:
    e = embed(title, f"*„{verse.text}“*\n\n— **{verse.ref}**", color)
    e.set_footer(text=f"✝️ Ježíš Bot · {content.translation}")
    return e


class AnotherVerse(discord.ui.View):
    """Tlačítko pro další (náhodný) verš – odpověď vidí jen ten, kdo klikl."""

    def __init__(self, cog: Faith, topic: Optional[str]) -> None:
        super().__init__(timeout=600)
        self.cog = cog
        self.topic = topic
        self.seen: List[str] = []

    @discord.ui.button(label="Jiný verš", emoji="🎲", style=discord.ButtonStyle.secondary)
    async def another(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        v = self.cog.bot.content.random_verse(self.topic, exclude=self.seen)
        self.seen = (self.seen + [v.ref])[-30:]
        await respond(interaction, embed=verse_embed(self.cog.bot.content, v, "🎲 Verš pro tebe"), ephemeral=True)


class Faith(commands.Cog):
    def __init__(self, bot: JesusBot) -> None:
        self.bot = bot
        self.morning.change_interval(time=calendar.local_time(9, 0))
        self.evening.change_interval(time=calendar.local_time(22, 0))

        self.ctx_menu = app_commands.ContextMenu(name="🙏 Požehnat", callback=self.bless_context)

    async def cog_load(self) -> None:
        self.bot.tree.add_command(self.ctx_menu)
        self.morning.start()
        self.evening.start()

    async def cog_unload(self) -> None:
        self.bot.tree.remove_command(self.ctx_menu.name, type=self.ctx_menu.type)
        self.morning.cancel()
        self.evening.cancel()

    # ── /verse ──
    async def _topic_autocomplete(self, interaction: discord.Interaction, current: str) -> List[app_commands.Choice[str]]:
        cur = current.lower()
        return [
            app_commands.Choice(name=label, value=key)
            for key, label in self.bot.content.topics.items()
            if cur in key or cur in label.lower()
        ][:25]

    async def _update_streak(self, user_id: int) -> tuple:
        """Vrátí (série, nový_den?, rekord). Jedna transakce – žádné ztracené dny."""
        today = calendar.today()

        def _do(conn):
            row = conn.execute("SELECT streak_count, streak_last, streak_best FROM users WHERE user_id = ?", (user_id,)).fetchone()
            count, last, best = (row[0], row[1], row[2]) if row else (0, None, 0)
            if last == today.isoformat():
                return count, False, best
            count = count + 1 if last == (today - dt.timedelta(days=1)).isoformat() else 1
            best = max(best, count)
            conn.execute(
                "INSERT INTO users(user_id, streak_count, streak_last, streak_best) VALUES(?,?,?,?) "
                "ON CONFLICT(user_id) DO UPDATE SET streak_count=excluded.streak_count, "
                "streak_last=excluded.streak_last, streak_best=excluded.streak_best",
                (user_id, count, today.isoformat(), best),
            )
            return count, True, best

        return await self.bot.db.transaction(_do)

    @app_commands.command(name="verse", description="Verš dne (a tvoje denní série) – nebo verš na téma")
    @app_commands.describe(tema="Téma verše (útěcha, odvaha, láska…)")
    @app_commands.autocomplete(tema=_topic_autocomplete)
    async def verse(self, interaction: discord.Interaction, tema: Optional[str] = None) -> None:
        content = self.bot.content
        if tema and tema not in content.topics:
            tema = next((k for k, v in content.topics.items() if tema.lower() in v.lower()), None)
        if tema:
            v = content.random_verse(tema)
            title = f"📖 {content.topics[tema]}"
        else:
            salt = str(interaction.guild_id or "")
            v = content.verse_of_day(calendar.today(), salt=salt)
            title = "📖 Verš dne"
        e = verse_embed(content, v, title)

        count, new_day, best = await self._update_streak(interaction.user.id)
        if new_day:
            await self.bot.award_xp(interaction.user.id, "verse", guild=interaction.guild)
            milestone = STREAK_MILESTONES.get(count)
            text = f"**{count}.** den v řadě" + (f"\n{milestone}" if milestone else "")
            if count == best and count > 1 and not milestone:
                text += " – tvůj rekord! 🏅"
        else:
            text = f"**{count}.** den v řadě · dnešní verš už máš ✅"
        e.add_field(name="🔥 Série", value=text, inline=False)
        await respond(interaction, embed=e, view=AnotherVerse(self, tema))

    # ── /bless ──
    @app_commands.command(name="bless", description="Pošli požehnání sobě nebo někomu jinému")
    @app_commands.describe(uzivatel="Komu požehnat (nech prázdné pro sebe)", tema="Druh požehnání")
    @app_commands.choices(tema=[
        app_commands.Choice(name="✨ Obecné", value="obecne"),
        app_commands.Choice(name="🎮 Hraní", value="hrani"),
        app_commands.Choice(name="📚 Škola", value="skola"),
        app_commands.Choice(name="💼 Práce", value="prace"),
        app_commands.Choice(name="❤️‍🩹 Zdraví", value="zdravi"),
    ])
    async def bless(
        self,
        interaction: discord.Interaction,
        uzivatel: Optional[discord.User] = None,
        tema: Optional[app_commands.Choice[str]] = None,
    ) -> None:
        await self._send_blessing(interaction, uzivatel or interaction.user, tema.value if tema else None)

    async def _send_blessing(self, interaction: discord.Interaction, target: discord.abc.User, category: Optional[str]) -> None:
        content = self.bot.content
        if category is None:
            season = calendar.season_for()
            category = {"christmas": "vanoce", "easter": "velikonoce"}.get(season.key, "obecne")
        tone = self.bot.settings.guild(interaction.guild_id, "tone") if interaction.guild_id else "cisty"
        text = content.blessing(category, tone)
        if target.id == interaction.user.id:
            desc = f"🙏 {target.mention}\n\n{text}"
        else:
            desc = f"🙏 {interaction.user.mention} ti posílá požehnání, {target.mention}!\n\n{text}"
        await respond(interaction, embed=embed(None, desc, Colors.GOLD))
        await self.bot.award_xp(interaction.user.id, "command", guild=interaction.guild)

    # ── /rollblessing ──
    @app_commands.command(name="rollblessing", description="Hoď si na požehnání – běžné, vzácné, epické… (1× za hodinu)")
    async def rollblessing(self, interaction: discord.Interaction) -> None:
        key = f"roll:{interaction.user.id}"
        left = await self.bot.db.cooldown_left(key, time.time())
        if left > 0:
            mins = max(1, int(left // 60))
            await respond(interaction, embed=error_embed(f"Další hod můžeš za **{mins} min**. ⏳"), ephemeral=True)
            return
        await self.bot.db.cooldown_set(key, time.time() + ROLL_COOLDOWN)
        tier, text = self.bot.content.roll_blessing()
        colors = {"bezne": 0x95A5A6, "vzacne": 0x3498DB, "epicke": 0x9B59B6, "legendarni": 0xF1C40F}
        e = embed(f"🎲 {tier.label}", f"{interaction.user.mention}\n\n{text}", colors.get(tier.key, Colors.GOLD))
        if tier.xp:
            await self.bot.award_xp(interaction.user.id, "game", amount=tier.xp, guild=interaction.guild)
            e.set_footer(text=f"+{tier.xp} XP · ✝️ Ježíš Bot")
        await respond(interaction, embed=e)

    # ── /modlitba ──
    async def _prayer_autocomplete(self, interaction: discord.Interaction, current: str) -> List[app_commands.Choice[str]]:
        cats = self.bot.content.prayer_categories
        return [
            app_commands.Choice(name=truncate(f"{p.emoji} {p.title} · {cats.get(p.category, '')}", 100), value=p.id)
            for p in self.bot.content.search_prayers(current)
        ]

    @app_commands.command(name="modlitba", description="Modlitba – tradiční (Otče náš…) nebo pro konkrétní situaci")
    @app_commands.describe(nazev="Začni psát: otče, ráno, zkouška, nemocní, před hrou…", soukrome="Zobrazit jen mně")
    @app_commands.autocomplete(nazev=_prayer_autocomplete)
    async def modlitba(self, interaction: discord.Interaction, nazev: Optional[str] = None, soukrome: bool = False) -> None:
        content = self.bot.content
        prayer = content.prayer(nazev) if nazev else None
        if prayer is None and nazev:
            found = content.search_prayers(nazev, limit=1)
            prayer = found[0] if found else None
        if prayer is None:
            if nazev:
                await respond(interaction, embed=error_embed("Takovou modlitbu neznám – zkus našeptávač."), ephemeral=True)
                return
            season = calendar.season_for()
            seasonal = {"advent": "advent", "christmas": "vanoce", "lent": "pust", "holyweek": "pust", "easter": "velikonoce"}
            prayer = content.prayer(seasonal.get(season.key, "")) or random.choice(content.prayers)
        e = embed(f"{prayer.emoji} {prayer.title}", prayer.text, Colors.PRAYER)
        await respond(interaction, embed=e, ephemeral=soukrome)
        await self.bot.award_xp(interaction.user.id, "prayer", guild=interaction.guild)

    # ── kontextové menu „Požehnat“ ──
    async def bless_context(self, interaction: discord.Interaction, user: discord.User) -> None:
        if user.bot:
            await respond(interaction, embed=error_embed("Boti požehnání nepotřebují – ale děkujeme! 😇"), ephemeral=True)
            return
        await self._send_blessing(interaction, user, None)

    # ── ranní / večerní zprávy ──
    async def _broadcast(self, key: str, build) -> None:
        """Pošle zprávu do kanálu požehnání na všech serverech – max. jednou denně (i po restartu)."""
        today = calendar.today().isoformat()
        if await self.bot.db.meta_get(f"{key}_last") == today:
            return
        await self.bot.db.meta_set(f"{key}_last", today)
        sent = 0
        for guild in self.bot.guilds:
            if not self.bot.settings.guild(guild.id, f"{key}.enabled"):
                continue
            channel = self.bot.guild_channel(guild, "blessing")
            if channel is None or not self.bot.can_send(channel):
                continue
            try:
                e = await build(guild)
                if e is not None:
                    await channel.send(embed=e)
                    sent += 1
            except discord.HTTPException as ex:
                log.warning("%s zpráva na %s selhala: %s", key, guild.name, ex)
        log.info("%s zpráva odeslána na %d serverů", key, sent)

    @tasks.loop(time=calendar.local_time(9, 0))
    async def morning(self) -> None:
        content = self.bot.content
        day = calendar.today()
        feast = calendar.feast_for(day)
        season = calendar.season_for(day)

        async def build(guild: discord.Guild) -> discord.Embed:
            topic = {"christmas": "vanoce", "easter": "velikonoce"}.get(season.key) if feast else None
            v = content.verse_of_day(day, salt=str(guild.id), topic=topic)
            if feast and self.bot.settings.guild(guild.id, "seasonal.enabled"):
                e = embed(f"{feast.emoji} {feast.name}", feast.greeting, season.color)
            else:
                greeting = random.choice([
                    "Ať tě Bůh provází celým dnem!",
                    "Nový den, nová milost. Požehnané ráno!",
                    "Ať je dnešek plný pokoje a dobrých lidí.",
                    "Vstávej, svět na tebe čeká – a Bůh s tebou.",
                ])
                e = embed("🌅 Dobré ráno!", greeting, Colors.MORNING)
            e.add_field(name="📖 Dnešní verš", value=f"*„{truncate(v.text, 900)}“*\n— **{v.ref}**", inline=False)
            if season.key != "ordinary":
                e.set_footer(text=f"{season.emoji} {season.name} · ✝️ Ježíš Bot")
            return e

        await self._broadcast("morning", build)

    @tasks.loop(time=calendar.local_time(22, 0))
    async def evening(self) -> None:
        content = self.bot.content
        day = calendar.today()

        async def build(guild: discord.Guild) -> discord.Embed:
            v = content.random_verse("vecer")
            e = embed("🌙 Dobrou noc!", "Spi v pokoji Kristově. Zítra tě čeká nový den plný příležitostí.", Colors.NIGHT)
            e.add_field(name="📖 Na dobrou noc", value=f"*„{truncate(v.text, 600)}“*\n— **{v.ref}**", inline=False)
            if self.bot.settings.guild(guild.id, "blessings.mode") == "digest":
                rows = await self.bot.db.fetchall(
                    "SELECT game, COUNT(DISTINCT user_id) AS n FROM daily_games WHERE guild_id = ? AND day = ? "
                    "GROUP BY game ORDER BY n DESC LIMIT 8",
                    (guild.id, day.isoformat()),
                )
                if rows:
                    lines = [f"🎮 **{truncate(r['game'], 40)}** – {r['n']}×" for r in rows]
                    e.add_field(name="Dnes se hrálo", value="\n".join(lines) + "\n*Ať vám to zítra jde ještě líp!* 🙏", inline=False)
            return e

        await self._broadcast("evening", build)

    @morning.before_loop
    @evening.before_loop
    async def _wait_ready(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: JesusBot) -> None:
    await bot.add_cog(Faith(bot))
