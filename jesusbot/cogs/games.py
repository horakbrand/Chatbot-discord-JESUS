"""Minihry: biblický kvíz a veršový duel.

Kvíz je jedna zpráva, která se postupně upravuje (v2 poslala 10 zpráv + 10 odpovědí).
Duel se hlasuje tlačítky – jeden hlas na osobu (v2 počítala reakce, šlo podvádět).
"""

from __future__ import annotations

import asyncio
import logging
import random
from typing import TYPE_CHECKING, Dict, List, Optional, Set

import discord
from discord import app_commands
from discord.ext import commands

from ..content import QuizQuestion
from ..core import calendar
from ..core.ui import Colors, embed, error_embed, medal, plural, respond, truncate

if TYPE_CHECKING:
    from ..core.bot import JesusBot

log = logging.getLogger(__name__)

LETTERS = ["🇦", "🇧", "🇨", "🇩"]
XP_PER_LEVEL = {1: 2, 2: 3, 3: 5}
QUIZ_XP_RUNS_PER_DAY = 3  # XP jen z prvních 3 kvízů denně (proti farmení)
DUEL_XP = 25


class QuestionView(discord.ui.View):
    def __init__(self, options: List[str], *, host_id: int, group: bool, timeout: float) -> None:
        super().__init__(timeout=timeout)
        self.host_id = host_id
        self.group = group
        self.options = options
        self.correct_index = -1
        self.winner: Optional[discord.abc.User] = None
        self.answer: Optional[int] = None
        self.locked: Set[int] = set()
        for i, opt in enumerate(options):
            btn = discord.ui.Button(label=truncate(opt, 80), emoji=LETTERS[i], style=discord.ButtonStyle.secondary, row=i // 2)
            btn.callback = self._make_cb(i)
            self.add_item(btn)

    def _make_cb(self, index: int):
        async def cb(interaction: discord.Interaction) -> None:
            user = interaction.user
            if not self.group and user.id != self.host_id:
                await respond(interaction, embed=error_embed("Tohle je kvíz někoho jiného – spusť si vlastní přes `/biblicquiz`."), ephemeral=True)
                return
            if user.id in self.locked:
                await respond(interaction, embed=error_embed("Na tuhle otázku už jsi odpověděl(a)."), ephemeral=True)
                return
            self.locked.add(user.id)
            if not self.group:
                self.answer = index
                await interaction.response.defer()
                self.stop()
                return
            if index == self.correct_index:
                self.winner = user
                await interaction.response.defer()
                self.stop()
            else:
                await respond(interaction, "❌ Vedle! Na tuhle otázku už odpovídat nemůžeš.", ephemeral=True)
        return cb

    def reveal(self) -> None:
        for i, item in enumerate(self.children):
            if isinstance(item, discord.ui.Button):
                item.disabled = True
                if i == self.correct_index:
                    item.style = discord.ButtonStyle.success
                elif self.answer == i:
                    item.style = discord.ButtonStyle.danger


class DuelView(discord.ui.View):
    def __init__(self, a: discord.abc.User, b: discord.abc.User) -> None:
        super().__init__(timeout=None)
        self.a, self.b = a, b
        self.votes: Dict[int, str] = {}

    async def _vote(self, interaction: discord.Interaction, side: str) -> None:
        if interaction.user.id in (self.a.id, self.b.id):
            await respond(interaction, embed=error_embed("Duelanti hlasovat nemůžou – nech to na ostatních. 😇"), ephemeral=True)
            return
        self.votes[interaction.user.id] = side
        await respond(interaction, f"Hlas zapsán pro {'🔴' if side == 'a' else '🔵'}. (Můžeš ho změnit.)", ephemeral=True)

    @discord.ui.button(emoji="🔴", label="Hlasuj", style=discord.ButtonStyle.danger)
    async def vote_a(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        await self._vote(interaction, "a")

    @discord.ui.button(emoji="🔵", label="Hlasuj", style=discord.ButtonStyle.primary)
    async def vote_b(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        await self._vote(interaction, "b")


class Games(commands.Cog):
    def __init__(self, bot: JesusBot) -> None:
        self.bot = bot
        self._running: Set[int] = set()  # kanály, kde právě běží kvíz

    # ── kvíz ──
    @app_commands.command(name="biblicquiz", description="Biblický kvíz – sám, nebo s ostatními (kdo dřív, ten víc)")
    @app_commands.describe(obtiznost="Jak těžké otázky", pocet="Počet otázek", skupina="Hrát s ostatními v kanálu (kdo dřív odpoví správně)")
    @app_commands.choices(obtiznost=[
        app_commands.Choice(name="🟢 Lehká", value=1),
        app_commands.Choice(name="🟡 Střední", value=2),
        app_commands.Choice(name="🔴 Těžká", value=3),
        app_commands.Choice(name="🎲 Mix", value=0),
    ])
    async def biblicquiz(
        self,
        interaction: discord.Interaction,
        obtiznost: Optional[app_commands.Choice[int]] = None,
        pocet: app_commands.Range[int, 3, 15] = 10,
        skupina: bool = False,
    ) -> None:
        channel_id = interaction.channel_id or 0
        if channel_id in self._running:
            await respond(interaction, embed=error_embed("V tomhle kanálu už kvíz běží – počkej na konec."), ephemeral=True)
            return
        level = obtiznost.value if obtiznost and obtiznost.value else None
        questions = self.bot.content.quiz_round(pocet, level)
        self._running.add(channel_id)
        try:
            await self._run_quiz(interaction, questions, group=skupina)
        finally:
            self._running.discard(channel_id)

    async def _run_quiz(self, interaction: discord.Interaction, questions: List[QuizQuestion], *, group: bool) -> None:
        rng = random.Random()
        host = interaction.user
        total = len(questions)
        score = 0
        xp_points = 0
        scores: Dict[int, int] = {}
        names: Dict[int, str] = {}
        mode = "👥 Skupina – kdo dřív" if group else f"👤 {host.display_name}"
        intro = embed("🧠 Biblický kvíz", f"{mode} · {plural(total, 'otázka', 'otázky', 'otázek')}\nPřipravit…", Colors.GAME)
        await interaction.response.send_message(embed=intro)
        await asyncio.sleep(2)

        for i, q in enumerate(questions, 1):
            options, correct = q.shuffled_options(rng)
            timeout = 20 if group else 30
            view = QuestionView(options, host_id=host.id, group=group, timeout=timeout)
            view.correct_index = correct
            level_label = self.bot.content.quiz_levels.get(q.level, "")
            e = embed(f"🧠 Otázka {i}/{total}", f"**{q.q}**", Colors.GAME)
            e.set_footer(text=f"{level_label} · ⏱️ {timeout} s" + (f" · Skóre {score}/{i - 1}" if not group else ""))
            await interaction.edit_original_response(embed=e, view=view)
            timed_out = await view.wait()

            if group:
                if view.winner:
                    uid = view.winner.id
                    scores[uid] = scores.get(uid, 0) + XP_PER_LEVEL.get(q.level, 2)
                    names[uid] = view.winner.display_name
                    verdict = f"✅ **{discord.utils.escape_markdown(view.winner.display_name)}** byl(a) nejrychlejší!"
                else:
                    verdict = "⌛ Nikdo to netrefil."
            else:
                ok = view.answer == correct
                if ok:
                    score += 1
                    xp_points += XP_PER_LEVEL.get(q.level, 2)
                verdict = "✅ Správně!" if ok else ("⌛ Čas vypršel." if timed_out else "❌ Vedle.")
            view.reveal()
            r = embed(f"🧠 Otázka {i}/{total}", f"**{q.q}**\n\n{verdict}\nSprávně: **{q.a}**", Colors.SUCCESS if "✅" in verdict else Colors.WARN)
            if q.explain:
                r.add_field(name=f"📖 {q.ref}" if q.ref else "📖", value=q.explain, inline=False)
            await interaction.edit_original_response(embed=r, view=view)
            await asyncio.sleep(4 if i < total else 2)

        # výsledky
        if group:
            ranking = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
            lines = [f"{medal(n)} **{discord.utils.escape_markdown(names[uid])}** – {pts} b." for n, (uid, pts) in enumerate(ranking, 1)]
            res = embed("🏁 Konec kvízu", "\n".join(lines) or "Tentokrát nikdo nebodoval. Příště to vyjde! 🙏", Colors.GOLD)
            for uid, pts in ranking:
                await self._quiz_xp(uid, pts, interaction.guild)
            if ranking:
                res.set_footer(text="Body = XP (první 3 kvízy denně) · ✝️ Ježíš Bot")
        else:
            ratio = score / total if total else 0
            comment = "🏆 Výborně, znáš Písmo!" if ratio >= 0.9 else "👏 Pěkný výsledek!" if ratio >= 0.6 else "📖 Příště to bude lepší – zkus /verse!"
            gained = await self._quiz_xp(host.id, xp_points, interaction.guild)
            res = embed("🏁 Konec kvízu", f"**{score}/{total}** správně\n{comment}", Colors.SUCCESS if ratio >= 0.6 else Colors.WARN)
            res.add_field(name="XP", value=f"+{gained}" if gained else "0 (denní limit kvízů s XP vyčerpán)" if xp_points else "0")
        await interaction.edit_original_response(embed=res, view=None)
        await self.bot.bump(interaction.guild_id, "quizzes")

    async def _quiz_xp(self, user_id: int, points: int, guild: Optional[discord.Guild]) -> int:
        if points <= 0:
            return 0
        key = f"quizruns:{user_id}:{calendar.today().isoformat()}"
        runs = await self.bot.db.counter_get("daily", key)
        if runs >= QUIZ_XP_RUNS_PER_DAY:
            return 0
        await self.bot.db.counter_add("daily", key, 1)
        return await self.bot.award_xp(user_id, "game", amount=points, guild=guild)

    # ── veršový duel ──
    @app_commands.command(name="versfight", description="Veršový duel – ostatní hlasují, čí verš je lepší")
    @app_commands.describe(souper="S kým se chceš utkat")
    @app_commands.guild_only()
    async def versfight(self, interaction: discord.Interaction, souper: discord.Member) -> None:
        me = interaction.user
        if souper.bot or souper.id == me.id:
            await respond(interaction, embed=error_embed("Vyber si skutečného soupeře (ne sebe ani bota)."), ephemeral=True)
            return
        content = self.bot.content
        v1 = content.random_verse()
        v2 = content.random_verse(exclude=[v1.ref])
        view = DuelView(me, souper)
        e = embed("⚔️ Veršový duel", f"{me.mention} vs {souper.mention}\nHlasujte tlačítky – máte **30 s**!", Colors.ERROR)
        e.add_field(name=f"🔴 {me.display_name}", value=f"*„{truncate(v1.text, 400)}“*\n— {v1.ref}", inline=False)
        e.add_field(name=f"🔵 {souper.display_name}", value=f"*„{truncate(v2.text, 400)}“*\n— {v2.ref}", inline=False)
        await interaction.response.send_message(embed=e, view=view)
        await asyncio.sleep(30)
        view.stop()
        a = sum(1 for s in view.votes.values() if s == "a")
        b = sum(1 for s in view.votes.values() if s == "b")
        winner = me if a > b else souper if b > a else None
        if winner:
            await self.bot.award_xp(winner.id, "duel", amount=DUEL_XP, guild=interaction.guild)
            result = f"🏆 Vítězí {winner.mention}! (+{DUEL_XP} XP)"
        else:
            result = "🤝 Remíza – oba verše jsou krásné."
        e.description = f"{me.mention} vs {souper.mention}\n\n**Hlasy:** 🔴 {a} : {b} 🔵\n{result}"
        try:
            await interaction.edit_original_response(embed=e, view=None)
        except discord.HTTPException:
            pass
        await self.bot.bump(interaction.guild_id, "duels")


async def setup(bot: JesusBot) -> None:
    await bot.add_cog(Games(bot))
