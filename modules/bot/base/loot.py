"""Contrato do loot."""

from __future__ import annotations

import threading
from collections.abc import Callable

from pynput import keyboard as pynput_keyboard
from pynput import mouse as pynput_mouse

from modules.bot.modes import BotMode, ModeConfig
from modules.bot.states import State
from modules.capture.capture import Point, ScreenCapture
from modules.combat import CombatController
from modules.death.detector import DeathDetector
from modules.loot.collector import LootCollector
from modules.loot.detector import LootDetector, LootPanel
from modules.tracker.tracker import MouseTracker

from modules.bot.base.attrs import BotAttrs


class BotLootBase(BotAttrs):
    def _open_loot(self) -> None:

        """Valida a posi├º├úo, abre o loot e muda para o estado de coleta."""

        raise NotImplementedError

    def _prepare_loot(self) -> None:

        """Prepara o mouse e bloqueia novos cliques do usu├írio."""

        raise NotImplementedError

    def _open_panel(self, position: Point) -> LootPanel | None:

        """Clica no cad├íver e espera o painel aparecer."""

        raise NotImplementedError

    def _retry_point(self, position: Point, offset: tuple[int, int]) -> Point:

        """Calcula um ponto pr├│ximo ao cad├íver para nova tentativa."""

        raise NotImplementedError

    def _clickable(self, point: Point) -> bool:

        """Bloqueia cliques fora da ├írea do jogo ou sobre a interface."""

        raise NotImplementedError

    def _finish_loot(self) -> None:

        """Encerra a coleta e volta ao combate."""

        raise NotImplementedError

    def _return_to_combat(

        self, message: str | None = None, *, clear_position: bool = True

    ) -> None:

        """Restaura o mouse e volta ao estado de combate."""

        raise NotImplementedError

    def _restore_mouse(self) -> None:

        """Devolve o cursor ├á posi├º├úo anterior ao loot."""

        raise NotImplementedError
