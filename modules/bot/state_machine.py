"""Máquina de estados: combate → abrir loot → coletar → fechar."""

from __future__ import annotations

from collections.abc import Callable

import config as cfg
from modules.bot.base import BotBase
from modules.bot.states import State


class StateMachineMixin(BotBase):
    """Executa um passo por ciclo e delega o trabalho para os outros mixins."""

    def _step(self) -> None:
        handlers: dict[State, Callable[[], None]] = {
            State.COMBAT: self._handle_combat,
            State.OPEN_LOOT: self._handle_open_loot,
            State.COLLECT: self._handle_collect,
            State.CLOSE: self._handle_close,
        }
        handlers[self.state]()

    def _handle_combat(self) -> None:
        if not self.combat.tick(True):
            self._pause()
            return

        self._track_enemy_movement()
        self.tracker.update(self.death.target_bar_visible())
        if self.death.check():
            print("Morte detectada (Loot of + sem barra de vida).")
            self.state = State.OPEN_LOOT

    def _track_enemy_movement(self) -> None:
        if not cfg.TRACK_BAR_MOVEMENT:
            return
        detected = self.death.bar_position()
        expected = self.death.expected_bar_center()
        if detected is not None and expected is not None:
            self.tracker.shift_position(
                detected,
                expected,
                cfg.BAR_MOVE_MIN_DELTA,
                cfg.BAR_MOVE_MAX_DELTA,
            )

    def _handle_open_loot(self) -> None:
        self.combat.tick(False)
        self._open_loot()

    def _handle_collect(self) -> None:
        self.combat.tick(False)
        if self._panel is None:
            self._finish_loot()
            return

        result = self.collector.collect(self._panel, self._can_work)
        self._panel = result.panel or self._panel
        if result.success:
            self.state = State.CLOSE
        elif result.reason == "pausado":
            return
        else:
            print(f"Coleta interrompida: {result.reason}.")
            self._finish_loot()

    def _handle_close(self) -> None:
        self.combat.tick(False)
        if self._panel is not None and not self.collector.close_panel(self._panel, self._can_work):
            print("Falha ao fechar o painel; estado será reiniciado.")
        self._finish_loot()
