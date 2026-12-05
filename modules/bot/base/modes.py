"""Contrato dos modos."""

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


class BotModesBase(BotAttrs):
    def _handle_capture(self) -> None:

        """Executa um passo do modo Capture."""

        raise NotImplementedError

    def _handle_honrado(self) -> None:

        """Executa um passo do modo O mais honrado."""

        raise NotImplementedError

    def _handle_gatuno(self) -> None:

        """Executa um passo do modo Gatuno."""

        raise NotImplementedError

    def _gatuno_tick(self) -> None:

        """Executa um passo do Gatuno (tamb├®m usado pelo BobbyFischer)."""

        raise NotImplementedError

    def _handle_bobby(self) -> None:

        """Executa um passo do modo BobbyFischer."""

        raise NotImplementedError



    #fluxo do loot
