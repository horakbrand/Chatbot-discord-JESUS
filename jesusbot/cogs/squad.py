"""Parta na hraní: /squadup – karta „kdo jde hrát“ s tlačítky ✋ Jdu / 🚪 Nejdu / 🔒 Uzavřít.

- nikoho neoznačí: jména na kartě jsou zmínky jen pro zobrazení, zpráva i úpravy jdou
  s AllowedMentions.none(), takže nikomu nepřijde upozornění,
- zavře se sama, když je plná, nebo po 2 hodinách; dřív ji může zavřít svolavatel (nebo správce),
- tlačítka fungují i po restartu bota (DynamicItem), stav je v ``meta.squad:<id zprávy>``,
- každý může mít na serveru jen jednu otevřenou partu.
"""

from __future__ import annotations

import json
import logging
import time
from typing import TYPE_CHECKING, Any, Dict, List, Optional

import discord
from discord import app_commands
from discord.ext import commands, tasks

from ..content import normalize
from ..core.ui import Colors, error_embed, respond, truncate

if TYPE_CHECKING:
    from ..core.bot import JesusBot

log = logging.getLogger(__name__)

SQUAD_HOURS = 2
KEEP_CLOSED = 24 * 3600  # uzavřené party se z DB smažou po dni
NO_MENTIONS = discord.AllowedMentions.none()
CLOSE_REASONS = {
    "full": "✅ Parta je kompletní. Můžete vyrazit do hry!",
    "expired": "⌛ Uzavřeno – uplynuly 2 hodiny.",
    "closed": "🔒 Nábor spoluhráčů byl uzavřen.",
}
ACTIONS = {
    "join": ("Jdu", "✋", discord.ButtonStyle.success),
    "leave": ("Nejdu", "🚪", discord.ButtonStyle.secondary),
    "close": ("Uzavřít", "🔒", discord.ButtonStyle.secondary),
}


def new_squad(*, guild_id: int, channel_id: int, host_id: int, game: str, slots: Optional[int],
              when: Optional[str], now: Optional[float] = None) -> Dict[str, Any]:
    now = time.time() if now is None else now
    return {
        "guild": guild_id, "channel": channel_id, "host": host_id, "game": game, "slots": slots,
        "when": when, "going": [host_id], "until": now + SQUAD_HOURS * 3600, "closed": None, "closed_at": None,
    }


def squad_action(state: Dict[str, Any], action: str, user_id: int, *, is_admin: bool = False,
                 now: Optional[float] = None) -> Optional[str]:
    """Provede akci nad stavem party. Vrátí chybu pro uživatele, nebo None (stav se změnil)."""
    now = time.time() if now is None else now
    if state.get("closed"):
        return "Tahle parta už je uzavřená."
    going: List[int] = state["going"]
    if action == "join":
        if user_id in going:
            return "Už jsi na seznamu. 👍"
        going.append(user_id)
        if state.get("slots") and len(going) >= state["slots"]:
            state["closed"], state["closed_at"] = "full", now
        return None
    if action == "leave":
        if user_id == state["host"]:
            return "Tahle parta je tvoje. Pokud se hrát nebude, uzavři ji tlačítkem 🔒."
        if user_id not in going:
            return "Nejsi na seznamu hráčů."
        going.remove(user_id)
        return None
    if action == "close":
        if user_id != state["host"] and not is_admin:
            return "Partu může uzavřít její zakladatel nebo člen s oprávněním spravovat zprávy."
        state["closed"], state["closed_at"] = "closed", now
        return None
    return "Neznámá akce."


def expire(state: Dict[str, Any], now: Optional[float] = None) -> bool:
    now = time.time() if now is None else now
    if not state.get("closed") and now >= float(state["until"]):
        state["closed"], state["closed_at"] = "expired", now
        return True
    return False


class SquadButton(discord.ui.DynamicItem[discord.ui.Button], template=r"jesus:squad:(?P<action>join|leave|close)"):
    def __init__(self, action: str) -> None:
        label, emoji, style = ACTIONS[action]
        super().__init__(discord.ui.Button(label=label, emoji=emoji, style=style, custom_id=f"jesus:squad:{action}"))
        self.action = action

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Button, match):  # type: ignore[override]
        return cls(match["action"])

    async def callback(self, interaction: discord.Interaction) -> None:
        cog = interaction.client.get_cog("Squad")  # type: ignore[union-attr]
        if cog is None:
            await respond(interaction, embed=error_embed("Hledání spoluhráčů momentálně není dostupné."), ephemeral=True)
            return
        await cog.handle(interaction, self.action)


def squad_view(state: Dict[str, Any]) -> discord.ui.LayoutView:
    view = discord.ui.LayoutView(timeout=None)
    closed = state.get("closed")
    card = discord.ui.Container(accent_colour=Colors.MUTED if closed else Colors.GAME)
    game = discord.utils.escape_markdown(truncate(state["game"], 80))
    lines = [f"### 🎮 Kdo jde hrát {game}?"]
    facts = []
    if state.get("when"):
        facts.append(f"🕒 {discord.utils.escape_markdown(truncate(state['when'], 60))}")
    going: List[int] = state["going"]
    facts.append(f"👥 {len(going)}/{state['slots']}" if state.get("slots") else f"👥 {len(going)}")
    lines.append(" · ".join(facts))
    lines.append("✋ " + ", ".join(f"<@{uid}>" for uid in going))
    card.add_item(discord.ui.TextDisplay("\n".join(lines)))
    card.add_item(discord.ui.Separator())
    if closed:
        card.add_item(discord.ui.TextDisplay(f"-# {CLOSE_REASONS.get(closed, '🔒 Uzavřeno.')}"))
    else:
        card.add_item(discord.ui.TextDisplay(
            f"-# Zakladatel: <@{state['host']}> · automatické uzavření <t:{int(state['until'])}:R> · bez upozornění"
        ))
        card.add_item(discord.ui.ActionRow(SquadButton("join"), SquadButton("leave"), SquadButton("close")))
    view.add_item(card)
    return view


