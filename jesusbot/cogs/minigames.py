"""Minihry: /minihra vers | kniha | citat | sibenice.

- každá hra je JEDNA zpráva, která se upravuje (tlačítko 🔁 Další ji použije znovu),
- hraje ten, kdo hru spustil; se `skupina` může tipovat kdokoli v kanálu (kdo dřív, ten vyhraje),
- XP jen z prvních 3 vyhraných miniher za den (proti farmení), statistika `minigames`.

Kola se skládají čistými funkcemi nad obsahem bota (RoundMaker, Hangman) – dají se testovat
bez Discordu.
"""

from __future__ import annotations

import logging
import random
import re
import unicodedata
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Dict, List, Optional, Set

import discord
from discord import app_commands
from discord.ext import commands

from ..content import Content, Word
from ..core import calendar
from ..core.ui import Colors, embed, error_embed, respond, truncate

if TYPE_CHECKING:
    from ..core.bot import JesusBot

log = logging.getLogger(__name__)

LETTERS = ["🇦", "🇧", "🇨", "🇩"]
KINDS = {
    "vers": "📖 Doplň verš",
    "kniha": "📚 Ze které knihy?",
    "citat": "💬 Kdo to řekl?",
    "sibenice": "🪢 Šibenice",
}
XP = {"vers": 3, "kniha": 3, "citat": 3, "sibenice": 5}
XP_WINS_PER_DAY = 3
CHOICE_TIMEOUT = 45  # s na odpověď
RESULT_TIMEOUT = 120  # jak dlouho jde kliknout na 🔁 Další
HANGMAN_TIMEOUT = 180  # s bez tahu → konec
HANGMAN_LIVES = 7
HANGMAN_HINT_AFTER = 3  # nápověda po tolika chybách
GAP = "▁▁▁▁▁"
MIN_GAP_WORD = 5

# Šibenice: písmena bez diakritiky (A odkryje i Á). Q a W v obsahu nejsou → 24 písmen + tlačítko
# „Celé slovo“ = přesně 25 tlačítek, víc jich do zprávy nejde.
ALPHABET = "ABCDEFGHIJKLMNOPRSTUVXYZ"

_WORD_RE = re.compile(r"[^\W\d_]+", re.UNICODE)
_BOOK_RE = re.compile(r"^(.*?)\s+\d+,")


def strip_accents(text: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch))


def base_letter(ch: str) -> str:
    return strip_accents(ch).upper()


def book_of(ref: str) -> str:
    """„1. Korintským 13,4“ → „1. Korintským“."""
    m = _BOOK_RE.match(ref)
    return m.group(1) if m else ref


# ──────────────────────────────────────────────────────────────────────────────
#  Kola s výběrem ze 4 možností
# ──────────────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Round:
    kind: str
    prompt: str  # otázka (markdown)
    options: List[str]
    correct: int
    reveal: str  # co se ukáže po odpovědi

    @property
    def answer(self) -> str:
        return self.options[self.correct]


