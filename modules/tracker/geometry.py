"""Filtro espacial de cliques: jogo, interface e painel de loot."""

from __future__ import annotations

from modules.capture.capture import Point
from modules.tracker.tracker_base import MouseTrackerBase


class GeometryMixin(MouseTrackerBase):
    """Só aceita cliques dentro da área do jogo e fora da interface."""

    def _position_allowed(self, position: Point) -> bool:
        """Verifica se o clique está dentro da área do jogo."""
        if self.game_region is not None and not self._inside(position, self.game_region):
            return False
        if any(self._inside(position, region) for region in self.ignored_regions):
            return False
        if any(self._inside(position, region) for region in self._blocked_regions):
            return False
        return True
