"""Ciclo de vida."""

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


class BotLifecycleBase(BotAttrs):
    def run(self) -> None:

        """Inicia os listeners e mant├®m o loop principal at├® o usu├írio sair."""

        raise NotImplementedError

    def _start_listeners(self) -> None:

        """Registra F6, ESC e o listener de cliques do mouse."""

        raise NotImplementedError

    def _stop_listeners(self) -> None:

        """Remove os listeners para n├úo deixar teclas presas."""

        raise NotImplementedError

    def _print_instructions(self) -> None:

        """Mostra no console como usar o modo escolhido."""

        raise NotImplementedError

    def _warn_calibration(self) -> None:

        """Avisa quando falta algum exemplo de imagem em assets/."""

        raise NotImplementedError

    def _main_loop(self) -> None:

        """Repete o passo atual at├® o usu├írio pedir para sair."""

        raise NotImplementedError



    #m├íquina de estados
