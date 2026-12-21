from __future__ import annotations

import datetime as dt
import json
import random
import re

import pytest

from jesusbot.content import CONTENT_DIR, ContentError, load_content, normalize

CYRILLIC = re.compile(r"[\u0400-\u04FF]")

# Názvy her z v2.8.3 – každý musí dál najít svou hlášku.
V2_GAMES = [
    "League of Legends", "Counter-Strike 2", "Satisfactory", "Minecraft", "Mafia", "Mafia II", "Resident Evil 2",
    "Resident Evil 3", "Resident Evil 4", "Resident Evil 7", "Resident Evil 8", "KLETKA", "КЛЕТЬ Демо", "Ready or Not",
    "Roblox", "Counter-Strike: Global Offensive", "Dota 2", "Cyberpunk 2077", "Elden Ring", "Team Fortress 2", "Rust",
    "ARK: Survival Evolved", "Grand Theft Auto V", "Fall Guys", "Terraria", "Phasmophobia", "Valheim", "Among Us",
    "Rocket League", "The Witcher 3", "Red Dead Redemption 2", "Hades", "Tom Clancy's Rainbow Six Siege X", "Skyrim",
    "The Binding of Isaac: Rebirth", "Dead by Daylight", "Project Zomboid", "Half-Life", "Half-Life 2",
    "Half-Life: Alyx", "VALORANT", "Arena Breakout: Infinite", "Fallout", "Fallout 2", "Fallout 3",
    "Fallout: New Vegas", "Fallout 4", "Fallout 76", "Kingdom Come: Deliverance", "Kingdom Come: Deliverance II",
    "Outlast", "Outlast 2", "The Outlast Trials", "Escape from Tarkov", "The Last of Us", "Dark Souls III", "Starfield",
    "Forza Horizon 5", "Genshin Impact", "Schedule I", "Geometry Dash", "ARC Raiders", "The Forest",
    "Sons Of The Forest", "Fortnite",
]


@pytest.fixture(scope="module")
def content():
    return load_content()


def test_counts(content):
    s = content.stats()
    assert s["verses"] >= 250
    assert s["prayers"] >= 40
    assert s["games"] >= 200
    assert s["quiz"] >= 150
    assert s["quotes"] >= 40
    assert s["words"] >= 60


@pytest.mark.parametrize("name", V2_GAMES)
def test_v2_games_still_match(content, name):
    m = content.match_game(name)
    assert m.known and m.how == "exact", name
    assert m.game.lines("drsny"), name


def test_both_tones_have_lines_for_every_game(content):
    for g in content.games:
        m = content.match_game(g.name)
        line, _ = content.game_line(g.name, "cisty")
        assert line, g.name
        assert m.game is g


def test_clean_tone_never_returns_crude_line(content):
    rng = random.Random(0)
    crude = {x for g in content.games for x in g.drsny} - {x for g in content.games for x in g.cisty}
    for g in content.games:
        for _ in range(3):
            line, _ = content.game_line(g.name, "cisty", rng)
            assert line not in crude, (g.name, line)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("Tom Clancy's Rainbow Six® Siege X", "Tom Clancy's Rainbow Six Siege X"),
        ("Cyberpunk 2077 - Phantom Liberty", "Cyberpunk 2077"),
        ("Half-Life 2: Episode Two", "Half-Life 2"),
        ("Balatro Demo", "Balatro"),
        ("cs2", "Counter-Strike 2"),
        ("KCD-MP", "KCD-MP"),
        ("Minecraft Dungeons", "Minecraft"),
    ],
)
def test_game_matching_variants(content, raw, expected):
    assert content.match_game(raw).display_name == expected


def test_unknown_game_gets_genre_or_generic(content):
    line, m = content.game_line("Úplně Neznámá Hra 3000", "drsny")
    assert line and not m.known
    line, m = content.game_line("Some Zombie Survival Thing", "cisty")
    assert m.genre is not None and m.genre.key == "survival"


def test_no_cyrillic_outside_game_names(content):
    texts = [v.text for v in content.verses] + [p.text for p in content.prayers]
    texts += [x for c in content.blessing_categories.values() for x in c["cisty"] + c["drsny"]]
    texts += [x for g in content.games for x in g.cisty + g.drsny]
    texts += [q.q for q in content.quiz] + [q.a for q in content.quiz] + [q.text for q in content.quotes]
    bad = [t for t in texts if CYRILLIC.search(t)]
    assert not bad, bad[:3]


def test_verse_of_day_is_stable(content):
    d = dt.date(2026, 12, 21)
    assert content.verse_of_day(d).ref == content.verse_of_day(d).ref
    assert content.verse_of_day(d, salt="1") is not None
    refs = {content.verse_of_day(d + dt.timedelta(days=i)).ref for i in range(30)}
    assert len(refs) > 20  # verš se mění den ode dne


def test_quiz_options(content):
    rng = random.Random(1)
    for q in content.quiz:
        opts, idx = q.shuffled_options(rng)
        assert opts[idx] == q.a and len(set(opts)) == 4


def test_prayer_search(content):
    assert content.prayer("otcenas") is not None
    assert content.search_prayers("otče")[0].id == "otcenas"
    assert len(content.search_prayers("")) <= 25


def test_roll_blessing_weights(content):
    rng = random.Random(2)
    tiers = [content.roll_blessing(rng)[0].key for _ in range(2000)]
    assert tiers.count("bezne") > tiers.count("legendarni")


def test_extra_games_from_admin_file(tmp_path):
    (tmp_path / "games.json").write_text(
        json.dumps({"games": [
            {"name": "Minecraft", "cisty": ["Vlastní hláška správce."]},
            {"name": "Moje Indie Hra", "aliases": ["mih"], "cisty": ["Ať se daří!"]},
            {"name": "Rozbitá", "genre": "neexistuje"},
        ]}, ensure_ascii=False),
        encoding="utf-8",
    )
    c = load_content(extra_dir=tmp_path)
    assert "Vlastní hláška správce." in c.match_game("Minecraft").game.cisty
    assert c.match_game("mih").display_name == "Moje Indie Hra"
    assert c.stats()["extra_games"] >= 1


def test_broken_extra_file_does_not_crash(tmp_path):
    (tmp_path / "games.json").write_text("{ rozbité", encoding="utf-8")
    c = load_content(extra_dir=tmp_path)
    assert c.games


def test_broken_builtin_content_fails_loudly(tmp_path):
    for f in CONTENT_DIR.glob("*.json"):
        (tmp_path / f.name).write_bytes(f.read_bytes())
    data = json.loads((tmp_path / "quiz.json").read_text(encoding="utf-8"))
    data["questions"][0]["wrong"] = ["jen jedna"]
    (tmp_path / "quiz.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ContentError):
        load_content(base_dir=tmp_path)


def test_normalize():
    assert normalize("Counter-Strike™ 2") == "counter strike 2"
    assert normalize("Příliš Žluťoučký") == "prilis zlutoucky"
