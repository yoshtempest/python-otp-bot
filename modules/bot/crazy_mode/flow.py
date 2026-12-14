"""Entrada do estado Crazy no ciclo do bot."""

from __future__ import annotations

from modules.bot.base import BotBase
from modules.bot.crazy_mode.playback import CrazyPlaybackMixin
from modules.bot.modes import BotMode


class CrazyModeMixin(CrazyPlaybackMixin, BotBase):
    """Reproduz uma gravação do Mímico com deslizes e inversão no loop."""

    def _handle_crazy(self) -> None:
        """Inicia a reprodução uma única vez por ativação."""
        if BotMode.CRAZY not in self.active_modes:
            return
        if self._crazy_started:
            return
        self._crazy_started = True
        self._crazy_start()
