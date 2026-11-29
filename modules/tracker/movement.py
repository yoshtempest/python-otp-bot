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
        """Move a posição do inimigo conforme a barra se deslocou."""
        dx = detected_bar[0] - expected_bar[0]
        dy = detected_bar[1] - expected_bar[1]
        distance = math.hypot(dx, dy)
        if distance < min_delta or distance > max_delta:
            return
        with self._lock:
            if self.last_enemy_position is not None:
                moved = (
                    int(self.last_enemy_position[0] + dx),
                    int(self.last_enemy_position[1] + dy),
                )
                # Nunca deixa a correção sair da área do jogo ou entrar na
                # interface (chat, inventário etc.). O clique de loot usa
                # exatamente esta posição.
                if self._allowed_position(moved):
                    self.last_enemy_position = moved
            if self.pending_position is not None:
                moved = (
                    int(self.pending_position[0] + dx),
                    int(self.pending_position[1] + dy),
                )
                if self._allowed_position(moved):
                    self.pending_position = moved

    def _allowed_position(self, position: Point) -> bool:
        """Verifica se a nova posição é plausível."""
        if self.game_region is not None and not self._inside(position, self.game_region):
            return False
        return not any(self._inside(position, region) for region in self.ignored_regions)
