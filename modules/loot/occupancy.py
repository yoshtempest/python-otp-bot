"""Detecção de células ocupadas — comparação relativa, sem ícone fixo."""

from __future__ import annotations

import cv2
import numpy as np

from modules.loot.collector_base import LootCollectorBase
from modules.loot.models import LootCell


class OccupancyMixin(LootCollectorBase):
    """Mede o conteúdo das células da grade atual."""

    def _occupied_cells(
        self, screenshot: np.ndarray, cells: list[LootCell]
    ) -> list[LootCell]:
        """Sem template, compara as células entre si, não com uma imagem fixa."""
        if self.empty_template is not None:
            return [
                cell for cell in cells if self._is_occupied(screenshot, cell)
            ]
        if not cells:
            return []

        scored = [(cell, self._cell_score(screenshot, cell)) for cell in cells]
        scores = [score for _, score in scored]
        spread = max(scores) - min(scores)
        if spread < self.relative_min_gap:
            # Todas parecem iguais: usa o limite absoluto (vazias ou cheias).
            return [cell for cell in cells if self._is_occupied(screenshot, cell)]

        cutoff = min(scores) + self.relative_fraction * spread
        return [cell for cell, score in scored if score >= cutoff]

    def _cell_score(self, screenshot: np.ndarray, cell: LootCell) -> float:
        """Medida genérica de 'quanto conteúdo' há na célula (0 a ~1)."""
        image = self._cell_image(screenshot, cell)
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        margin = 2
        inner = gray[margin : gray.shape[0] - margin, margin : gray.shape[1] - margin]
        if inner.size == 0:
            return 0.0
        edges = self.capture.edge_fraction(inner)
        variance = min(1.0, float(np.var(inner)) / 4000.0)
        return edges + variance

    def _is_occupied(self, screenshot: np.ndarray, cell: LootCell) -> bool:
        """Indica se a célula contém um item."""
        image = self._cell_image(screenshot, cell)

        if self.empty_template is not None:
            template = cv2.resize(
                self.empty_template,
                (image.shape[1], image.shape[0]),
                interpolation=cv2.INTER_AREA,
            )
            return self.capture.similarity(image, template) < self.empty_threshold

        # Sem template: bordas + variação de cor dentro da célula.
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        margin = 2
        inner = gray[margin : gray.shape[0] - margin, margin : gray.shape[1] - margin]
        if inner.size == 0:
            return False
        edges = self.capture.edge_fraction(inner)
        variance = float(np.var(inner))
        return edges >= self.edge_threshold or variance >= self.variance_threshold

    def _cell_image(self, screenshot: np.ndarray, cell: LootCell) -> np.ndarray:
        """Recorta a imagem de uma célula da grade."""
        # ``grab()`` devolve a imagem recortada ao bounds; as células vêm em
        # coordenadas globais. Converter evita erro em desktop virtual.
        left, top, _, _ = self.capture.bounds
        x = max(0, cell.x - left)
        y = max(0, cell.y - top)
        return screenshot[y : y + cell.h, x : x + cell.w]
