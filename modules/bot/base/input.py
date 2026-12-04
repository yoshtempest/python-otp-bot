"""Controle de entrada."""

from __future__ import annotations

from pynput import mouse as pynput_mouse
from modules.capture.capture import Point
from modules.bot.base.attrs import BotAttrs


class BotInputBase(BotAttrs):

    _panel: LootPanel | None

    _mouse_before_loot: Point | None

    _target_mark_position: Point | None

    _hotkeys: pynput_keyboard.GlobalHotKeys | None

    _suppress_exit_until: float



    capture: ScreenCapture

    tracker: MouseTracker

    death: DeathDetector

    detector: LootDetector

    combat: CombatController

    collector: LootCollector
