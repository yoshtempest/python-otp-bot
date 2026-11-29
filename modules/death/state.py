"""Armazena o estado de prontidão da detecção de morte."""

from __future__ import annotations

from modules.death.detector_base import DeathDetectorBase


class ArmingMixin(DeathDetectorBase):
    """Só permite detectar morte depois de um novo inimigo selecionado."""

    def arm(self) -> None:
        """Chamado quando um novo inimigo é confirmado na tela."""
        self.armed = True
        self._reset_hits()

    def disarm(self) -> None:
        """Evita que a mesma mensagem dispare a coleta uma segunda vez."""
        self.armed = not self.require_armed
        self._reset_hits()

    def _reset_hits(self) -> None:
        """Zera confirmações e exige ver o inimigo novamente no BattleMenu."""
        self._hits = 0
        self._seen_with_enemy = False
        self._battle_last_state = None
