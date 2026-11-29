"""Localização por imagens salvas em ``assets/``.

Nada aqui usa X/Y fixo: os exemplos são procurados na tela inteira e todas as
posições são relativas ao painel encontrado. É o modo principal quando os
arquivos de exemplo existem.
"""

from __future__ import annotations

from itertools import pairwise
from pathlib import Path

import cv2
import numpy as np

from modules.capture.capture import Point, Region
from modules.loot.detector_base import LootDetectorBase
from modules.loot.models import LootPanel


class TemplateMixin(LootDetectorBase):
    """Casamento de imagens e reconstrução da grade a partir das células."""

    def _top_left(self, match: Point, template: np.ndarray, bounds: Region) -> Point:
        """Converte o centro devolvido por ``find_templates`` para canto e tela."""
        left, top, _, _ = bounds
        return (
            int(match[0] + left - template.shape[1] // 2),
            int(match[1] + top - template.shape[0] // 2),
        )

    def _panel_height(self, image: np.ndarray, panel: LootPanel) -> int:
        """Encontra a borda inferior pela imagem; não confia na altura salva."""
        left, top, _, _ = self.capture.bounds
        x, y = panel.x - left, panel.y - top
        if x < 0 or y < 0 or y >= image.shape[0] or x >= image.shape[1]:
            return panel.h

        edges = cv2.Canny(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), 40, 120)
        x0, x1 = max(0, x), min(image.shape[1], x + panel.w)
        min_y = min(image.shape[0], y + max(20, panel.w // 5))
        max_height = min(self.panel_max_size[1], self.panel_max_height)
        max_y = min(image.shape[0], y + max_height)
        for yy in range(max_y - 1, min_y, -1):
            row = edges[yy, x0:x1]
            if row.size == 0 or np.count_nonzero(row) / row.size < 0.30:
                continue
            y0, y1 = max(0, yy - 4), min(image.shape[0], yy + 5)
            if np.count_nonzero(edges[y0:y1, max(0, x - 3) : x0 + 3]) == 0:
                continue
            if np.count_nonzero(edges[y0:y1, x1 - 3 : min(image.shape[1], x1 + 3)]) == 0:
                continue
            return yy - y + 1
        return panel.h

    def _panel_from_template(
        self, image: np.ndarray, bounds: Region
    ) -> LootPanel | None:
        """Localiza o painel usando o exemplo do topo."""
        for path in self.panel_templates:
            template = self.capture.load_template(path)
            if template is None:
                continue
            matches = self.capture.find_templates(
                image, template, self.template_threshold
            )
            if not matches:
                continue
            for match, score in matches:
                mx, my = self._top_left(match, template, bounds)
                pw, ph = self.panel_size_from_template
                panel = LootPanel(
                    mx + self.ocr_anchor_offset[0],
                    my + self.ocr_anchor_offset[1],
                    max(pw, template.shape[1]),
                    ph,
                )
                panel = LootPanel(
                    panel.x, panel.y, panel.w, self._panel_height(image, panel)
                )
                if not self._valid(panel, bounds) or not self._has_frame(image, panel):
                    continue
                self._log_panel(f"template {Path(path).name}", panel, score)
                return panel
        return None

    def _panel_from_close_template(
        self, image: np.ndarray, bounds: Region
    ) -> LootPanel | None:
        """Tenta localizar o painel a partir do botão X."""
        template = (
            self.capture.load_template(self.close_template_path)
            if self.close_template_path
            else None
        )
        if template is None:
            return None

        matches = self.capture.find_templates(image, template, self.template_threshold)
        if not matches:
            return None

        pw, ph = self.panel_size_from_template
        ox, oy = self.close_offset
        # Um offset maior que o próprio painel não pode estar certo. Isso
        # acontecia quando o X e o painel eram medidos em posições diferentes.
        if not (0 <= ox <= pw and 0 <= oy <= max(4, ph // 2)):
            return None
        for match, score in matches:
            cx, cy = self._top_left(match, template, bounds)
            panel = LootPanel(cx - ox, cy - oy, pw, ph)
            panel = LootPanel(panel.x, panel.y, panel.w, self._panel_height(image, panel))
            if not self._valid(panel, bounds) or not self._has_frame(image, panel):
                continue
            self._log_panel("botão X", panel, score)
            return panel
        return None

    def _close_button_from_template(
        self, panel: LootPanel, image: np.ndarray
    ) -> Point | None:
        """Localiza o X pelo exemplo de imagem."""
        template = (
            self.capture.load_template(self.close_template_path)
            if self.close_template_path
            else None
        )
        if template is None:
            return None

        matches = self.capture.find_templates(image, template, self.template_threshold)
        if not matches:
            return None

        # O X é procurado na tela inteira; só é aceito se estiver no painel.
        for point, _ in matches:
            absolute = self._top_left(point, template, self.capture.bounds)
            center = (
                absolute[0] + template.shape[1] // 2,
                absolute[1] + template.shape[0] // 2,
            )
            if panel.contains(center):
                return center
        return None

    def _sync_grid_from_template(self, image: np.ndarray, panel: LootPanel) -> None:
        """Mede a grade pelos exemplos de célula vazia encontrados no painel."""
        if not self.empty_template_path:
            return
        template = self.capture.load_template(self.empty_template_path)
        if template is None:
            return

        cw, ch = template.shape[1], template.shape[0]
        # Mesmo sem células vazias visíveis, o tamanho do exemplo é mais
        # confiável que o valor fixo do config.py.
        self.cell_size = (cw, ch)

        matches = self.capture.find_templates(image, template, self.template_threshold)
        if not matches:
            return

        centers: list[Point] = []
        for match, _ in matches:
            point = self._top_left(match, template, self.capture.bounds)
            center = (point[0] + cw // 2, point[1] + ch // 2)
            if panel.contains(center):
                centers.append(center)
        if not centers:
            return

        step_x = cw + max(1, self.cell_gap[0])
        step_y = ch + max(1, self.cell_gap[1])
        xs = sorted({point[0] for point in centers})
        ys = sorted({point[1] for point in centers})
        if len(xs) > 1:
            gaps = [b - a for a, b in pairwise(xs) if b > a]
            if gaps:
                step_x = min(gaps)
        if len(ys) > 1:
            gaps = [b - a for a, b in pairwise(ys) if b > a]
            if gaps:
                step_y = min(gaps)
        step_x, step_y = max(cw, step_x), max(ch, step_y)

        best: tuple[int, int, int] | None = None
        for x, y in centers:
            for row in range(self.grid_rows):
                for col in range(self.grid_cols):
                    ox = x - cw // 2 - col * step_x
                    oy = y - ch // 2 - row * step_y
                    if not (panel.x - 4 <= ox <= panel.x + panel.w):
                        continue
                    if not (panel.y - 4 <= oy <= panel.y + panel.h):
                        continue
                    aligned = sum(
                        1
                        for px, py in centers
                        if min(abs(px - (ox + c * step_x + cw // 2)) for c in range(self.grid_cols)) <= 4
                        and min(abs(py - (oy + r * step_y + ch // 2)) for r in range(self.grid_rows)) <= 4
                    )
                    if best is None or aligned > best[0]:
                        best = (aligned, ox, oy)

        if best is not None:
            self.grid_offset = (best[1] - panel.x, best[2] - panel.y)
            self.cell_size = (cw, ch)
            self.cell_gap = (step_x - cw, step_y - ch)
