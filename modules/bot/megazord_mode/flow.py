"""Entrada do estado Megazord no ciclo do bot."""

from __future__ import annotations

from modules.bot.base import BotBase
from modules.bot.megazord_mode.instructions import MegazordInstructionsMixin
from modules.bot.megazord_mode.playback import MegazordPlaybackMixin
from modules.bot.megazord_mode.workers import MegazordWorkersMixin
from modules.bot.modes import BotMode
from modules.bot.states import State


class MegazordModeMixin(
    MegazordPlaybackMixin,
    MegazordWorkersMixin,
    MegazordInstructionsMixin,
    BotBase,
):
    """Combina Mímico, O mais honrado e rajadas do Gatuno."""

    def _handle_megazord(self) -> None:
        """Inicia a combinação uma única vez por ativação."""
        if BotMode.MEGAZORD not in self.active_modes:
            self.state = State.COMBAT
            return
        if self._megazord_started:
            return
        self._megazord_started = True
        self._megazord_start()
