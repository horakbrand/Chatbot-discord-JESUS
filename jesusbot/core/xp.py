"""XP a levely.

Opravy proti v2:
- level se počítá z XP vždy znovu (v2 ho nikdy nepřepočítala → všichni „Věřící“),
- cooldown je zvlášť pro každý druh aktivity (v2 měla jeden společný → kvíz ukázal
  „+XP“, ale XP se tiše nezapsalo, když jsi předtím pustil hudbu),
- jeden malý UPSERT místo přepisu celého JSONu.
"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from .db import Database

# (minimum XP pro level, titul) – křivka: XP(level n) = 25·n·(n+1)
_TITLES = [
    "🌱 Nováček",
    "🚶 Poutník",
    "🔰 Učedník",
    "📖 Věřící",
    "🕯️ Služebník",
    "📜 Prorok",
    "⚔️ Bojovník víry",
    "🦁 Lev Judův",
    "🐑 Pastýř",
    "👑 Apoštol",
    "✨ Světec",
]


def xp_for_level(level: int) -> int:
    return 25 * level * (level + 1)


@dataclass(frozen=True)
class LevelInfo:
    level: int
    title: str
    xp: int
    floor: int  # XP, kde level začal
    ceiling: int  # XP potřebné na další level

    @property
    def progress(self) -> float:
        span = self.ceiling - self.floor
        return 1.0 if span <= 0 else (self.xp - self.floor) / span


def level_info(xp: int) -> LevelInfo:
    xp = max(0, int(xp))
    level = 0
    while xp >= xp_for_level(level + 1):
        level += 1
    title = _TITLES[min(level, len(_TITLES) - 1)]
    return LevelInfo(level, title, xp, xp_for_level(level), xp_for_level(level + 1))


# Druh aktivity → (min XP, max XP, cooldown v sekundách)
REWARDS: Dict[str, Tuple[int, int, int]] = {
    "music": (1, 2, 20),
    "voice": (2, 5, 60),
    "verse": (3, 5, 0),  # jednou denně řeší streak
    "command": (1, 3, 30),
    "prayer": (2, 3, 300),
    "game": (0, 0, 0),  # minihry posílají konkrétní částku
    "duel": (0, 0, 0),
}


class XPService:
    def __init__(self, db: Database) -> None:
        self.db = db
        self._cooldowns: Dict[Tuple[int, str], float] = {}

    def _cooldown_ok(self, user_id: int, reason: str) -> bool:
        cd = REWARDS.get(reason, (1, 1, 30))[2]
        if cd <= 0:
            return True
        now = time.monotonic()
        last = self._cooldowns.get((user_id, reason), -1e9)
        if now - last < cd:
            return False
        self._cooldowns[(user_id, reason)] = now
        return True

    async def get(self, user_id: int) -> int:
        return int(await self.db.fetchval("SELECT xp FROM users WHERE user_id = ?", (user_id,), 0))

    async def add(
        self, user_id: int, reason: str, amount: Optional[int] = None, guild_id: Optional[int] = None
    ) -> Tuple[int, Optional[LevelInfo]]:
        """Přičte XP. Vrátí (přičteno, nový level nebo None). 0 = cooldown."""
        if not self._cooldown_ok(user_id, reason):
            return 0, None
        if amount is None:
            lo, hi, _ = REWARDS.get(reason, (1, 1, 0))
            amount = random.randint(lo, hi) if hi > 0 else 0
        amount = max(0, int(amount))
        if amount == 0:
            return 0, None

        def _apply(conn):
            before = conn.execute("SELECT xp FROM users WHERE user_id = ?", (user_id,)).fetchone()
            before_xp = int(before[0]) if before else 0
            conn.execute(
                "INSERT INTO users(user_id, xp) VALUES(?, ?) ON CONFLICT(user_id) DO UPDATE SET xp = xp + excluded.xp",
                (user_id, amount),
            )
            for scope in ("global",) + ((f"guild:{guild_id}",) if guild_id else ()):
                for key in ("xp_total", "weekly_xp"):
                    conn.execute(
                        "INSERT INTO counters(scope, key, value) VALUES(?, ?, ?) "
                        "ON CONFLICT(scope, key) DO UPDATE SET value = value + excluded.value",
                        (scope, key, amount),
                    )
            return before_xp

        before_xp = await self.db.transaction(_apply)
        old, new = level_info(before_xp), level_info(before_xp + amount)
        return amount, (new if new.level > old.level else None)
