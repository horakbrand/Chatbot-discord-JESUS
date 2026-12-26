"""Minihry, parta na hraní a karta profilu – skládání kol a karet bez Discordu."""

from __future__ import annotations

import random
from types import SimpleNamespace

import discord
import pytest

from jesusbot.cogs.minigames import (
    ALPHABET,
    GAP,
    HANGMAN_LIVES,
    XP_WINS_PER_DAY,
    Hangman,
    HangmanView,
    ResultView,
    RoundMaker,
    Session,
    base_letter,
    book_of,
    hangman_embed,
)
from jesusbot.cogs.squad import expire, new_squad, squad_action, squad_view
from jesusbot.cogs.stats import profile_view
from jesusbot.content import load_content

from .test_bot import bot  # noqa: F401  (fixture s plně načteným botem)

CONTENT = load_content()


def _fits(view: discord.ui.LayoutView) -> None:
    assert view.total_children_count <= 40
    assert view.content_length() <= 4000
    view.to_components()


# ── kola se 4 možnostmi ──────────────────────────────────────────────────────
@pytest.mark.parametrize("kind", ["vers", "kniha", "citat"])
def test_rounds_are_valid(kind):
    maker = RoundMaker(CONTENT)
    rng = random.Random(7)
    for _ in range(200):
        r = maker.make(kind, rng)
        assert len(r.options) == 4 and len(set(o.casefold() for o in r.options)) == 4, r.options
        assert 0 <= r.correct < 4
        assert all(1 <= len(o) <= 80 for o in r.options)
        assert len(r.prompt) < 1500 and len(r.reveal) < 1500


def test_verse_gap_hides_the_answer():
    maker = RoundMaker(CONTENT)
    rng = random.Random(1)
    for _ in range(100):
        r = maker.verse_gap(rng)
        assert GAP in r.prompt and GAP not in r.reveal
        assert r.answer in r.reveal
        # žádná špatná možnost se ve verši nevyskytuje (jinak by byla taky „správně“)
        for i, opt in enumerate(r.options):
            if i != r.correct:
                assert opt.casefold() not in {w.casefold() for w in r.reveal.replace("„", " ").split()}


def test_book_round_is_not_always_psalms():
    maker = RoundMaker(CONTENT)
    rng = random.Random(3)
    answers = [maker.book(rng).answer for _ in range(300)]
    assert answers.count("Žalm") < 60  # Žalmů je ve verších čtvrtina, kniha se losuje napřed
    assert book_of("1. Korintským 13,4") == "1. Korintským"


# ── šibenice ─────────────────────────────────────────────────────────────────
def test_alphabet_covers_all_words_and_fits_buttons():
    assert len(ALPHABET) + 1 <= 25  # + tlačítko Celé slovo
    for w in CONTENT.words:
        assert all(base_letter(ch) in ALPHABET for ch in w.word), w.word


def test_hangman_letters_reveal_accented_variants():
    g = Hangman("MOJŽÍŠ", "postavy", "Vyvedl lid z Egypta")
    assert g.masked == "_ _ _ _ _ _"
    assert g.guess("Z") is True and g.masked == "_ _ _ Ž _ _"
    assert g.guess("I") is True and g.guess("i") is None  # podruhé se nepočítá
    assert g.guess("Q") is False and g.misses == 1
    for letter in "MOJS":
        g.guess(letter)
    assert g.solved and not g.lost


def test_hangman_word_guess_ignores_diacritics_and_costs_a_life():
    g = Hangman("MOJŽÍŠ", "postavy", "")
    assert g.guess_word("aron") is False and g.misses == 1
    assert g.guess_word("mojzis") is True and g.solved


def test_hangman_loses_after_all_lives():
    g = Hangman("DAVID", "postavy", "")
    for letter in "BCEFGHK":
        g.guess(letter)
    assert g.misses == HANGMAN_LIVES and g.lost and g.guess("A") is None
    e = hangman_embed(g, host="Tester", group=False, categories=CONTENT.word_categories)
    assert "DAVID" in e.description


