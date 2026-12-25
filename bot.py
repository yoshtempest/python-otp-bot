"""Ponto de entrada do bot.

A lógica está dividida em mixins dentro de ``modules/``; aqui só montamos o
objeto e delegamos a execução para o ciclo de vida.
"""

from __future__ import annotations

import sys
import threading

import config as cfg
from modules.attack_keys import default_loop_interval, parse_loop_interval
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
from modules.bot.modes import (
    DEFAULT_MODE,
    BotMode,
    mode_config,
    normalize_modes,
    primary_mode,
)
from modules.bot.state_machine import StateMachineMixin
from modules.bot.states import State

# O console do Windows pode estar em cp1252 e quebrar ao imprimir textos com
# acentos/símbolos dos modos. UTF-8 com substituição evita derrubar o bot.
_reconfigure = getattr(sys.stdout, "reconfigure", None)
if callable(_reconfigure):
    try:
        _reconfigure(encoding="utf-8", errors="replace")
    except (OSError, ValueError):
        pass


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
        mode: BotMode | str | None = None,
        attack_keys: tuple[str, ...] | list[str] | None = None,
        capture_points: tuple[tuple[int, int], ...] | list[tuple[int, int]] | None = None,
        mimic_action: str = cfg.MIMIC_DEFAULT_ACTION,
        mimic_recording: str | None = None,
        mimic_loop: bool = cfg.MIMIC_LOOP,
        crazy_rules: list[dict] | None = None,
        modes: tuple[BotMode | str, ...] | list[BotMode | str] | None = None,
        loop_interval: float | None = None,
    ) -> None:
        """Monta o bot com um ou mais modos e cria seus componentes."""
        self.running = threading.Event()
        self.shutdown = threading.Event()
        self._gate = threading.Condition()
        self._exclusive_mode = None
        self._captcha_active = False
        self._captcha_pending = False
        self._thread_mode = threading.local()

        selected = modes if modes is not None else [mode if mode is not None else DEFAULT_MODE]
        self.modes = tuple(normalize_modes(selected))
        self.active_modes = set(self.modes)
        self._primary_mode = primary_mode(self.modes)
        self.mode = self._primary_mode or self.modes[0]
        self.mode_config = mode_config(self.mode)
        self.state = State.COMBAT if self._primary_mode is not None else State.IDLE

        self.attack_keys = (
            tuple(attack_keys) if attack_keys is not None else tuple(cfg.ATTACK_KEYS)
        )
        self.loop_interval = (
            default_loop_interval()
            if loop_interval is None
            else parse_loop_interval(loop_interval)
        )
        self.capture_points = (
            tuple((int(x), int(y)) for x, y in capture_points)
            if capture_points is not None
            else ()
        )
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
        self.bobby_captcha_captured = False
        self.bobby_template = None
        self.bobby_template_warned = False
        self.bobby_no_captcha_template = None
        self.bobby_no_captcha_template_warned = False
        self.bobby_with_captcha_template = None
        self.bobby_with_captcha_template_warned = False
        self._bobby_captcha_music = False
        self._bobby_captcha_started_at = 0.0
        self._bobby_captcha_failure_sounded = False
        self.mimic_action = str(mimic_action)
        self.mimic_recording = mimic_recording
        self.mimic_loop = bool(mimic_loop)
        self._mimic_started = False
        self._mimic_recorder = None
        self._mimic_player = None
        self._mimic_watcher = None
        self.crazy_rules = list(crazy_rules or [])
        self._crazy_started = False
        self._crazy_player = None
        self._megazord_started = False
        self._megazord_stop_event = None
        self._megazord_player = None
        self._megazord_lock = threading.RLock()
        self._megazord_threads = []
        self._megazord_last_wasd_at = 0.0
        self._megazord_gap_armed = True
        self._megazord_gatuno_active = False
        self.za_warudo_next_at = 0.0
        self.za_warudo_missing_warned = False
        self._fulano_capture = None
        self._fulano_reset()
        self._hunter_capture = None
        self._hunter_reset()
        self._worker_threads = []
        self.on_event = None

        self._panel = None
        self._mouse_before_loot = None
        self._target_mark_position = None
        self._hotkeys = None
        self._suppress_exit_until = 0.0

        self._build_all()


def main() -> None:
    """Lê argumentos, escolhe a interface e inicia o bot."""
    if "--gui" in sys.argv[1:]:
        from bot_gui import main as gui_main

        gui_main()
        return
    Bot().run()


if __name__ == "__main__":
    main()