class Squad(commands.Cog):
    def __init__(self, bot: JesusBot) -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.bot.add_dynamic_items(SquadButton)
        self.sweep.start()

    async def cog_unload(self) -> None:
        self.bot.remove_dynamic_items(SquadButton)
        self.sweep.cancel()

    # ── stav v DB ──
    @staticmethod
    def _key(message_id: int) -> str:
        return f"squad:{message_id}"

    async def load(self, message_id: int) -> Optional[Dict[str, Any]]:
        raw = await self.bot.db.meta_get(self._key(message_id))
        try:
            return json.loads(raw) if raw else None
        except ValueError:
            return None

    async def save(self, message_id: int, state: Dict[str, Any]) -> None:
        await self.bot.db.meta_set(self._key(message_id), json.dumps(state))

    async def all_squads(self) -> Dict[int, Dict[str, Any]]:
        out: Dict[int, Dict[str, Any]] = {}
        for row in await self.bot.db.fetchall("SELECT key, value FROM meta WHERE key LIKE 'squad:%'"):
            try:
                out[int(row["key"].split(":", 1)[1])] = json.loads(row["value"])
            except (ValueError, IndexError):
                continue
        return out

    # ── /squadup ──
    async def _game_autocomplete(self, interaction: discord.Interaction, current: str) -> List[app_commands.Choice[str]]:
        q = normalize(current)
        names: List[str] = []
        rows = await self.bot.db.fetchall("SELECT game FROM game_hours GROUP BY game ORDER BY SUM(hours) DESC LIMIT 300")
        for name in [r["game"] for r in rows] + [g.name for g in self.bot.content.games]:
            if name not in names and (not q or q in normalize(name)):
                names.append(name)
            if len(names) >= 25:
                break
        return [app_commands.Choice(name=truncate(n, 100), value=n[:100]) for n in names]

    @app_commands.command(name="squadup", description="Svolej spoluhráče pomocí karty s tlačítky Jdu a Nejdu")
    @app_commands.describe(hra="Jakou hru chcete hrát", pocet="Počet hráčů včetně tebe (bez výběru není počet omezený)",
                           kdy="Kdy – třeba „ve 20:00“ nebo „hned“")
    @app_commands.autocomplete(hra=_game_autocomplete)
    @app_commands.guild_only()
    async def squadup(
        self,
        interaction: discord.Interaction,
        hra: app_commands.Range[str, 1, 100],
        pocet: Optional[app_commands.Range[int, 2, 20]] = None,
        kdy: Optional[app_commands.Range[str, 1, 60]] = None,
    ) -> None:
        guild = interaction.guild
        assert guild is not None
        for state in (await self.all_squads()).values():
            if state.get("guild") == guild.id and state.get("host") == interaction.user.id and not state.get("closed"):
                await respond(interaction, embed=error_embed(
                    f"Už svoláváš partu na **{discord.utils.escape_markdown(truncate(state['game'], 60))}**. "
                    "Nejdřív ji uzavři tlačítkem 🔒 nebo počkej na automatické uzavření."
                ), ephemeral=True)
                return
        state = new_squad(guild_id=guild.id, channel_id=interaction.channel_id or 0, host_id=interaction.user.id,
                          game=hra.strip(), slots=pocet, when=(kdy or "").strip() or None)
        await interaction.response.send_message(view=squad_view(state), allowed_mentions=NO_MENTIONS)
        try:
            message = await interaction.original_response()
        except discord.HTTPException:
            return
        await self.save(message.id, state)
        await self.bot.bump(guild.id, "squads")

    # ── tlačítka ──
    async def handle(self, interaction: discord.Interaction, action: str) -> None:
        message = interaction.message
        state = await self.load(message.id) if message is not None else None
        if message is None or state is None:
            await respond(interaction, embed=error_embed("Tahle parta už je uzavřená."), ephemeral=True)
            return
        expire(state)
        perms = getattr(interaction, "permissions", None)
        error = squad_action(state, action, interaction.user.id, is_admin=bool(perms and perms.manage_messages))
        if error and not state.get("closed") == "expired":
            await respond(interaction, embed=error_embed(error), ephemeral=True)
            return
        await self.save(message.id, state)
        await interaction.response.edit_message(view=squad_view(state), allowed_mentions=NO_MENTIONS)

    # ── zavírání po 2 h a úklid ──
    @tasks.loop(minutes=5)
    async def sweep(self) -> None:
        now = time.time()
        for message_id, state in (await self.all_squads()).items():
            if state.get("closed"):
                if now - float(state.get("closed_at") or 0) > KEEP_CLOSED:
                    await self.bot.db.execute("DELETE FROM meta WHERE key = ?", (self._key(message_id),))
                continue
            if not expire(state, now):
                continue
            await self.save(message_id, state)
            channel = self.bot.get_channel(int(state.get("channel") or 0))
            if channel is None or not hasattr(channel, "get_partial_message"):
                continue
            try:
                await channel.get_partial_message(message_id).edit(view=squad_view(state), allowed_mentions=NO_MENTIONS)
            except discord.HTTPException as e:
                log.debug("Partu %s nejde zavřít ve zprávě: %s", message_id, e)

    @sweep.before_loop
    async def _before_sweep(self) -> None:
        await self.bot.wait_until_ready()


async def setup(bot: JesusBot) -> None:
    await bot.add_cog(Squad(bot))
