"""Eventos e montagem."""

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


class BotEventsBase(BotAttrs):
    def _emit_event(self, name: str, payload: object = None) -> None:

        """Avisa a interface sobre algo que aconteceu, sem depender dela."""

        if self.on_event is None:

            return

        try:

            self.on_event(name, payload)

        except Exception as exc:  # noqa: BLE001 - a interface nunca para o bot

            print(f"[interface] evento {name} falhou: {exc}")



    #montagem

    def _configure_pyautogui(self) -> None:

        """Aplica pausa e fail-safe do PyAutoGUI a partir do config."""

        raise NotImplementedError

    def _build_all(self) -> None:

        """Cria todos os componentes usados pelo bot."""

        raise NotImplementedError



    #controle de entrada
