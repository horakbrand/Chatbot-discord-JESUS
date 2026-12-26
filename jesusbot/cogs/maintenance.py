"""Údržba: samooprava yt-dlp, hlášení o nasazené verzi a o pádech při startu.

Samooprava (AUTO_UPDATE_YTDLP=true, výchozí):
1. hudba nahlásí chybu typu „YouTube“ (`jesus_ytdlp_failure`) → nejvýš 1× za 6 h
   `pip install -U yt-dlp[default]`, když se verze nezmění, zkusí nightly (`--pre`);
2. nová verze → restart, až nikdo neposlouchá hudbu (nejdéle za 2 h; fronta se po startu obnoví);
3. po restartu zkušební video a výsledek do log kanálu (nebo DM vlastníkovi). Když stabilní
   verze nepomohla, zkusí se hned nightly; když nepomůže ani ta, přijde jedno hlášení s návodem.

Ručně: tlačítko „Aktualizovat yt-dlp“ v /diag (jen vlastník bota). Kód bota se tady nikdy
neaktualizuje – ten se nasazuje z počítače přes scripts/deploy.sh.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import TYPE_CHECKING, Any, Dict, Optional, Tuple

import discord
from discord.ext import commands

from .. import CODENAME, __version__
from ..core import bootguard
from ..core.config import PROJECT_ROOT
from ..core.ui import Colors, truncate
from ..services.updater import UpdateResult, YtdlpUpdater
from ..services.ytdlp import ErrorKind

if TYPE_CHECKING:
    from ..core.bot import JesusBot

log = logging.getLogger(__name__)

MIN_INTERVAL = 6 * 3600  # automatická aktualizace nejvýš 1× za 6 h
RESTART_WAIT_MAX = 2 * 3600  # na konec poslechu se čeká nejvýš 2 h
RESTART_POLL = 60
TEST_VIDEO = "https://www.youtube.com/watch?v=jNQXAC9IVRw"
CHANGELOG = PROJECT_ROOT / "docs" / "CHANGELOG.md"

HELP_TEXT = (
    "Co zkusit na Raspberry Pi:\n"
    "- Node.js 22: `sudo bash scripts/install-node.sh` (yt-dlp ho potřebuje na YouTube),\n"
    "- `YTDLP_PLAYER_CLIENTS` nebo `YTDLP_COOKIES_FILE` v `.env` (docs/TROUBLESHOOTING.md),\n"
    "- `/diag` ukáže verzi yt-dlp, JS runtime a živý test."
)


def changelog_excerpt(version: str, text: Optional[str] = None, limit: int = 1500) -> str:
    """Sekce CHANGELOGu pro danou verzi (bez nadpisu), zkrácená pro Discord po celých řádcích."""
    if text is None:
        try:
            text = CHANGELOG.read_text(encoding="utf-8")
        except OSError:
            return ""
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith("## ") and version in line), None)
    if start is None:
        return ""
    body: list = []
    size = 0
    for line in lines[start + 1:]:
        if line.startswith("## ") or line.strip() == "---":
            break
        if size + len(line) + 1 > limit:
            body.append("… (celé v docs/CHANGELOG.md)")
            break
        body.append(line)
        size += len(line) + 1
    return "\n".join(body).strip()


class Maintenance(commands.Cog):
    def __init__(self, bot: JesusBot, updater: Optional[YtdlpUpdater] = None) -> None:
        self.bot = bot
        self.updater = updater or YtdlpUpdater()
        self.lock = asyncio.Lock()
        self.tasks: set = set()
        self.restart_reason: Optional[str] = None

    async def cog_unload(self) -> None:
        for task in list(self.tasks):
            task.cancel()

    def _spawn(self, coro) -> asyncio.Task:
        task = asyncio.ensure_future(coro)
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)
        return task

    # ── stav pro /diag ──
    async def status(self) -> Dict[str, Any]:
        try:
            return json.loads(await self.bot.db.meta_get("ytdlp_update_status") or "{}")
        except ValueError:
            return {}

    async def _save_status(self, result: UpdateResult, reason: str) -> None:
        await self.bot.db.meta_set("ytdlp_update_status", json.dumps({
            "at": time.time(), "before": result.before, "after": result.after, "channel": result.channel,
            "ok": result.ok, "changed": result.changed, "reason": reason[:200], "summary": result.summary(),
        }, ensure_ascii=False))

    # ── samooprava ──
    @commands.Cog.listener()
    async def on_jesus_ytdlp_failure(self, guild_id: Optional[int], kind: str, error: BaseException) -> None:
        if kind != ErrorKind.YOUTUBE or not self.bot.config.auto_update_ytdlp or self.lock.locked():
            return
        last = float(await self.bot.db.meta_get("ytdlp_update_last") or 0)
        if time.time() - last < MIN_INTERVAL:
            return
        self._spawn(self.repair(f"YouTube selhává: {truncate(str(error), 150)}"))

    async def repair(self, reason: str, *, nightly_only: bool = False) -> Optional[UpdateResult]:
        """Aktualizuje yt-dlp (stable, případně nightly). Při nové verzi naplánuje restart."""
        if self.lock.locked():
            return None
        async with self.lock:
            await self.bot.db.meta_set("ytdlp_update_last", str(time.time()))
            result = await self.updater.update(pre=nightly_only)
            if not result.changed and not nightly_only and result.ok:
                result = await self.updater.update(pre=True)
            await self._save_status(result, reason)
            if result.changed:
                await self.bot.db.meta_set("ytdlp_update_pending", json.dumps({
                    "from": result.before, "to": result.after, "channel": result.channel, "reason": reason[:200],
                }, ensure_ascii=False))
                self._spawn(self.restart_when_idle(result.summary()))
            else:
                await self.bot.notify_admins(
                    "🎵 Aktualizace yt-dlp nepomohla",
                    f"**Důvod:** {truncate(reason, 300)}\n**Výsledek:** {result.summary()}\n\n{HELP_TEXT}",
                    color=Colors.WARN,
                )
            return result

    async def restart_when_idle(self, reason: str) -> None:
        self.restart_reason = reason
        waited = 0
        while self.bot.is_busy() and waited < RESTART_WAIT_MAX:
            await asyncio.sleep(RESTART_POLL)
            waited += RESTART_POLL
        self.bot.request_restart(reason)

    async def _after_update(self) -> None:
        raw = await self.bot.db.meta_get("ytdlp_update_pending")
        if not raw:
            return
        await self.bot.db.execute("DELETE FROM meta WHERE key = 'ytdlp_update_pending'")
        try:
            pending = json.loads(raw)
        except ValueError:
            return
        ok, detail = await self.test_youtube()
        change = f"yt-dlp {pending.get('from')} → {pending.get('to')} ({pending.get('channel')})"
        if ok:
            await self.bot.notify_admins("✅ yt-dlp byl aktualizován", f"{change}\nZkušební video: {detail}", color=Colors.SUCCESS)
            return
        if pending.get("channel") == "stable":
            log.warning("yt-dlp: ani po aktualizaci YouTube nejde (%s) – zkouším nightly", detail)
            self._spawn(self.repair(f"po aktualizaci {change} YouTube pořád nejde", nightly_only=True))
            return
        await self.bot.notify_admins(
            "🎵 Přehrávání z YouTube nefunguje ani po aktualizaci",
            f"{change}\nZkušební video: {detail}\n\n{HELP_TEXT}",
            color=Colors.ERROR,
        )

    async def test_youtube(self) -> Tuple[bool, str]:
        yt = getattr(self.bot, "ytdlp", None)
        if yt is None:
            return False, "hudba není načtená"
        try:
            info = await asyncio.wait_for(yt.extract(TEST_VIDEO), 90)
            return True, f"✅ {truncate(info.title, 60)}"
        except Exception as e:
            return False, f"❌ `{truncate(str(e), 200)}`"

    # ── po startu ──
    @commands.Cog.listener()
    async def on_jesus_ready(self) -> None:
        for step in (self._report_boot, self._announce_version, self._after_update):
            try:
                await step()
            except Exception:
                log.exception("Údržba po startu: %s selhalo", step.__name__)

    async def _report_boot(self) -> None:
        report = bootguard.mark_ready(self.bot.config.state_dir)
        if not report:
            return
        n = report["failures"]
        lines = [f"Počet předchozích ukončení bota bez řádného vypnutí: {n} (pád nebo výpadek)."]
        if report.get("last_error"):
            lines.append(f"**Poslední chyba:** `{truncate(report['last_error'], 400)}`")
        lines.append("Podrobnosti v logu: `journalctl -u discordbot -n 200`.")
        await self.bot.notify_admins("⚠️ Bot nebyl naposledy řádně ukončen", "\n".join(lines), color=Colors.WARN)

    async def _announce_version(self) -> None:
        last = await self.bot.db.meta_get("last_version")
        if last == __version__:
            return
        await self.bot.db.meta_set("last_version", __version__)
        notes = changelog_excerpt(__version__)
        desc = f"„{CODENAME}“" + (f" · předtím {last}" if last else "")
        if notes:
            desc += f"\n\n{notes}"
        log.info("Nasazena verze %s (předtím %s)", __version__, last or "?")
        await self.bot.notify_admins(f"✅ Nasazena verze {__version__}", desc, color=Colors.SUCCESS)


class UpdateButton(discord.ui.View):
    """Tlačítko v /diag – jen pro vlastníka bota."""

    def __init__(self, cog: Maintenance) -> None:
        super().__init__(timeout=600)
        self.cog = cog

    @discord.ui.button(label="Aktualizovat yt-dlp", emoji="🔧", style=discord.ButtonStyle.secondary)
    async def update(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if not await self.cog.bot.is_owner(interaction.user):
            await interaction.response.send_message("❌ Tuto akci může provést pouze vlastník bota.", ephemeral=True)
            return
        if self.cog.lock.locked():
            await interaction.response.send_message("⏳ Aktualizace už běží.", ephemeral=True)
            return
        button.disabled = True
        await interaction.response.edit_message(view=self)
        result = await self.cog.repair(f"ručně z /diag ({interaction.user})")
        if result is None:
            text = "⏳ Aktualizace už běží."
        elif result.changed:
            text = f"✅ {result.summary()}\nBot se restartuje, až nikdo nebude poslouchat hudbu."
        else:
            text = f"ℹ️ {result.summary()}"
        await interaction.followup.send(text, ephemeral=True)


async def setup(bot: JesusBot) -> None:
    await bot.add_cog(Maintenance(bot))
