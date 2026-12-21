"""Obsah bota: verše, modlitby, požehnání, katalog her, kvízy.

Data jsou v JSON souborech vedle tohoto modulu. Správce bota může přidat vlastní
hry a hlášky do ``storage/content/games.json`` (stejný formát) – ten soubor
aktualizace bota nikdy nepřepíše a jeho obsah se k vestavěnému katalogu přimíchá.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import logging
import random
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

log = logging.getLogger(__name__)

CONTENT_DIR = Path(__file__).resolve().parent
TONES = ("cisty", "drsny")

# Limity Discordu, které obsah nesmí překročit
MAX_EMBED_DESCRIPTION = 4096
MAX_LINE = 400
MAX_OPTION = 80  # label tlačítka / volby


class ContentError(Exception):
    """Obsah je poškozený nebo nevalidní (chyba v JSON)."""


# ──────────────────────────────────────────────────────────────────────────────
#  Normalizace názvů her
# ──────────────────────────────────────────────────────────────────────────────
_STRIP_CHARS = re.compile(r"[™®©]")
_NON_WORD = re.compile(r"[^\w]+", re.UNICODE)
_PAREN = re.compile(r"\s*[\(\[].*?[\)\]]\s*")
_SUFFIXES = (
    "demo", "playtest", "beta", "open beta", "early access", "alpha",
    "enhanced edition", "definitive edition", "remastered", "remaster", "goty",
    "game of the year edition", "complete edition", "deluxe edition", "ultimate edition",
    "anniversary edition", "special edition", "director s cut", "standard edition",
    "pc", "steam", "launcher", "beta branch",
)


def normalize(text: str) -> str:
    """„Tom Clancy's Rainbow Six® Siege“ → „tom clancy s rainbow six siege“."""
    text = _STRIP_CHARS.sub("", text or "")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = _NON_WORD.sub(" ", text.casefold())
    return " ".join(text.split())


def _candidates(name: str) -> List[str]:
    """Varianty názvu od nejpřesnější: celý, bez závorek, před pomlčkou/dvojtečkou, bez přípon."""
    out: List[str] = []

    def add(s: str) -> None:
        n = normalize(s)
        if n and n not in out:
            out.append(n)

    add(name)
    no_paren = _PAREN.sub(" ", name)
    add(no_paren)
    for sep in (" - ", " – ", " — ", ": "):
        if sep in no_paren:
            add(no_paren.split(sep, 1)[0])
    for base in list(out):
        changed = True
        cur = base
        while changed:
            changed = False
            for suf in _SUFFIXES:
                if cur.endswith(" " + suf):
                    cur = cur[: -len(suf) - 1].strip()
                    changed = True
            add(cur)
    return out


def _contains_word(haystack: str, needle: str) -> bool:
    return f" {needle} " in f" {haystack} "


def stable_index(key: str, n: int) -> int:
    """Deterministický index 0..n-1 (stejný po restartu – na rozdíl od hash())."""
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % max(n, 1)


# ──────────────────────────────────────────────────────────────────────────────
#  Datové třídy
# ──────────────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class Verse:
    ref: str
    text: str
    topics: Tuple[str, ...]


@dataclass(frozen=True)
class Prayer:
    id: str
    title: str
    emoji: str
    category: str
    tags: Tuple[str, ...]
    text: str


@dataclass(frozen=True)
class Genre:
    key: str
    label: str
    keywords: Tuple[str, ...]
    cisty: Tuple[str, ...]
    drsny: Tuple[str, ...]

    def lines(self, tone: str) -> Tuple[str, ...]:
        return self.cisty + self.drsny if tone == "drsny" else self.cisty


@dataclass
class Game:
    name: str
    aliases: List[str]
    genre: Optional[str]
    cisty: List[str]
    drsny: List[str]

    def lines(self, tone: str) -> List[str]:
        return self.cisty + self.drsny if tone == "drsny" else list(self.cisty)


@dataclass(frozen=True)
class GameMatch:
    query: str
    game: Optional[Game]
    genre: Optional[Genre]
    how: str  # exact | variant | prefix | genre | none

    @property
    def display_name(self) -> str:
        return self.game.name if self.game else self.query

    @property
    def known(self) -> bool:
        return self.game is not None


