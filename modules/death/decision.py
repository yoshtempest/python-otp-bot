"""Regras de decisão: combina as pistas e exige confirmações consecutivas."""

from __future__ import annotations

import time

from modules.death.detector_base import DeathDetectorBase


class DecisionMixin(DeathDetectorBase):
    """Transforma OCR + barra em um único sinal de morte."""

    def check(self) -> bool:
        """Retorna True após N checagens consecutivas indicando morte."""
        now = time.monotonic()
        if now - self._last_check < self.check_interval:
            return False
        self._last_check = now

        if self.require_armed and not self.armed:
            self._reset_hits()
            return False
        if self.tracker.last_enemy_position is None:
            self._reset_hits()
            return False

        ocr = self.loot_message_visible()
        bar = self.target_bar_visible()

        # None = informação indisponível; nesse caso a outra pista decide.
        if ocr is None:
            dead = bar is False
        elif bar is None:
            dead = ocr is True
        elif self.require_both:
            dead = ocr is True and bar is False
        else:
            dead = ocr is True or bar is False

        if self.verbose:
            print(f"[morte] OCR={ocr}, barra={bar}, morto={dead}, acertos={self._hits}")
        self._hits = self._hits + 1 if dead else 0
        if self._hits >= self.confirmations:
            self._reset_hits()
            return True
        return False
