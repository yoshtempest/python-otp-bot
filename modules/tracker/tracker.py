"""Rastreamento do inimigo — composição fina dos responsáveis.

Cada parte mora em ``modules/tracker/``: estado, geometria, cliques sintéticos,
listener, seleção e movimento. Aqui só há configuração e montagem dos mixins.
"""

from __future__ import annotations

import threading

from pynput import mouse

from modules.capture.capture import Point, Region
from modules.tracker.geometry import GeometryMixin
from modules.tracker.listener import ListenerMixin
from modules.tracker.movement import MovementMixin
from modules.tracker.selection import SelectionMixin
from modules.tracker.state import StateMixin
from modules.tracker.synthetic import SyntheticMixin
from modules.tracker.tracker_base import MouseTrackerBase

__all__ = ["MouseTracker", "Point"]


class MouseTracker(
    ListenerMixin,
    SelectionMixin,
    SyntheticMixin,
    MovementMixin,
    GeometryMixin,
    StateMixin,
    MouseTrackerBase,
):
    """Observa cliques e guarda a última posição confirmada do alvo."""

    def __init__(
        self,
        select_button: str = "left",
        game_region: Region | None = None,
        ignored_regions: tuple[Region, ...] | None = None,
        require_confirmation: bool = True,
        confirm_timeout: float = 2.0,
        suppression_seconds: float = 0.25,
        synthetic_tolerance: int = 6,
    ) -> None:
        """Cria travamento, listener e estado do rastreador."""
        self.select_button = getattr(
            mouse.Button, select_button.lower(), mouse.Button.left
        )
        self.game_region = game_region
        self.ignored_regions: tuple[Region, ...] = ignored_regions or ()
        self.require_confirmation = require_confirmation
        self.confirm_timeout = confirm_timeout
        self.suppression_seconds = suppression_seconds
        self.synthetic_tolerance = synthetic_tolerance

        # last_enemy_position é sempre uma posição confirmada (barra apareceu).
        self.last_enemy_position: Point | None = None
        self.pending_position: Point | None = None
        self.on_enemy_selected = None

        self._pending_since = 0.0
        self._blocked_regions: tuple[Region, ...] = ()
        self._enabled = False
        # (botão, coordenada, expira_em) dos cliques gerados pelo bot.
        self._expected_synthetic: list[tuple[mouse.Button, Point, float]] = []
        self._lock = threading.Lock()
        self._listener: mouse.Listener | None = None
