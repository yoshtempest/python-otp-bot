"""Composição do controlador."""

from __future__ import annotations

import asyncio
import sys
import threading
from typing import Any

import config as cfg
from modules.attack_keys import default_loop_interval, normalize_keys
from modules.bot.modes import DEFAULT_MODE, BotMode, ModeConfig, available_modes
from modules.mimic.storage import list_recordings
from modules.music import MUSIC
from modules.profile import PROFILE
from server.calibration_service import CalibrationService
from server.controller.actions import ActionsMixin
from server.controller.crazy import CrazyMixin
from server.controller.mimic import MimicMixin
from server.controller.music import MusicMixin
from server.controller.points import PointsMixin
from server.controller.profile import ProfileMixin
from server.controller.runtime import RuntimeMixin
from server.controller.state import StateMixin
from server.controller.watch import WatchMixin
from server.overlay import ThreadedOverlay


class AppController(
    StateMixin, WatchMixin, ActionsMixin, PointsMixin, MimicMixin, CrazyMixin,
    ProfileMixin, MusicMixin, RuntimeMixin
):
    """Guarda escolhas da tela, executa o bot e publica o log em tempo real."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._clients: set[asyncio.Queue[dict[str, Any]]] = set()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._last_status: dict[str, Any] | None = None
        self._picking_point = False
        self._picking_music = False
        self._picking_reaction = False
        self._console = sys.stdout

        self.modes: list[ModeConfig] = available_modes()
        self.selected_modes: list[BotMode] = [DEFAULT_MODE]
        self.attack_keys: list[str] = normalize_keys(cfg.ATTACK_KEYS)
        self.loop_interval: float = default_loop_interval()
        self.capture_points: list[tuple[int, int]] = self._load_capture_points()
        self.mimic_action: str = str(cfg.MIMIC_DEFAULT_ACTION)
        self.mimic_loop: bool = bool(cfg.MIMIC_LOOP)
        recordings = list_recordings()
        self.mimic_recording: str | None = recordings[0] if recordings else None
        self.crazy_rules: list[dict] = []

        self.bot = None
        self.thread: threading.Thread | None = None
        self.overlay = ThreadedOverlay()
        self.calibration = CalibrationService()
        self.profile = PROFILE
        self.music = MUSIC