async def test_hangman_view_fits_one_message(bot):  # noqa: F811
    cog = bot.get_cog("Minigames")
    view = HangmanView(cog, Session("sibenice", 1, "Tester", False, None), Hangman("ABRAHAM", "postavy", ""))
    assert len(view.children) == 25
    assert max(item.row for item in view.children) == 4
    view.stop()
    ResultView(cog, Session("vers", 1, "Tester", False, None), ["a", "b", "c", "d"], 1, 2).stop()


async def test_minigame_xp_only_for_first_wins_per_day(bot):  # noqa: F811
    cog = bot.get_cog("Minigames")
    user = SimpleNamespace(id=777, display_name="Tester")
    session = Session("vers", 777, "Tester", False, None)
    gained = [await cog.award(user, session) for _ in range(XP_WINS_PER_DAY + 2)]
    assert all(g > 0 for g in gained[:XP_WINS_PER_DAY]) and gained[XP_WINS_PER_DAY:] == [0, 0]


async def test_minigame_command_group_registered(bot):  # noqa: F811
    group = bot.tree.get_command("minihra")
    assert group is not None and {c.name for c in group.commands} == {"vers", "kniha", "citat", "sibenice"}


# ── parta na hraní ───────────────────────────────────────────────────────────
def test_squad_join_fill_and_close():
    s = new_squad(guild_id=1, channel_id=2, host_id=10, game="CS2", slots=3, when="ve 20:00", now=0)
    assert squad_action(s, "join", 10, now=1) == "Už jsi na seznamu. 👍"
    assert squad_action(s, "join", 11, now=1) is None and not s["closed"]
    assert squad_action(s, "leave", 10, now=1).startswith("Tahle parta je tvoje")
    assert squad_action(s, "join", 12, now=1) is None and s["closed"] == "full"
    assert squad_action(s, "join", 13, now=1) == "Tahle parta už je uzavřená."


def test_squad_close_only_host_or_admin_and_expiry():
    s = new_squad(guild_id=1, channel_id=2, host_id=10, game="Valheim", slots=None, when=None, now=0)
    assert squad_action(s, "close", 11, now=1) == "Partu může uzavřít její zakladatel nebo člen s oprávněním spravovat zprávy."
    assert squad_action(s, "close", 11, is_admin=True, now=1) is None and s["closed"] == "closed"
    s2 = new_squad(guild_id=1, channel_id=2, host_id=10, game="Valheim", slots=None, when=None, now=0)
    assert not expire(s2, now=60) and expire(s2, now=3 * 3600) and s2["closed"] == "expired"


def test_squad_card_fits_and_has_no_buttons_when_closed():
    s = new_squad(guild_id=1, channel_id=2, host_id=10, game="X" * 100, slots=20, when="hned", now=0)
    for uid in range(11, 30):
        squad_action(s, "join", uid, now=1)
    view = squad_view(s)
    _fits(view)
    assert s["closed"] == "full"
    assert not [c for c in view.walk_children() if isinstance(c, (discord.ui.Button, discord.ui.DynamicItem))]
    open_view = squad_view(new_squad(guild_id=1, channel_id=2, host_id=10, game="CS2", slots=None, when=None, now=0))
    ids = {c.custom_id for c in open_view.walk_children() if isinstance(c, discord.ui.DynamicItem)}
    assert ids == {"jesus:squad:join", "jesus:squad:leave", "jesus:squad:close"}


# ── karta profilu ────────────────────────────────────────────────────────────
def test_profile_card_fits():
    import datetime as dt

    view = profile_view(
        name="Někdo s dlouhým jménem" * 3, avatar_url="https://cdn.discordapp.com/embed/avatars/0.png", xp=1530,
        rank=3, games=[(f"Hra {i} " + "x" * 60, 120.5 - i) for i in range(5)], n_games=12, total_hours=480.25,
        member_since=dt.date(2025, 1, 6), guild_name="Server",
    )
    _fits(view)
    text = "".join(c.content for c in view.walk_children() if isinstance(c, discord.ui.TextDisplay))
    assert "1 530 XP" in text and "3.** na serveru" in text and "6. ledna 2025" in text


def test_profile_card_without_games():
    view = profile_view(name="X", avatar_url="https://x/y.png", xp=0, rank=None, games=[], n_games=0,
                        total_hours=0)
    text = "".join(c.content for c in view.walk_children() if isinstance(c, discord.ui.TextDisplay))
    assert "Zatím žádné odehrané hry" in text
