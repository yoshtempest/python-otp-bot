"""Ponto de entrada do bot.

A lógica está dividida em mixins dentro de ``modules/``; aqui só montamos o
objeto e delegamos a execução para o ciclo de vida.
"""

from __future__ import annotations

import sys
import threading

import config as cfg
from modules.dpi import make_dpi_aware

# Antes de qualquer módulo que importe pyautogui/pynput. Sem isso o pyautogui
# fixa o processo no modo de DPI antigo e os cliques do pynput caem em outro
# lugar (normalmente mais para o canto inferior direito).
make_dpi_aware()

from modules.bot.base import BotBase
from modules.bot.components import ComponentBuilderMixin
from modules.bot.input import InputMixin
from modules.bot.lifecycle import LifecycleMixin
from modules.bot.loot_flow import LootFlowMixin
from modules.bot.modes import DEFAULT_MODE, BotMode, mode_config
from modules.bot.state_machine import StateMachineMixin
from modules.bot.states import State


class Bot(
    LifecycleMixin,
    StateMachineMixin,
    LootFlowMixin,
    InputMixin,
    ComponentBuilderMixin,
    BotBase,
):
    """Composição fina: estado + componentes + entrada + estados + loot + loop."""

    def __init__(
        self,
        mode: BotMode | str = DEFAULT_MODE,
        attack_keys: tuple[str, ...] | list[str] | None = None,
        capture_points: tuple[tuple[int, int], ...] | list[tuple[int, int]] | None = None,
        mimic_action: str = cfg.MIMIC_DEFAULT_ACTION,
        mimic_recording: str | None = None,
        mimic_loop: bool = cfg.MIMIC_LOOP,
    ) -> None:
        """Monta o bot no modo escolhido e cria seus componentes."""
        self.running = threading.Event()
        self.shutdown = threading.Event()
        self.state = State.COMBAT
        self.mode_config = mode_config(mode)
        self.mode = self.mode_config.key
        self.attack_keys = (
            tuple(attack_keys) if attack_keys is not None else tuple(cfg.ATTACK_KEYS)
        )
        self.capture_points = (
            tuple((int(x), int(y)) for x, y in capture_points)
            if capture_points is not None
            else ()
        )
        self.capture_index = 0
        self.capture_next_key_at = 0.0
        self.capture_next_extra_keys_at = 0.0
        self.honrado_index = 0
        self.honrado_order = []
        self.honrado_used_orders = set()
        self.honrado_last_order = None
        self.honrado_next_key_at = 0.0
        self.honrado_next_point_at = 0.0
        self.gatuno_next_combo_at = 0.0
        self.gatuno_enemy_seen_at = 0.0
        self.gatuno_enemy_alert_after = 0.0
        self.bobby_next_detect_at = 0.0
        self.bobby_template = None
        self.bobby_template_warned = False
        self.bobby_no_captcha_template = None
        self.bobby_no_captcha_template_warned = False
        self.bobby_with_captcha_template = None
        self.bobby_with_captcha_template_warned = False
        self.mimic_action = str(mimic_action)
        self.mimic_recording = mimic_recording
        self.mimic_loop = bool(mimic_loop)
        self._mimic_started = False
        self._mimic_recorder = None
        self._mimic_player = None
        self._megazord_started = False
        self._megazord_stop = None
        self._megazord_player = None
        self._megazord_lock = threading.RLock()
        self._megazord_threads = []
        self._megazord_last_wasd_at = 0.0
        self._megazord_gap_armed = True
        self._megazord_gatuno_active = False
        self.on_event = None

        self._panel = None
        self._mouse_before_loot = None
        self._target_mark_position = None
        self._hotkeys = None
        self._suppress_exit_until = 0.0

        self._build_all()
        if self.mode is BotMode.CAPTURE:
            self.state = State.CAPTURE
        elif self.mode is BotMode.HONRADO:
            self.state = State.HONRADO
        elif self.mode is BotMode.GATUNO:
            self.state = State.GATUNO
        elif self.mode is BotMode.BOBBY_FISCHER:
            self.state = State.BOBBY_FISCHER
        elif self.mode is BotMode.MIMIC:
            self.state = State.MIMIC
        elif self.mode is BotMode.MEGAZORD:
            self.state = State.MEGAZORD


def main() -> None:
    """Lê argumentos, escolhe a interface e inicia o bot."""
    if "--gui" in sys.argv[1:]:
        from bot_gui import main as gui_main

        gui_main()
        return
    Bot().run()


if __name__ == "__main__":
    main()
