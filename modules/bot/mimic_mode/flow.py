"""Entrada do estado Mímico no ciclo do bot."""

from __future__ import annotations

from modules.bot.base import BotBase
from modules.bot.mimic_mode.instructions import MimicInstructionsMixin
from modules.bot.mimic_mode.lifecycle import MimicLifecycleMixin
from modules.bot.modes import BotMode
from modules.bot.states import State


class MimicModeMixin(MimicLifecycleMixin, MimicInstructionsMixin, BotBase):
    """Liga a gravação/reprodução ao F6 e ao ciclo de vida do bot."""

    def _handle_mimic(self) -> None:
        """Inicia a ação escolhida uma única vez por ativação."""
        if BotMode.MIMIC not in self.active_modes:
            self.state = State.COMBAT
            return
        if self._mimic_started:
            return
        self._mimic_started = True
        if str(self.mimic_action) == "play":
            self._mimic_start_playback()
        else:
            self._mimic_start_recording()