class RoundMaker:
    def __init__(self, content: Content) -> None:
        self.content = content
        self.by_book: Dict[str, list] = {}
        for v in content.verses:
            self.by_book.setdefault(book_of(v.ref), []).append(v)
        self.books = sorted(self.by_book)
        words: Dict[str, str] = {}
        for v in content.verses:
            for w in _WORD_RE.findall(v.text):
                if len(w) >= MIN_GAP_WORD:
                    words.setdefault(w.casefold(), w)
        self.gap_words = list(words.values())

    def make(self, kind: str, rng: Optional[random.Random] = None) -> Round:
        rng = rng or random.Random()
        return {"vers": self.verse_gap, "kniha": self.book, "citat": self.quote}[kind](rng)

    def verse_gap(self, rng: random.Random) -> Round:
        """Verš s jedním vynechaným slovem; špatné možnosti jsou podobně dlouhá slova z jiných veršů."""
        for _ in range(50):
            v = rng.choice(self.content.verses)
            spots = [m for m in _WORD_RE.finditer(v.text) if len(m.group()) >= MIN_GAP_WORD]
            if not spots:
                continue
            spot = rng.choice(spots)
            answer = spot.group()
            in_verse = {w.casefold() for w in _WORD_RE.findall(v.text)}
            similar = [
                w for w in self.gap_words
                if w.casefold() not in in_verse and abs(len(w) - len(answer)) <= 2 and w[0].isupper() == answer[0].isupper()
            ]
            if len(similar) < 3:
                continue
            options = [answer, *rng.sample(similar, 3)]
            rng.shuffle(options)
            masked = v.text[: spot.start()] + GAP + v.text[spot.end():]
            return Round(
                "vers", f"*„{truncate(masked, 700)}“*\n— **{v.ref}**", options, options.index(answer),
                f"*„{truncate(v.text, 700)}“*\n— **{v.ref}**",
            )
        raise RuntimeError("Nepodařilo se složit kolo „vers“ – málo veršů v obsahu")

    def book(self, rng: random.Random) -> Round:
        """Nejdřív náhodná kniha, pak verš z ní – jinak by skoro pořád vyhrávaly Žalmy."""
        answer = rng.choice(self.books)
        v = rng.choice(self.by_book[answer])
        options = [answer, *rng.sample([b for b in self.books if b != answer], 3)]
        rng.shuffle(options)
        return Round("kniha", f"*„{truncate(v.text, 700)}“*", options, options.index(answer), f"— **{v.ref}**")

    def quote(self, rng: random.Random) -> Round:
        q = rng.choice(self.content.quotes)
        options = [q.who, *q.wrong[:3]]
        rng.shuffle(options)
        reveal = f"Autor výroku: **{q.who}**" + (f" · {q.ref}" if q.ref else "")
        return Round("citat", f"*„{q.text}“*", options, options.index(q.who), reveal)


# ──────────────────────────────────────────────────────────────────────────────
#  Šibenice
# ──────────────────────────────────────────────────────────────────────────────
@dataclass
class Hangman:
    word: str
    category: str
    hint: str
    guessed: Set[str] = field(default_factory=set)  # tipnutá písmena bez diakritiky
    wrong: List[str] = field(default_factory=list)
    misses: int = 0

    def __post_init__(self) -> None:
        self.word = self.word.upper()
        # písmeno, které na tlačítkách není, se rovnou odkryje (vlastní obsah apod.)
        self.guessed |= {base_letter(ch) for ch in self.word if base_letter(ch) not in ALPHABET}

    @property
    def lives_left(self) -> int:
        return max(0, HANGMAN_LIVES - self.misses)

    @property
    def masked(self) -> str:
        return " ".join(ch if base_letter(ch) in self.guessed else "_" for ch in self.word)

    @property
    def solved(self) -> bool:
        return all(base_letter(ch) in self.guessed for ch in self.word)

    @property
    def lost(self) -> bool:
        return self.misses >= HANGMAN_LIVES and not self.solved

    @property
    def over(self) -> bool:
        return self.solved or self.lost

    def guess(self, letter: str) -> Optional[bool]:
        """True = zásah, False = vedle, None = už tipnuté / konec hry."""
        letter = base_letter(letter)
        if self.over or letter in self.guessed or letter in self.wrong:
            return None
        if any(base_letter(ch) == letter for ch in self.word):
            self.guessed.add(letter)
            return True
        self.wrong.append(letter)
        self.misses += 1
        return False

    def guess_word(self, text: str) -> Optional[bool]:
        if self.over:
            return None
        if base_letter("".join(text.split())) == base_letter(self.word):
            self.guessed |= {base_letter(ch) for ch in self.word}
            return True
        self.misses += 1
        return False


def hangman_embed(game: Hangman, *, host: str, group: bool, categories: Dict[str, str], note: str = "") -> discord.Embed:
    hearts = "❤️" * game.lives_left + "🖤" * (HANGMAN_LIVES - game.lives_left)
    lines = [f"`{game.masked}`", "", f"{categories.get(game.category, game.category)} · {len(game.word)} písmen", hearts]
    if game.misses >= HANGMAN_HINT_AFTER and game.hint and not game.over:
        lines.append(f"💡 *{game.hint}*")
    if game.wrong:
        lines.append(f"-# Vedle: {', '.join(game.wrong)}")
    if game.solved:
        lines += ["", f"✅ **{game.word}**" + (f" – {game.hint}" if game.hint else "")]
    elif game.lost:
        lines += ["", f"💀 Došly pokusy. Hledané slovo: **{game.word}**" + (f" – {game.hint}" if game.hint else "")]
    if note:
        lines += ["", note]
    color = Colors.SUCCESS if game.solved else Colors.WARN if game.lost else Colors.GAME
    e = embed(KINDS["sibenice"], "\n".join(lines), color)
    who = "👥 Hádat může kdokoli v kanálu" if group else f"👤 {host}"
    e.set_footer(text=f"{who} · lze hádat bez diakritiky · ✝️ Ježíš Bot")
    return e


