"""Imagens de diagnóstico da grade (ativadas por ``save_debug``)."""

from __future__ import annotations

import cv2
import numpy as np

from modules.loot.collector_base import LootCollectorBase
from modules.loot.models import LootCell, LootPanel


class DebugMixin(LootCollectorBase):
    """Desenha o painel e as células ocupadas antes de cada clique."""

    def _save_debug(
        self,
        screenshot: np.ndarray,
        panel: LootPanel,
        cells: list[LootCell],
        occupied: list[LootCell],
        step: int,
    ) -> None:
        """Salva imagem de depuração da célula ou da tela."""
        if not self.save_debug:
            return
        output = screenshot.copy()
        left, top, _, _ = self.capture.bounds
        px, py_ = panel.x - left, panel.y - top
        cv2.rectangle(output, (px, py_), (px + panel.w, py_ + panel.h), (255, 0, 0), 1)
        for cell in cells:
            color = (0, 0, 255) if cell in occupied else (0, 255, 0)
            cx, cy = cell.x - left, cell.y - top
            cv2.rectangle(output, (cx, cy), (cx + cell.w, cy + cell.h), color, 1)
        self.capture.save_debug(output, self.debug_dir, f"loot_{step:02d}")