@dataclass(frozen=True)
class QuizQuestion:
    q: str
    a: str
    wrong: Tuple[str, ...]
    ref: str
    explain: str
    level: int

    def shuffled_options(self, rng: random.Random) -> Tuple[List[str], int]:
        options = [self.a, *self.wrong]
        rng.shuffle(options)
        return options, options.index(self.a)


@dataclass(frozen=True)
class Quote:
    text: str
    who: str
    wrong: Tuple[str, ...]
    ref: str


@dataclass(frozen=True)
class Word:
    word: str
    cat: str
    hint: str


@dataclass(frozen=True)
class RollTier:
    key: str
    label: str
    weight: int
    xp: int
    texts: Tuple[str, ...]


# ──────────────────────────────────────────────────────────────────────────────
#  Content
# ──────────────────────────────────────────────────────────────────────────────
class Content:
    def __init__(self) -> None:
        self.translation = ""
        self.topics: Dict[str, str] = {}
        self.verses: List[Verse] = []
        self.prayer_categories: Dict[str, str] = {}
        self.prayers: List[Prayer] = []
        self.blessing_categories: Dict[str, dict] = {}
        self.roll_tiers: List[RollTier] = []
        self.genres: Dict[str, Genre] = {}
        self.games: List[Game] = []
        self.quiz_levels: Dict[int, str] = {}
        self.quiz: List[QuizQuestion] = []
        self.quotes: List[Quote] = []
        self.word_categories: Dict[str, str] = {}
        self.words: List[Word] = []
        self._game_index: Dict[str, Game] = {}
        self._prayer_index: Dict[str, Prayer] = {}
        self._last_line: Dict[str, str] = {}
        self.extra_games = 0

    # ── verše ────────────────────────────────────────────────────────────────
    def verses_for(self, topic: Optional[str] = None) -> List[Verse]:
        if not topic:
            return self.verses
        return [v for v in self.verses if topic in v.topics]

    def random_verse(self, topic: Optional[str] = None, rng: Optional[random.Random] = None,
                     exclude: Iterable[str] = ()) -> Verse:
        rng = rng or random
        pool = self.verses_for(topic) or self.verses
        excl = set(exclude)
        filtered = [v for v in pool if v.ref not in excl]
        return rng.choice(filtered or pool)

    def verse_of_day(self, day: dt.date, salt: str = "", topic: Optional[str] = None) -> Verse:
        """Stejný verš pro celý den (a server, pokud se předá salt)."""
        pool = self.verses_for(topic) or self.verses
        return pool[stable_index(f"{day.isoformat()}|{salt}|{topic or ''}", len(pool))]

    # ── modlitby ─────────────────────────────────────────────────────────────
    def prayer(self, prayer_id: str) -> Optional[Prayer]:
        return self._prayer_index.get(prayer_id)

    def prayers_in(self, category: str) -> List[Prayer]:
        return [p for p in self.prayers if p.category == category]

    def search_prayers(self, query: str, limit: int = 25) -> List[Prayer]:
        q = normalize(query)
        if not q:
            return self.prayers[:limit]
        scored: List[Tuple[int, Prayer]] = []
        for p in self.prayers:
            title = normalize(p.title)
            hay = " ".join([title, p.id, *(normalize(t) for t in p.tags)])
            if title.startswith(q):
                scored.append((0, p))
            elif q in hay:
                scored.append((1, p))
        scored.sort(key=lambda x: x[0])
        return [p for _, p in scored[:limit]]

    # ── požehnání ────────────────────────────────────────────────────────────
    def blessing(self, category: str = "obecne", tone: str = "drsny",
                 rng: Optional[random.Random] = None) -> str:
        rng = rng or random
        cat = self.blessing_categories.get(category) or self.blessing_categories["obecne"]
        pool = list(cat.get("cisty", []))
        if tone == "drsny":
            pool += cat.get("drsny", [])
        return self._pick(f"bless:{category}", pool, rng)

    def roll_blessing(self, rng: Optional[random.Random] = None) -> Tuple[RollTier, str]:
        rng = rng or random
        tier = rng.choices(self.roll_tiers, weights=[t.weight for t in self.roll_tiers], k=1)[0]
        return tier, rng.choice(tier.texts)

    # ── hry ──────────────────────────────────────────────────────────────────
    def match_game(self, name: str) -> GameMatch:
        cands = _candidates(name)
        if not cands:
            return GameMatch(name, None, None, "none")
        game = self._game_index.get(cands[0])
        if game:
            return GameMatch(name, game, self.genres.get(game.genre or ""), "exact")
        for c in cands[1:]:
            game = self._game_index.get(c)
            if game:
                return GameMatch(name, game, self.genres.get(game.genre or ""), "variant")
        # nejdelší známý název, kterým jméno začíná („Minecraft Dungeons“ → Minecraft)
        full = cands[0]
        best: Optional[Tuple[int, Game]] = None
        for key, g in self._game_index.items():
            if (
                len(key) >= 4
                and not key.isdigit()
                and full.startswith(key + " ")
                and (best is None or len(key) > best[0])
            ):
                best = (len(key), g)
        if best:
            g = best[1]
            return GameMatch(name, g, self.genres.get(g.genre or ""), "prefix")
        for genre in self.genres.values():
            if any(_contains_word(full, kw) for kw in genre.keywords):
                return GameMatch(name, None, genre, "genre")
        return GameMatch(name, None, None, "none")

    def game_line(self, name: str, tone: str = "drsny",
                  rng: Optional[random.Random] = None) -> Tuple[str, GameMatch]:
        """Hláška/požehnání ke hře. Fallback: žánr → obecné herní požehnání."""
        rng = rng or random
        m = self.match_game(name)
        pool: Sequence[str] = []
        if m.game:
            pool = m.game.lines(tone)
        if not pool and m.genre:
            pool = m.genre.lines(tone)
        if not pool:
            return self.blessing("hrani", tone, rng), m
        key = f"game:{m.game.name if m.game else (m.genre.key if m.genre else name)}"
        return self._pick(key, pool, rng), m

    # ── kvízy a hry ──────────────────────────────────────────────────────────
    def quiz_round(self, count: int, level: Optional[int] = None,
                   rng: Optional[random.Random] = None) -> List[QuizQuestion]:
        rng = rng or random
        pool = [q for q in self.quiz if level is None or q.level == level] or self.quiz
        return rng.sample(pool, min(count, len(pool)))

    # ── interní ──────────────────────────────────────────────────────────────
    def _pick(self, key: str, pool: Sequence[str], rng) -> str:
        """Náhodný výběr, který dvakrát po sobě nevrátí stejnou hlášku."""
        if not pool:
            return ""
        last = self._last_line.get(key)
        options = [x for x in pool if x != last] or list(pool)
        choice = rng.choice(options)
        self._last_line[key] = choice
        return choice

    def stats(self) -> Dict[str, int]:
        return {
            "verses": len(self.verses),
            "prayers": len(self.prayers),
            "games": len(self.games),
            "game_lines": sum(len(g.cisty) + len(g.drsny) for g in self.games),
            "genres": len(self.genres),
            "quiz": len(self.quiz),
            "quotes": len(self.quotes),
            "words": len(self.words),
            "blessings": sum(len(c.get("cisty", [])) + len(c.get("drsny", []))
                             for c in self.blessing_categories.values()),
            "extra_games": self.extra_games,
        }


