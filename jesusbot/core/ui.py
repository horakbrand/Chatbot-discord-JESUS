"""Jednotný vzhled: barvy, embedy, odpovědi na interakce, drobné formátovače."""

from __future__ import annotations

import datetime
import logging
from typing import Optional

import discord

log = logging.getLogger("jesusbot.ui")


class Colors:
    GOLD = 0xE8B04B  # hlavní barva bota (víra, požehnání)
    MUSIC = 0x5865F2
    GAME = 0x9B59B6
    SUCCESS = 0x3BA55D
    ERROR = 0xED4245
    WARN = 0xFAA61A
    INFO = 0x4F9DDE
    MORNING = 0xF39C12
    NIGHT = 0x2C3E70
    PRAYER = 0x8E7CC3
    FREE = 0x1ABC9C
    MUTED = 0x747F8D  # rozloučení a jiné tiché zprávy


FOOTER = "✝️ Ježíš Bot"


def season_color() -> int:
    """Liturgická barva dne – proužek „víra a komunita“ karet (advent fialová, mezidobí zelená…)."""
    from .calendar import liturgical_color

    return liturgical_color()


def embed(
    title: Optional[str] = None,
    description: Optional[str] = None,
    color: int = Colors.GOLD,
    *,
    footer: Optional[str] = FOOTER,
    url: Optional[str] = None,
) -> discord.Embed:
    e = discord.Embed(title=title, description=description, color=color, url=url)
    if footer:
        e.set_footer(text=footer)
    return e


def error_embed(message: str) -> discord.Embed:
    return embed(None, f"❌ {message}", Colors.ERROR, footer=None)


def ok_embed(message: str) -> discord.Embed:
    return embed(None, f"✅ {message}", Colors.SUCCESS, footer=None)


def info_embed(message: str) -> discord.Embed:
    return embed(None, message, Colors.INFO, footer=None)


async def respond(
    interaction: discord.Interaction,
    content: Optional[str] = None,
    *,
    embed: Optional[discord.Embed] = None,
    ephemeral: bool = False,
    view: Optional[discord.ui.View] = None,
    file: Optional[discord.File] = None,
) -> None:
    """Odpoví na interakci, ať už byla deferovaná nebo ne."""
    kwargs = {"content": content, "ephemeral": ephemeral}
    if embed is not None:
        kwargs["embed"] = embed
    if view is not None:
        kwargs["view"] = view
    if file is not None:
        kwargs["file"] = file
    try:
        if interaction.response.is_done():
            await interaction.followup.send(**kwargs)
        else:
            await interaction.response.send_message(**kwargs)
    except discord.HTTPException as e:
        log.warning("Nepodařilo se odpovědět na interakci: %s", e)


async def respond_error(interaction: discord.Interaction, message: str) -> None:
    await respond(interaction, embed=error_embed(message), ephemeral=True)


def progress_bar(fraction: float, width: int = 12) -> str:
    fraction = max(0.0, min(1.0, fraction))
    filled = round(fraction * width)
    return "▰" * filled + "▱" * (width - filled)


def fmt_duration(seconds: Optional[float]) -> str:
    if seconds is None or seconds <= 0:
        return "?:??"
    s = int(seconds)
    h, rem = divmod(s, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def fmt_hours(hours: float) -> str:
    if hours < 1:
        return f"{round(hours * 60)} min"
    return f"{hours:.1f} h".replace(".", ",")


_MONTHS_GENITIVE = (
    "ledna", "února", "března", "dubna", "května", "června",
    "července", "srpna", "září", "října", "listopadu", "prosince",
)


def fmt_date(d: datetime.date) -> str:
    """„21. prosince 2026“."""
    return f"{d.day}. {_MONTHS_GENITIVE[d.month - 1]} {d.year}"


def truncate(text: str, limit: int) -> str:
    text = text or ""
    return text if len(text) <= limit else text[: max(0, limit - 1)].rstrip() + "…"


def plural(n: int, one: str, few: str, many: str) -> str:
    """Česká množná čísla: 1 skladba, 2 skladby, 5 skladeb."""
    if n == 1:
        return f"{n} {one}"
    if 2 <= n <= 4:
        return f"{n} {few}"
    return f"{n} {many}"


def medal(rank: int) -> str:
    return {1: "🥇", 2: "🥈", 3: "🥉"}.get(rank, f"`{rank:>2}.`")
