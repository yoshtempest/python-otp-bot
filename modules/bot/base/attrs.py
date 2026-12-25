"""Atributos compartilhados do Bot."""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import TYPE_CHECKING

import numpy as np
from pynput import keyboard as pynput_keyboard

from modules.bot.modes import BotMode, ModeConfig
from modules.bot.states import State
from modules.capture.capture import Point, ScreenCapture
from modules.combat import CombatController
from modules.death.detector import DeathDetector
from modules.loot.collector import LootCollector
from modules.loot.detector import LootDetector, LootPanel
from modules.tracker.tracker import MouseTracker

if TYPE_CHECKING:
    from modules.mimic.player import MimicPlayer
    from modules.mimic.reactions import ReactionWatcher
    from modules.mimic.recorder import MimicRecorder


class BotAttrs:
    """Atributos compartilhados."""
    running: threading.Event
    shutdown: threading.Event
    state: State
    mode: BotMode
    modes: tuple[BotMode, ...]
    active_modes: set[BotMode]
    _primary_mode: BotMode | None
    _worker_threads: list[threading.Thread]
    mode_config: ModeConfig
    attack_keys: tuple[str, ...]
    loop_interval: float
    capture_points: tuple[tuple[int, int], ...]
    honrado_index: int
    honrado_order: list[int]
    honrado_used_orders: set[tuple[int, ...]]
    honrado_last_order: tuple[int, ...] | None
    honrado_next_key_at: float
    honrado_next_point_at: float
    gatuno_next_combo_at: float
    gatuno_enemy_seen_at: float
    gatuno_enemy_alert_after: float
    bobby_next_detect_at: float
    bobby_captcha_captured: bool
    bobby_template: np.ndarray | None
    bobby_template_warned: bool
    bobby_no_captcha_template: np.ndarray | None
    bobby_no_captcha_template_warned: bool
    bobby_with_captcha_template: np.ndarray | None
    bobby_with_captcha_template_warned: bool
    _bobby_captcha_music: bool
    _bobby_captcha_started_at: float
    _bobby_captcha_failure_sounded: bool
    mimic_action: str
    mimic_recording: str | None
    mimic_loop: bool
    _mimic_started: bool
    _mimic_recorder: MimicRecorder | None
    _mimic_player: MimicPlayer | None
    _mimic_watcher: ReactionWatcher | None
    crazy_rules: list[dict]
    _crazy_started: bool
    _crazy_player: MimicPlayer | None
    _megazord_started: bool
    _megazord_stop_event: threading.Event | None
    _megazord_player: MimicPlayer | None
    _megazord_lock: threading.RLock
    _megazord_threads: list[threading.Thread]
    _megazord_last_wasd_at: float
    _megazord_gap_armed: bool
    _megazord_gatuno_active: bool
    on_event: Callable[[str, object], None] | None
    _panel: LootPanel | None
    _mouse_before_loot: Point | None
    _target_mark_position: Point | None
    _hotkeys: pynput_keyboard.GlobalHotKeys | None
    _suppress_exit_until: float
    # Portão de prioridade: "exclusivo" (ex.: Za warudo) pausa os demais modos
    # durante uma ação; o captcha tem prioridade máxima e pausa todos.
    _gate: threading.Condition
    _exclusive_mode: BotMode | None
    _captcha_active: bool
    _captcha_pending: bool
    _thread_mode: threading.local
    za_warudo_next_at: float
    za_warudo_missing_warned: bool
    fulano_next_check_at: float
    fulano_player_seen_at: float
    fulano_chat_baseline: np.ndarray | None
    fulano_chat_hits: int
    _fulano_capture: ScreenCapture | None
    hunter_next_move_at: float
    hunter_next_action_at: float
    hunter_next_timed_at: float
    hunter_next_scan_at: float
    hunter_last_offset: tuple[int, int] | None
    hunter_blocked: int
    _hunter_templates: list[tuple[str, np.ndarray]] | None
    _hunter_capture: ScreenCapture | None
    capture: ScreenCapture
    tracker: MouseTracker
    death: DeathDetector
    detector: LootDetector
    combat: CombatController
    collector: LootCollector