# ──────────────────────────────────────────────────────────────────────────────
#  Načtení a validace
# ──────────────────────────────────────────────────────────────────────────────
def _read(path: Path) -> dict:
    try:
        with path.open(encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError as e:
        raise ContentError(f"Chybí soubor s obsahem: {path.name}") from e
    except json.JSONDecodeError as e:
        raise ContentError(f"{path.name}: neplatný JSON na řádku {e.lineno}: {e.msg}") from e


def _strs(value, where: str, problems: List[str]) -> List[str]:
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(x, str) and x.strip() for x in value):
        problems.append(f"{where}: očekávám seznam neprázdných textů")
        return []
    for x in value:
        if len(x) > MAX_LINE:
            problems.append(f"{where}: text je delší než {MAX_LINE} znaků: {x[:40]}…")
    return [x.strip() for x in value]


def _index_game(content: Content, game: Game, problems: List[str], source: str) -> None:
    for key in {normalize(game.name), *(normalize(a) for a in game.aliases)}:
        if not key:
            continue
        other = content._game_index.get(key)
        if other is not None and other is not game:
            problems.append(f"{source}: „{key}“ patří ke dvěma hrám ({other.name} / {game.name})")
            continue
        content._game_index[key] = game


def _load_games(content: Content, data: dict, problems: List[str], source: str, extra: bool = False) -> None:
    for i, raw in enumerate(data.get("games", [])):
        where = f"{source} games[{i}]"
        if not isinstance(raw, dict) or not isinstance(raw.get("name"), str) or not raw["name"].strip():
            problems.append(f"{where}: chybí name")
            continue
        name = raw["name"].strip()
        aliases = [a.strip() for a in raw.get("aliases", []) if isinstance(a, str) and a.strip()]
        genre = raw.get("genre")
        if genre is not None and genre not in content.genres:
            problems.append(f"{where} ({name}): neznámý žánr „{genre}“")
            genre = None
        cisty = _strs(raw.get("cisty"), f"{where} cisty", problems)
        drsny = _strs(raw.get("drsny"), f"{where} drsny", problems)
        if not extra and not cisty and not drsny and genre is None:
            problems.append(f"{where} ({name}): nemá hlášky ani žánr")
        existing = content._game_index.get(normalize(name)) if extra else None
        if existing is not None:
            # doplněk správce: přidej hlášky a aliasy ke známé hře
            existing.cisty.extend(x for x in cisty if x not in existing.cisty)
            existing.drsny.extend(x for x in drsny if x not in existing.drsny)
            for a in aliases:
                if a not in existing.aliases:
                    existing.aliases.append(a)
            _index_game(content, existing, problems, source)
            continue
        game = Game(name=name, aliases=aliases, genre=genre, cisty=cisty, drsny=drsny)
        content.games.append(game)
        _index_game(content, game, problems, source)
        if extra:
            content.extra_games += 1


