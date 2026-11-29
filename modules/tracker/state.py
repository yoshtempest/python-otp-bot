"""Estado do rastreador: ativação, regiões bloqueadas e limpeza."""

from __future__ import annotations

from modules.capture.capture import Region
from modules.tracker.tracker_base import MouseTrackerBase


class StateMixin(MouseTrackerBase):
    """Controla o que pode virar candidato a inimigo."""

    def set_enabled(self, enabled: bool) -> None:
        """Liga ou desliga o registro de cliques do usuário."""
        with self._lock:
            self._enabled = bool(enabled)
        if not enabled:
            self.clear_pending()

    def block_regions(self, regions: tuple[Region, ...]) -> None:
        """Define regiões onde cliques não são aceitos."""
        with self._lock:
            self._blocked_regions = regions

    def clear_position(self) -> None:
        """Apaga a última posição conhecida do inimigo."""
        with self._lock:
            self.last_enemy_position = None
            self.pending_position = None
            self._pending_since = 0.0

    def clear_pending(self) -> None:
        """Apaga o clique pendente de confirmação."""
        with self._lock:
            self.pending_position = None
            self._pending_since = 0.0
