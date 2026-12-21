"""Novinky: po nasazení pošle do kanálu 📣 Novinky, co je v botovi nového (jesusbot/news.py).

- na každý server jednou (co už oznámil, si pamatuje v meta ``news_last:<server>``),
- poprvé jen nejnovější novinku, ne celou historii,
- nikoho neoznačí, v nočním klidu (22–8) počká do rána,
- bez vybraného kanálu nic neposílá; jakmile ho správce vybere, novinka vyjde hned.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, List, Optional

import discord
from discord.ext import commands, tasks

from .. import news as news_mod
from ..core import calendar
from ..core.ui import fmt_date

if TYPE_CHECKING:
    from ..core.bot import JesusBot

log = logging.getLogger(__name__)

CHECK_MINUTES = 30


def news_view(release: news_mod.Release, day) -> discord.ui.LayoutView:
    view = discord.ui.LayoutView(timeout=None)
    card = discord.ui.Container(accent_colour=calendar.liturgical_color(day))
    card.add_item(discord.ui.TextDisplay(
        f"### 📣 {release.title}\n"
        + "\n".join(f"- {change}" for change in release.changes)
        + f"\n-# Novinky v Ježíš Botovi · {fmt_date(day)}"
    ))
    view.add_item(card)
    return view


class News(commands.Cog):
    def __init__(self, bot: JesusBot) -> None:
        self.bot = bot
        self.news: List[news_mod.Release] = news_mod.NEWS  # testy si podstrčí vlastní seznam

    async def cog_load(self) -> None:
        self.check.start()

    async def cog_unload(self) -> None:
        self.check.cancel()

    @staticmethod
    def _key(guild_id: int) -> str:
        return f"news_last:{guild_id}"

    def channel(self, guild: discord.Guild) -> Optional[discord.TextChannel]:
        if not self.bot.settings.channel_id(guild.id, "news"):
            return None
        channel = self.bot.guild_channel(guild, "news")
        return channel if channel is not None and self.bot.can_send(channel) else None

    async def _send(self, channel: discord.abc.Messageable, release: news_mod.Release) -> None:
        await channel.send(view=news_view(release, calendar.today()), allowed_mentions=discord.AllowedMentions.none())

    async def announce(self, guild: discord.Guild) -> int:
        """Pošle na server novinky, které tam ještě nebyly. Vrátí, kolik jich poslal."""
        channel = self.channel(guild)
        if channel is None:
            return 0
        sent = 0
        for release in news_mod.unannounced(self.news, await self.bot.db.meta_get(self._key(guild.id))):
            try:
                await self._send(channel, release)
            except discord.HTTPException as e:
                log.warning("Novinky %s na %s se neposlaly: %s", release.id, guild.name, e)
                break
            await self.bot.db.meta_set(self._key(guild.id), release.id)
            log.info("Novinky %s oznámeny na %s", release.id, guild.name)
            sent += 1
        return sent

    async def send_latest(self, guild: discord.Guild) -> Optional[discord.TextChannel]:
        """Ruční odeslání nejnovější novinky z /nastaveni. None = kanál chybí nebo do něj bot nesmí."""
        channel = self.channel(guild)
        if channel is None or not self.news:
            return None
        await self._send(channel, self.news[0])
        await self.bot.db.meta_set(self._key(guild.id), self.news[0].id)  # po nasazení už ji nepošle znovu
        return channel

    @tasks.loop(minutes=CHECK_MINUTES)
    async def check(self) -> None:
        if calendar.is_quiet_hours():
            return
        for guild in self.bot.guilds:
            try:
                await self.announce(guild)
            except Exception:
                log.exception("Novinky na %s selhaly", guild.name)

    @check.before_loop
    async def _wait_ready(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: JesusBot) -> None:
    await bot.add_cog(News(bot))
