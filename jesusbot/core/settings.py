"""Nastavení serverů a uživatelů – výchozí hodnoty + cache v paměti nad SQLite.

v2 četla bot_data.json z disku při KAŽDÉ změně presence (desítky čtení za minutu).
Tady se vše načte jednou při startu a zápisy jdou rovnou do DB i do cache.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, Optional, Tuple

from .db import Database

log = logging.getLogger("jesusbot.settings")

# Výchozí nastavení serveru. Klíče s tečkou jsou jen konvence (sekce.klíč).
GUILD_DEFAULTS: Dict[str, Any] = {
    # kanály (ID nebo None)
    "channel.blessing": None,  # ranní/večerní zprávy, požehnání ke hrám, týdenní souhrn
    "channel.freegames": None,
    "channel.welcome": None,
    "channel.log": None,  # hlášení o aktualizacích a problémech pro adminy
    "channel.rules": None,  # tlačítko „Pravidla“ na uvítací kartě
    "channel.news": None,  # novinky o botovi po aktualizaci (jesusbot/news.py)
    # automatické zprávy
    "morning.enabled": True,
    "evening.enabled": True,
    "weekly.enabled": True,
    "freegames.enabled": True,
    "freegames.platforms": None,  # seznam obchodů (services/freegames.PLATFORMS), None = všechny
    "freegames.role": None,  # ID role, kterou bot označí u nových her – jen když ji správce vybere
    "seasonal.enabled": True,  # sváteční pozdravy (Vánoce, Velikonoce…)
    # požehnání ke hrám
    "blessings.mode": "daily",  # off | daily | every | digest
    "blessings.daily_cap": 15,  # max. zpráv za den na server
    "blessings.quiet_hours": True,  # 22:00–8:00 žádné automatické požehnání
    "tone": "drsny",  # cisty | drsny
    # uvítání
    "welcome.enabled": False,
    "welcome.goodbye": False,
    # role: bot žádné role za hraní nerozdává (v2 ano). Jediná role, kterou smí přidělit,
    # je volitelná role pro nováčky z panelu /nastaveni (ID role nebo None).
    "roles.join": None,
    # ochrana proti spamu (cogs/guard.py): hlášení jdou do channel.log, role moderátorů se v nich
    # označí jen u věcí, které potřebují pozornost. Roli bot nikomu nedává.
    "guard.enabled": True,
    "roles.moderator": None,
    # starý server z v2 (nastaví import)
    "legacy": False,
}

USER_DEFAULTS: Dict[str, Any] = {
    "levelup": True,  # oznámení o novém levelu
}

CHANNEL_KINDS = {
    "blessing": "🙏 Požehnání a zprávy",
    "freegames": "🎁 Hry zdarma",
    "welcome": "🚪 Uvítání",
    "log": "🛠️ Log pro správce",
    "rules": "📜 Pravidla",
    "news": "📣 Novinky",
}

# v2 hledala kanály podle jména, když nebyly nastavené – zachováno kvůli kompatibilitě.
LEGACY_CHANNEL_NAMES = {
    "blessing": "požehnání🙏",
    "freegames": "hry_zdarma💵",
}


class Settings:
    def __init__(self, db: Database) -> None:
        self.db = db
        self._guild: Dict[Tuple[int, str], Any] = {}
        self._user: Dict[Tuple[int, str], Any] = {}

    async def load(self) -> None:
        for row in await self.db.fetchall("SELECT guild_id, key, value FROM guild_settings"):
            self._guild[(row[0], row[1])] = self._decode(row[2])
        for row in await self.db.fetchall("SELECT user_id, key, value FROM user_settings"):
            self._user[(row[0], row[1])] = self._decode(row[2])
        log.info("Načteno nastavení: %d serverových, %d uživatelských hodnot", len(self._guild), len(self._user))

    @staticmethod
    def _decode(raw: str) -> Any:
        try:
            return json.loads(raw)
        except (TypeError, ValueError):
            return raw

    # ── server ──
    def guild(self, guild_id: int, key: str, default: Any = ...) -> Any:
        if (guild_id, key) in self._guild:
            return self._guild[(guild_id, key)]
        if default is not ...:
            return default
        return GUILD_DEFAULTS.get(key)

    def guild_is_set(self, guild_id: int, key: str) -> bool:
        return (guild_id, key) in self._guild

    async def set_guild(self, guild_id: int, key: str, value: Any) -> None:
        if value is None:
            await self.db.execute("DELETE FROM guild_settings WHERE guild_id = ? AND key = ?", (guild_id, key))
            self._guild.pop((guild_id, key), None)
            return
        await self.db.execute(
            "INSERT INTO guild_settings(guild_id, key, value) VALUES(?,?,?) "
            "ON CONFLICT(guild_id, key) DO UPDATE SET value = excluded.value",
            (guild_id, key, json.dumps(value, ensure_ascii=False)),
        )
        self._guild[(guild_id, key)] = value

    def channel_id(self, guild_id: int, kind: str) -> Optional[int]:
        return self._snowflake(self.guild(guild_id, f"channel.{kind}"))

    def role_id(self, guild_id: int, key: str) -> Optional[int]:
        return self._snowflake(self.guild(guild_id, key))

    @staticmethod
    def _snowflake(value: Any) -> Optional[int]:
        return int(value) if isinstance(value, (int, str)) and not isinstance(value, bool) and str(value).isdigit() else None

    # ── uživatel ──
    def user(self, user_id: int, key: str) -> Any:
        return self._user.get((user_id, key), USER_DEFAULTS.get(key))

    async def set_user(self, user_id: int, key: str, value: Any) -> None:
        if value == USER_DEFAULTS.get(key):
            await self.db.execute("DELETE FROM user_settings WHERE user_id = ? AND key = ?", (user_id, key))
            self._user.pop((user_id, key), None)
            return
        await self.db.execute(
            "INSERT INTO user_settings(user_id, key, value) VALUES(?,?,?) "
            "ON CONFLICT(user_id, key) DO UPDATE SET value = excluded.value",
            (user_id, key, json.dumps(value)),
        )
        self._user[(user_id, key)] = value

    def forget_user(self, user_id: int) -> None:
        for k in [k for k in self._user if k[0] == user_id]:
            self._user.pop(k, None)
