"""Regras de decisão: BattleMenu primeiro, OCR/barra como reserva."""

from __future__ import annotations

import time

from modules.death.detector_base import DeathDetectorBase


class DecisionMixin(DeathDetectorBase):
    """Transforma as pistas em um único sinal de morte."""

    def check(self) -> bool:
        """Retorna True após N checagens consecutivas indicando morte."""
        now = time.monotonic()
        if now - self._last_check < self.check_interval:
            return False
        self._last_check = now

        if self.require_armed and not self.armed:
            self._reset_hits()
            return False
        # Com o BattleMenu calibrado, os cliques usam posições fixas: não
        # precisamos da última posição do inimigo para abrir o loot.
        if self.tracker.last_enemy_position is None and not self.battle_menu_ready():
            self._reset_hits()
            return False

        dead = self._is_dead()
        if self.verbose:
            self._report_clues(dead)

        self._hits = self._hits + 1 if dead else 0
        if self._hits >= self.confirmations:
            self._reset_hits()
            return True
        return False

    def _is_dead(self) -> bool:
        """Aplica a regra nova quando calibrada; senão usa a regra antiga."""
        if self.battle_menu_ready():
            battle = self.enemy_present()
            if battle is True:
                # Só aceita a ausência depois de ver o inimigo no BattleMenu.
                self._seen_with_enemy = True
            return battle is False and self._seen_with_enemy

        ocr = self.loot_message_visible()
        bar = self.target_bar_visible()
        # None = informação indisponível; nesse caso a outra pista decide.
        if ocr is None:
            return bar is False
        if bar is None:
            return ocr is True
        if self.require_both:
            return ocr is True and bar is False
        return ocr is True or bar is False

    def _report_clues(self, dead: bool) -> None:
        """Mostra no console qual pista decidiu a morte."""
        if self.battle_menu_ready():
            print(
                f"[morte] BattleMenu={self.enemy_present()}, "
                f"visto={self._seen_with_enemy}, morto={dead}, "
                f"acertos={self._hits} ({self.battle_menu_detail()})"
            )
            return
        ocr = self.loot_message_visible()
        bar = self.target_bar_visible()
        print(
            f"[morte] OCR={ocr}, barra={bar}, morto={dead}, acertos={self._hits}"
        )
