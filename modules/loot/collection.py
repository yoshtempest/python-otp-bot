"""Coleta: clica sempre na primeira célula ocupada até o painel esvaziar."""

from __future__ import annotations

import time
from collections.abc import Callable

from modules.loot.collector_base import LootCollectorBase
from modules.loot.models import CollectResult, LootPanel


class CollectionMixin(LootCollectorBase):
    """Repete a coleta, ignorando células que não respondem ao clique."""

    def collect(
        self,
        panel: LootPanel,
        should_continue: Callable[[], bool],
    ) -> CollectResult:
        """Esvazia o painel; ``should_continue`` permite pausa/ESC imediata."""
        blocked: set[int] = set()
        unchanged: dict[int, int] = {}
        clicks = 0

        for step in range(self.max_clicks):
            if not should_continue():
                return CollectResult(False, "pausado", clicks, panel)

            if self.relocate_panel:
                current = self.detector.find()
                if current is not None:
                    panel = current

            screenshot = self.capture.grab()
            cells = self.detector.cell_rects(panel)
            available = [cell for cell in cells if cell.index not in blocked]
            occupied = self._occupied_cells(screenshot, available)

            self._save_debug(screenshot, panel, cells, occupied, step)

            if not occupied:
                reason = "vazio" if not blocked else "sem itens coletáveis"
                print(f"Coleta concluída ({reason}) após {clicks} clique(s).")
                return CollectResult(True, reason, clicks, panel)

            target = occupied[0]
            center = target.center()
            print(
                f"[Loot] item {clicks + 1}: clique direito na célula "
                f"{target.index} em {center}."
            )
            before = self._cell_image(screenshot, target)
            self.click(center, "right")
            clicks += 1
            time.sleep(self.refresh_delay)

            if not should_continue():
                return CollectResult(False, "pausado", clicks, panel)

            after_shot = self.capture.grab()
            after = self._cell_image(after_shot, target)
            if self.capture.similarity(before, after) >= 0.98:
                unchanged[target.index] = unchanged.get(target.index, 0) + 1
                if unchanged[target.index] >= self.max_unchanged_attempts:
                    blocked.add(target.index)
                    print(f"Célula {target.index} não respondeu; ignorando-a.")
            else:
                unchanged.pop(target.index, None)

        print(f"Limite de {self.max_clicks} cliques atingido.")
        return CollectResult(False, "limite de cliques", clicks, panel)
