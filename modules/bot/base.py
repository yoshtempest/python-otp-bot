"""Base compartilhada pelos mixins que compõem o Bot.

Não executa nada: apenas declara atributos e assinaturas para que cada parte
possa chamar as outras com tipagem e sem importações circulares.
"""

from __future__ import annotations

import threading
from collections.abc import Callable

from pynput import keyboard as pynput_keyboard

from modules.bot.modes import BotMode, ModeConfig
from modules.bot.states import State
from modules.combat import CombatController
from modules.death.detector import DeathDetector
from modules.loot.collector import LootCollector
from modules.loot.detector import LootDetector, LootPanel
from modules.tracker.tracker import MouseTracker
from modules.capture.capture import Point, ScreenCapture


class BotBase:
    """Contrato de atributos e métodos usado por todos os mixins."""

    running: threading.Event
    shutdown: threading.Event
    state: State
    mode: BotMode
    mode_config: ModeConfig
    on_event: Callable[[str, object], None] | None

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

    def _emit_event(self, name: str, payload: object = None) -> None:
        """Avisa a interface sobre algo que aconteceu, sem depender dela."""
        if self.on_event is None:
            return
        try:
            self.on_event(name, payload)
        except Exception:
            # A falha da interface nunca pode parar o bot.
            pass

    #montagem
    def _configure_pyautogui(self) -> None:
        raise NotImplementedError

    def _build_all(self) -> None:
        raise NotImplementedError

    #controle de entrada
    def toggle(self) -> None:
        raise NotImplementedError

    def _pause(self) -> None:
        raise NotImplementedError

    def click(self, point: Point, button: str) -> None:
        raise NotImplementedError

    def _click_pynput(self, point: Point, button: str) -> None:
        raise NotImplementedError

    def press_escape_safely(self) -> None:
        raise NotImplementedError

    def _request_exit(self) -> None:
        raise NotImplementedError

    def _can_work(self) -> bool:
        raise NotImplementedError

    def _on_enemy_selected(self, position: Point) -> None:
        raise NotImplementedError

    #ciclo de vida
    def run(self) -> None:
        raise NotImplementedError

    def _start_listeners(self) -> None:
        raise NotImplementedError

    def _stop_listeners(self) -> None:
        raise NotImplementedError

    def _print_instructions(self) -> None:
        raise NotImplementedError

    def _warn_calibration(self) -> None:
        raise NotImplementedError

    def _main_loop(self) -> None:
        raise NotImplementedError

    #máquina de estados
    def _step(self) -> None:
        raise NotImplementedError

    def _handle_combat(self) -> None:
        raise NotImplementedError

    def _track_enemy_movement(self, bar_visible: bool | None) -> None:
        raise NotImplementedError

    def _handle_open_loot(self) -> None:
        raise NotImplementedError

    def _handle_collect(self) -> None:
        raise NotImplementedError

    def _handle_close(self) -> None:
        raise NotImplementedError

    #fluxo do loot
    def _open_loot(self) -> None:
        raise NotImplementedError

    def _prepare_loot(self) -> None:
        raise NotImplementedError

    def _open_panel(self, position: Point) -> LootPanel | None:
        raise NotImplementedError

    def _retry_point(self, position: Point, offset: tuple[int, int]) -> Point:
        raise NotImplementedError

    def _clickable(self, point: Point) -> bool:
        raise NotImplementedError

    def _finish_loot(self) -> None:
        raise NotImplementedError

    def _return_to_combat(
        self, message: str | None = None, *, clear_position: bool = True
    ) -> None:
        raise NotImplementedError

    def _restore_mouse(self) -> None:
        raise NotImplementedError