# ──────────────────────────────────────────────────────────────────────────────
#  Pohledy
# ──────────────────────────────────────────────────────────────────────────────
@dataclass
class Session:
    kind: str
    host_id: int
    host_name: str
    group: bool
    guild: Optional[discord.Guild]

    def may_play(self, user: discord.abc.User) -> bool:
        return self.group or user.id == self.host_id


async def _not_yours(interaction: discord.Interaction) -> None:
    await respond(interaction, embed=error_embed("Tato hra patří jinému hráči. Vlastní spustíš příkazem `/minihra`."), ephemeral=True)


class ChoiceView(discord.ui.View):
    def __init__(self, cog: Minigames, session: Session, rnd: Round) -> None:
        super().__init__(timeout=CHOICE_TIMEOUT)
        self.cog = cog
        self.session = session
        self.round = rnd
        self.locked: Set[int] = set()
        self.finished = False
        self.message: Optional[discord.Message] = None
        for i, opt in enumerate(rnd.options):
            b = discord.ui.Button(label=truncate(opt, 80), emoji=LETTERS[i], style=discord.ButtonStyle.secondary, row=i // 2)
            b.callback = self._answer(i)
            self.add_item(b)

    def question_embed(self) -> discord.Embed:
        e = embed(KINDS[self.round.kind], self.round.prompt, Colors.GAME)
        who = "👥 Bod získá nejrychlejší správná odpověď" if self.session.group else f"👤 {self.session.host_name}"
        e.set_footer(text=f"{who} · ⏱️ {CHOICE_TIMEOUT} s · ✝️ Ježíš Bot")
        return e

    def _answer(self, index: int):
        async def callback(interaction: discord.Interaction) -> None:
            user = interaction.user
            if not self.session.may_play(user):
                await _not_yours(interaction)
                return
            if self.finished:
                await interaction.response.defer()
                return
            if user.id in self.locked:
                await respond(interaction, embed=error_embed("Na tuhle otázku už jsi odpověděl(a)."), ephemeral=True)
                return
            if self.session.group and index != self.round.correct:
                self.locked.add(user.id)
                await respond(interaction, "❌ To není správně. Další pokus máš až u nové otázky.", ephemeral=True)
                return
            self.finished = True
            self.stop()
            winner = user if index == self.round.correct else None
            e, view = await self.cog.result(self.session, self.round, chosen=index, winner=winner)
            await interaction.response.edit_message(embed=e, view=view)
            view.message = interaction.message

        return callback

    async def on_timeout(self) -> None:
        if self.finished or self.message is None:
            return
        self.finished = True
        e, view = await self.cog.result(self.session, self.round, chosen=None, winner=None)
        try:
            await self.message.edit(embed=e, view=view)
            view.message = self.message
        except discord.HTTPException:
            pass


class ResultView(discord.ui.View):
    """Odpovědi po vyhodnocení (zelená = správně) a tlačítko 🔁 Další."""

    def __init__(self, cog: Minigames, session: Session, options: List[str] = (), correct: int = -1,
                 chosen: Optional[int] = None) -> None:
        super().__init__(timeout=RESULT_TIMEOUT)
        self.cog = cog
        self.session = session
        self.message: Optional[discord.Message] = None
        for i, opt in enumerate(options):
            style = discord.ButtonStyle.success if i == correct else (
                discord.ButtonStyle.danger if i == chosen else discord.ButtonStyle.secondary
            )
            self.add_item(discord.ui.Button(label=truncate(opt, 80), emoji=LETTERS[i], style=style, disabled=True, row=i // 2))
        again = discord.ui.Button(label="Další" if session.kind != "sibenice" else "Nové slovo", emoji="🔁",
                                  style=discord.ButtonStyle.primary, row=2)
        again.callback = self._again
        self.add_item(again)

    async def _again(self, interaction: discord.Interaction) -> None:
        if not self.session.may_play(interaction.user):
            await _not_yours(interaction)
            return
        self.stop()
        e, view = self.cog.new_round(self.session)
        await interaction.response.edit_message(embed=e, view=view)
        view.message = interaction.message

    async def on_timeout(self) -> None:
        if self.message is None:
            return
        for item in self.children:
            if isinstance(item, discord.ui.Button) and item.label in ("Další", "Nové slovo"):
                self.remove_item(item)
        try:
            await self.message.edit(view=self if self.children else None)
        except discord.HTTPException:
            pass


class HangmanView(discord.ui.View):
    def __init__(self, cog: Minigames, session: Session, game: Hangman) -> None:
        super().__init__(timeout=HANGMAN_TIMEOUT)
        self.cog = cog
        self.session = session
        self.game = game
        self.message: Optional[discord.Message] = None
        for i, letter in enumerate(ALPHABET):
            b = discord.ui.Button(label=letter, row=i // 5)
            b.callback = self._letter(letter)
            self.add_item(b)
        word = discord.ui.Button(label="Celé slovo", emoji="✍️", style=discord.ButtonStyle.primary, row=4)
        word.callback = self._word
        self.add_item(word)
        self.refresh()

    def refresh(self) -> None:
        for item in self.children:
            if not isinstance(item, discord.ui.Button):
                continue
            if item.label in self.game.guessed:
                item.style, item.disabled = discord.ButtonStyle.success, True
            elif item.label in self.game.wrong:
                item.style, item.disabled = discord.ButtonStyle.danger, True
            elif item.label != "Celé slovo":
                item.style = discord.ButtonStyle.secondary

    def render(self, note: str = "") -> discord.Embed:
        return hangman_embed(self.game, host=self.session.host_name, group=self.session.group,
                             categories=self.cog.bot.content.word_categories, note=note)

    async def apply(self, interaction: discord.Interaction, hit: Optional[bool]) -> None:
        if hit is None:
            await interaction.response.defer()
            return
        if not self.game.over:
            self.refresh()
            await interaction.response.edit_message(embed=self.render(), view=self)
            return
        self.stop()
        winner = interaction.user if self.game.solved else None
        e, view = await self.cog.hangman_result(self.session, self, winner)
        await interaction.response.edit_message(embed=e, view=view)
        view.message = interaction.message

    def _letter(self, letter: str):
        async def callback(interaction: discord.Interaction) -> None:
            if not self.session.may_play(interaction.user):
                await _not_yours(interaction)
                return
            await self.apply(interaction, self.game.guess(letter))

        return callback

    async def _word(self, interaction: discord.Interaction) -> None:
        if not self.session.may_play(interaction.user):
            await _not_yours(interaction)
            return
        await interaction.response.send_modal(GuessWordModal(self))

    async def on_timeout(self) -> None:
        if self.game.over or self.message is None:
            return
        self.game.misses = HANGMAN_LIVES  # vypršelo = prohra
        e, view = await self.cog.hangman_result(self.session, self, None, note="⌛ Hra skončila kvůli neaktivitě.")
        try:
            await self.message.edit(embed=e, view=view)
            view.message = self.message
        except discord.HTTPException:
            pass


class GuessWordModal(discord.ui.Modal):
    def __init__(self, view: HangmanView) -> None:
        super().__init__(title="Celé slovo", timeout=HANGMAN_TIMEOUT)
        self.view = view
        self.text: discord.ui.TextInput = discord.ui.TextInput(max_length=30, placeholder="Třeba MOJŽÍŠ")
        self.add_item(discord.ui.Label(
            text="Jaké je to slovo?", description="Diakritiku psát nemusíš · chybný tip stojí jeden život", component=self.text,
        ))

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.view.apply(interaction, self.view.game.guess_word(self.text.value))


# ──────────────────────────────────────────────────────────────────────────────
#  Cog
# ──────────────────────────────────────────────────────────────────────────────
class Minigames(commands.Cog):
    minihra = app_commands.Group(name="minihra", description="Krátké biblické minihry – verše, knihy, citáty, šibenice")

    def __init__(self, bot: JesusBot) -> None:
        self.bot = bot
        self.rounds = RoundMaker(bot.content)
        self.rng = random.Random()

    # ── příkazy ──
    @minihra.command(name="vers", description="Doplň chybějící slovo ve verši")
    @app_commands.describe(skupina="Hrát s ostatními v kanálu (bod získá nejrychlejší správná odpověď)")
    async def vers(self, interaction: discord.Interaction, skupina: bool = False) -> None:
        await self.start(interaction, "vers", skupina)

    @minihra.command(name="kniha", description="Ze které biblické knihy pochází tento verš?")
    @app_commands.describe(skupina="Hrát s ostatními v kanálu (bod získá nejrychlejší správná odpověď)")
    async def kniha(self, interaction: discord.Interaction, skupina: bool = False) -> None:
        await self.start(interaction, "kniha", skupina)

    @minihra.command(name="citat", description="Poznej biblickou postavu podle výroku")
    @app_commands.describe(skupina="Hrát s ostatními v kanálu (bod získá nejrychlejší správná odpověď)")
    async def citat(self, interaction: discord.Interaction, skupina: bool = False) -> None:
        await self.start(interaction, "citat", skupina)

    @minihra.command(name="sibenice", description="Šibenice s biblickými jmény, místy a pojmy")
    @app_commands.describe(skupina="Hádat s ostatními v kanálu")
    async def sibenice(self, interaction: discord.Interaction, skupina: bool = False) -> None:
        await self.start(interaction, "sibenice", skupina)

    # ── hra ──
    async def start(self, interaction: discord.Interaction, kind: str, group: bool) -> None:
        if kind == "sibenice" and not self.bot.content.words or kind == "citat" and not self.bot.content.quotes:
            await respond(interaction, embed=error_embed("Tuhle minihru teď nemám z čeho sestavit. Zkus jinou."), ephemeral=True)
            return
        session = Session(kind, interaction.user.id, interaction.user.display_name, group, interaction.guild)
        e, view = self.new_round(session)
        await interaction.response.send_message(embed=e, view=view)
        try:
            view.message = await interaction.original_response()
        except discord.HTTPException:
            view.message = None

    def new_round(self, session: Session):
        if session.kind == "sibenice":
            w: Word = self.rng.choice(self.bot.content.words)
            view = HangmanView(self, session, Hangman(w.word, w.cat, w.hint))
            return view.render(), view
        view = ChoiceView(self, session, self.rounds.make(session.kind, self.rng))
        return view.question_embed(), view

    async def result(self, session: Session, rnd: Round, *, chosen: Optional[int], winner: Optional[discord.abc.User]):
        if winner is not None:
            name = discord.utils.escape_markdown(winner.display_name)
            verdict = f"✅ **{name}** to trefil(a)!" if session.group else "✅ Správně!"
        elif chosen is None:
            verdict = "⌛ Čas vypršel." if not session.group else "⌛ Nikdo neodpověděl správně."
        else:
            verdict = "❌ Vedle."
        lines = [rnd.prompt if rnd.kind != "vers" else rnd.reveal, "", verdict, f"Správně: **{rnd.answer}**"]
        if rnd.kind != "vers":
            lines.append(rnd.reveal)
        gained = await self.award(winner, session) if winner is not None else 0
        if gained:
            lines.append(f"-# +{gained} XP")
        e = embed(KINDS[rnd.kind], "\n".join(lines), Colors.SUCCESS if winner is not None else Colors.WARN)
        e.set_footer(text="🔁 Tlačítkem Další spustíš novou otázku · ✝️ Ježíš Bot")
        await self.bot.bump(session.guild.id if session.guild else None, "minigames")
        return e, ResultView(self, session, rnd.options, rnd.correct, chosen)

    async def hangman_result(self, session: Session, view: HangmanView, winner: Optional[discord.abc.User], note: str = ""):
        gained = await self.award(winner, session) if winner is not None else 0
        if winner is not None and session.group:
            note = (note + "\n" if note else "") + f"🏆 Uhodl(a) **{discord.utils.escape_markdown(winner.display_name)}**"
        if gained:
            note = (note + "\n" if note else "") + f"-# +{gained} XP"
        await self.bot.bump(session.guild.id if session.guild else None, "minigames")
        return view.render(note), ResultView(self, session)

    async def award(self, user: discord.abc.User, session: Session) -> int:
        """XP za výhru – jen z prvních XP_WINS_PER_DAY vyhraných miniher za den."""
        key = f"minigames:{user.id}:{calendar.today().isoformat()}"
        if await self.bot.db.counter_get("daily", key) >= XP_WINS_PER_DAY:
            return 0
        await self.bot.db.counter_add("daily", key, 1)
        return await self.bot.award_xp(user.id, "game", amount=XP[session.kind], guild=session.guild)


async def setup(bot: JesusBot) -> None:
    await bot.add_cog(Minigames(bot))
