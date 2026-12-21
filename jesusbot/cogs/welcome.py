"""Nováčci: volitelná role pro každého, kdo se připojí (nastavuje se v /nastaveni → Nováčci).

Je to JEDINÁ role, kterou bot přiděluje. Žádné role za hraní ani jiné odměny (v2 je
vytvářela a rozdávala sama – v3 to záměrně nedělá).

Uvítací karta přibude ve fázi 4 (viz docs/V3_PLAN.md).
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Set

import discord
from discord.ext import commands

from ..core import calendar
from ..core.permissions import join_role_problem

if TYPE_CHECKING:
    from ..core.bot import JesusBot

log = logging.getLogger(__name__)


class Welcome(commands.Cog):
    def __init__(self, bot: JesusBot) -> None:
        self.bot = bot
        self._warned: Set[tuple] = set()  # (server, den) – varování do logu jen 1× denně

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        if member.bot:
            return
        if member.pending:
            return  # server má ověření pravidel → roli dáme až po odsouhlasení (on_member_update)
        await self.give_join_role(member)

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member) -> None:
        if before.pending and not after.pending and not after.bot:
            await self.give_join_role(after)

    async def give_join_role(self, member: discord.Member) -> bool:
        guild = member.guild
        role_id = self.bot.settings.role_id(guild.id, "roles.join")
        if role_id is None:
            return False
        role = guild.get_role(role_id)
        problem = join_role_problem(guild, role)
        if problem:
            key = (guild.id, calendar.today().isoformat())
            if key not in self._warned:
                self._warned.add(key)
                log.warning("Roli pro nováčky na %s nejde přidělit: %s", guild.name, problem)
            return False
        assert role is not None
        if role in member.roles:
            return False
        try:
            await member.add_roles(role, reason="Ježíš Bot – role pro nováčky (/nastaveni)")
        except discord.HTTPException as e:
            log.warning("Přidání role nováčkovi na %s selhalo: %s", guild.name, e)
            return False
        log.info("Nováček %s na %s dostal roli %s", member.id, guild.name, role.name)
        return True


async def setup(bot: JesusBot) -> None:
    await bot.add_cog(Welcome(bot))
