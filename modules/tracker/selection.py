"""Confirmação da seleção do inimigo pela barra de vida."""

from __future__ import annotations

import time

from modules.tracker.tracker_base import MouseTrackerBase


class SelectionMixin(MouseTrackerBase):
    """Promove o candidato a alvo quando a barra aparece."""

    def update(self, bar_visible: bool | None) -> None:
        """Confirma a posição pendente; timeout nunca apaga posição confirmada."""
        with self._lock:
            now = time.monotonic()
            self._expected_synthetic = [
                item for item in self._expected_synthetic if item[2] > now
            ]
            if self.pending_position is None:
                return

            elapsed = now - self._pending_since
            if bar_visible is True or (
                bar_visible is None and not self.require_confirmation
            ):
                position = self.pending_position
                self.last_enemy_position = position
                self.pending_position = None
                self._pending_since = 0.0
                callback = self.on_enemy_selected
            elif self.require_confirmation and elapsed >= self.confirm_timeout:
                print(
                    f"Seleção em {self.pending_position} não confirmada "
                    "(barra não apareceu)."
                )
                self.pending_position = None
                self._pending_since = 0.0
                return
            else:
                return

        if callback is not None:
            callback(position)