def load_content(base_dir: Optional[Path] = None, extra_dir: Optional[Path] = None) -> Content:
    base = Path(base_dir) if base_dir else CONTENT_DIR
    problems: List[str] = []
    c = Content()

    # verše
    vd = _read(base / "verses.json")
    c.translation = vd.get("translation", "")
    c.topics = dict(vd.get("topics", {}))
    for i, v in enumerate(vd.get("verses", [])):
        try:
            topics = tuple(v.get("topics", []))
            for t in topics:
                if t not in c.topics:
                    problems.append(f"verses[{i}] {v.get('ref')}: neznámé téma {t}")
            c.verses.append(Verse(ref=v["ref"], text=v["text"], topics=topics))
        except (KeyError, TypeError, AttributeError):
            problems.append(f"verses[{i}]: chybí ref/text")
    if not c.verses:
        problems.append("verses.json: žádné verše")

    # modlitby
    pd = _read(base / "prayers.json")
    c.prayer_categories = dict(pd.get("categories", {}))
    for i, p in enumerate(pd.get("prayers", [])):
        try:
            pr = Prayer(id=p["id"], title=p["title"], emoji=p.get("emoji", "🙏"),
                        category=p["category"], tags=tuple(p.get("tags", [])), text=p["text"])
        except (KeyError, TypeError):
            problems.append(f"prayers[{i}]: chybí id/title/category/text")
            continue
        if not re.fullmatch(r"[a-z0-9-]+", pr.id):
            problems.append(f"prayers[{i}]: id „{pr.id}“ smí mít jen a-z, 0-9 a -")
        if pr.id in c._prayer_index:
            problems.append(f"prayers[{i}]: duplicitní id {pr.id}")
        if pr.category not in c.prayer_categories:
            problems.append(f"prayers[{i}] {pr.id}: neznámá kategorie {pr.category}")
        if len(pr.text) > MAX_EMBED_DESCRIPTION - 200:
            problems.append(f"prayers[{i}] {pr.id}: text je moc dlouhý")
        c.prayers.append(pr)
        c._prayer_index[pr.id] = pr

    # požehnání
    bd = _read(base / "blessings.json")
    for key, cat in bd.get("categories", {}).items():
        cisty = _strs(cat.get("cisty"), f"blessings.{key}.cisty", problems)
        drsny = _strs(cat.get("drsny"), f"blessings.{key}.drsny", problems)
        if not cisty:
            problems.append(f"blessings.{key}: chybí čisté varianty (bez nich nejde tón „cisty“)")
        c.blessing_categories[key] = {"label": cat.get("label", key), "cisty": cisty, "drsny": drsny}
    for req in ("obecne", "hrani"):
        if req not in c.blessing_categories:
            problems.append(f"blessings.json: chybí kategorie {req}")
    for key, tier in bd.get("roll", {}).items():
        texts = _strs(tier.get("texts"), f"blessings.roll.{key}", problems)
        if texts:
            c.roll_tiers.append(RollTier(key=key, label=tier.get("label", key), weight=int(tier.get("weight", 1)),
                                         xp=int(tier.get("xp", 0)), texts=tuple(texts)))
    if not c.roll_tiers:
        problems.append("blessings.json: chybí roll")

    # hry
    gd = _read(base / "games.json")
    for key, g in gd.get("genres", {}).items():
        c.genres[key] = Genre(
            key=key, label=g.get("label", key),
            keywords=tuple(normalize(k) for k in g.get("keywords", []) if normalize(k)),
            cisty=tuple(_strs(g.get("cisty"), f"genres.{key}.cisty", problems)),
            drsny=tuple(_strs(g.get("drsny"), f"genres.{key}.drsny", problems)),
        )
    _load_games(c, gd, problems, "games.json")

    # kvíz
    qd = _read(base / "quiz.json")
    c.quiz_levels = {int(k): v for k, v in qd.get("levels", {}).items()}
    for i, q in enumerate(qd.get("questions", [])):
        try:
            qq = QuizQuestion(q=q["q"], a=q["a"], wrong=tuple(q["wrong"]), ref=q.get("ref", ""),
                              explain=q.get("explain", ""), level=int(q.get("level", 1)))
        except (KeyError, TypeError, ValueError):
            problems.append(f"quiz[{i}]: chybí q/a/wrong")
            continue
        if len(qq.wrong) != 3 or qq.a in qq.wrong:
            problems.append(f"quiz[{i}]: potřebuji přesně 3 různé špatné odpovědi")
        if any(len(o) > MAX_OPTION for o in (qq.a, *qq.wrong)):
            problems.append(f"quiz[{i}]: odpověď delší než {MAX_OPTION} znaků")
        c.quiz.append(qq)

    qtd = _read(base / "quotes.json")
    for i, q in enumerate(qtd.get("quotes", [])):
        try:
            c.quotes.append(Quote(text=q["text"], who=q["who"], wrong=tuple(q["wrong"]), ref=q.get("ref", "")))
        except (KeyError, TypeError):
            problems.append(f"quotes[{i}]: chybí text/who/wrong")

    wd = _read(base / "words.json")
    c.word_categories = dict(wd.get("categories", {}))
    for i, w in enumerate(wd.get("words", [])):
        try:
            word = Word(word=w["word"].upper(), cat=w["cat"], hint=w.get("hint", ""))
        except (KeyError, TypeError, AttributeError):
            problems.append(f"words[{i}]: chybí word/cat")
            continue
        if not re.fullmatch(r"[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]+", word.word):
            problems.append(f"words[{i}]: „{word.word}“ smí obsahovat jen písmena")
        c.words.append(word)

    if problems:
        raise ContentError("Chyby v obsahu bota:\n  - " + "\n  - ".join(problems[:30]))

    # doplňky správce – chyby v nich bota neshodí, jen se zalogují
    if extra_dir is not None:
        extra_file = Path(extra_dir) / "games.json"
        if extra_file.exists():
            extra_problems: List[str] = []
            try:
                _load_games(c, _read(extra_file), extra_problems, str(extra_file.name), extra=True)
            except ContentError as e:
                extra_problems.append(str(e))
            for p in extra_problems:
                log.warning("Vlastní obsah: %s", p)
            log.info("Načteny vlastní doplňky her z %s", extra_file)

    return c


__all__ = [
    "Content", "ContentError", "Verse", "Prayer", "Game", "Genre", "GameMatch",
    "QuizQuestion", "Quote", "Word", "RollTier", "load_content", "normalize", "stable_index",
]
