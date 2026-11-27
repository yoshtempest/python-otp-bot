"""Ponto de entrada do bot.

A lógica está dividida em mixins dentro de ``modules/``; aqui só montamos o
objeto e delegamos a execução para o ciclo de vida.
"""

from __future__ import annotations

import threading

from modules.bot_base import BotBase
from modules.bot_components import ComponentBuilderMixin
from modules.bot_input import InputMixin
from modules.bot_lifecycle import LifecycleMixin
from modules.bot_loot_flow import LootFlowMixin
from modules.bot_state_machine import StateMachineMixin
from modules.bot_states import State


class Bot(
    LifecycleMixin,
    StateMachineMixin,
    LootFlowMixin,
    InputMixin,
    ComponentBuilderMixin,
    BotBase,
):
    """Composição fina: estado + componentes + entrada + estados + loot + loop."""

    def __init__(self) -> None:
        self.running = threading.Event()
        self.shutdown = threading.Event()
        self.state = State.COMBAT

        self._panel = None
        self._mouse_before_loot = None
        self._hotkeys = None
        self._suppress_exit_until = 0.0

        self._build_all()


def main() -> None:
    Bot().run()


if __name__ == "__main__":
    main()
