"""Correção da posição do alvo quando a barra de vida se move."""

from __future__ import annotations

import math

from modules.capture.capture import Point
from modules.tracker.tracker_base import MouseTrackerBase


class MovementMixin(MouseTrackerBase):
    """Acompanha o deslocamento detectado pela barra de vida."""

    def shift_position(
        self,
        detected_bar: Point,
        expected_bar: Point,
        min_delta: int,
        max_delta: int,
    ) -> None:
        dx = detected_bar[0] - expected_bar[0]
        dy = detected_bar[1] - expected_bar[1]
        distance = math.hypot(dx, dy)
        if distance < min_delta or distance > max_delta:
            return
        with self._lock:
            if self.last_enemy_position is not None:
                self.last_enemy_position = (
                    int(self.last_enemy_position[0] + dx),
                    int(self.last_enemy_position[1] + dy),
                )
            if self.pending_position is not None:
                self.pending_position = (
                    int(self.pending_position[0] + dx),
                    int(self.pending_position[1] + dy),
                )
