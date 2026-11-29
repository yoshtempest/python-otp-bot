"""Geometria do painel e da grade — base do modo genérico.

Não usa cor, texto nem imagem fixa: apenas retângulos, bordas retas e medidas
calibradas. É por isso que fundo, nomes e posição podem mudar.
"""

from __future__ import annotations

import cv2
import numpy as np

from modules.capture.capture import Point, Region
from modules.loot.detector_base import LootDetectorBase
from modules.loot.models import LootCell, LootPanel


class GeometryMixin(LootDetectorBase):
    """Valida moldura, localiza o painel por Hough e monta a grade."""

    def _valid(self, panel: LootPanel, bounds: Region) -> bool:
        """Valida o tamanho e a posição do painel encontrado."""
        left, top, width, height = bounds
        min_w, min_h = self.panel_min_size
        max_w, max_h = self.panel_max_size
        max_h = min(max_h, self.panel_max_height)
        if not (min_w <= panel.w <= max_w and min_h <= panel.h <= max_h):
            return False
        # Janela alta (chat, mapa, lista) não é painel de loot.
        if panel.h > panel.w * self.panel_max_aspect:
            return False
        return (
            panel.x >= left
            and panel.y >= top
            and panel.x + panel.w <= left + width
            and panel.y + panel.h <= top + height
        )

    def _frame_score(self, image: np.ndarray, panel: LootPanel) -> int:
        """Quantas bordas têm linha reta perto da posição esperada.

        Usa uma faixa de poucos pixels porque a calibração manual e o Hough
        nunca caem exatamente no mesmo pixel.
        """
        left, top, _, _ = self.capture.bounds
        x, y, w, h = panel.x - left, panel.y - top, panel.w, panel.h
        if x < 0 or y < 0 or y + h > image.shape[0] or x + w > image.shape[1]:
            return 0
        edges = cv2.Canny(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), 40, 120)
        rows, cols = edges.shape

        def band(lines: list[np.ndarray]) -> bool:
            """Conta pixels de borda em uma faixa do recorte."""
            best = max(
                (float(np.mean(line > 0)) for line in lines if line.size),
                default=0.0,
            )
            return best >= 0.15

        top_lines = [edges[yy, x : x + w] for yy in range(max(0, y - 3), min(rows, y + 4))]
        bottom_lines = [
            edges[yy, x : x + w]
            for yy in range(max(0, y + h - 4), min(rows, y + h + 3))
        ]
        left_lines = [
            edges[y : y + h, xx] for xx in range(max(0, x - 3), min(cols, x + 4))
        ]
        right_lines = [
            edges[y : y + h, xx]
            for xx in range(max(0, x + w - 4), min(cols, x + w + 3))
        ]
        return sum(
            band(group)
            for group in (top_lines, bottom_lines, left_lines, right_lines)
        )

    def _has_frame(self, image: np.ndarray, panel: LootPanel) -> bool:
        """Confere bordas retas: evita confundir texto do chat com janela."""
        if not self.panel_require_frame:
            return True
        return self._frame_score(image, panel) >= self.panel_min_frame_score

    def _by_contours(self, image: np.ndarray, bounds: Region) -> LootPanel | None:
        """Encontra a janela pelas bordas retas do retângulo calibrado."""
        expected_w, expected_h = self.panel_size_from_template
        min_w, min_h = self.panel_min_size
        max_w, max_h = self.panel_max_size
        min_len = max(20, min(expected_w, min_h) // 3)
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 40, 120)
        edges = cv2.dilate(edges, np.ones((2, 2), np.uint8), iterations=1)
        segments = cv2.HoughLinesP(
            edges,
            1,
            np.pi / 180,
            threshold=35,
            minLineLength=min_len,
            maxLineGap=10,
        )
        if segments is None:
            return None

        horizontal: list[tuple[int, int, int, int]] = []
        vertical: list[tuple[int, int, int, int]] = []
        for x1, y1, x2, y2 in np.asarray(segments).reshape(-1, 4):
            x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
            length = max(abs(x2 - x1), abs(y2 - y1))
            if abs(y2 - y1) <= 3:
                horizontal.append((min(x1, x2), max(x1, x2), (y1 + y2) // 2, length))
            elif abs(x2 - x1) <= 3:
                vertical.append((min(y1, y2), max(y1, y2), (x1 + x2) // 2, length))

        tol_w = max(20, int(expected_w * self.panel_size_tolerance))
        left, top, _, _ = bounds
        best: tuple[float, LootPanel] | None = None

        for top_line in horizontal:
            for bottom_line in horizontal:
                height = bottom_line[2] - top_line[2]
                if not (min_h <= height <= max_h):
                    continue

                x0 = max(top_line[0], bottom_line[0])
                x1 = min(top_line[1], bottom_line[1])
                width = x1 - x0
                if not (min_w <= width <= max_w):
                    continue

                margin_y = max(10, height // 6)
                left_ok = [
                    line for line in vertical
                    if abs(line[2] - x0) <= tol_w / 2
                    and line[0] <= top_line[2] + margin_y
                    and line[1] >= bottom_line[2] - margin_y
                ]
                right_ok = [
                    line for line in vertical
                    if abs(line[2] - x1) <= tol_w / 2
                    and line[0] <= top_line[2] + margin_y
                    and line[1] >= bottom_line[2] - margin_y
                ]
                if not left_ok or not right_ok:
                    continue

                panel = LootPanel(x0 + left, top_line[2] + top, width, height)
                if not self._valid(panel, bounds):
                    continue
                frame = self._frame_score(image, panel)
                if frame < 2:
                    continue
                size_error = abs(width - expected_w) + abs(height - expected_h)
                score = 10 * frame + len(left_ok) + len(right_ok) - size_error / 10
                if best is None or score > best[0]:
                    best = (score, panel)

        return None if best is None else best[1]

    def cell_rects(self, panel: LootPanel) -> list[LootCell]:
        """Células da grade, na ordem em que os itens se reorganizam."""
        cells: list[LootCell] = []
        cw, ch = self.cell_size
        gx, gy = self.cell_gap
        ox, oy = self.grid_offset
        for row in range(self.grid_rows):
            for col in range(self.grid_cols):
                x = panel.x + ox + col * (cw + gx)
                y = panel.y + oy + row * (ch + gy)
                if x + cw > panel.x + panel.w or y + ch > panel.y + panel.h:
                    continue
                cells.append(LootCell(row * self.grid_cols + col, x, y, cw, ch))
        return cells

    def _close_button_fallback(self, panel: LootPanel) -> Point:
        """X por deslocamento fixo, sem depender de imagem do botão."""
        bw, bh = self.close_size
        return (
            panel.x + self.close_offset[0] + bw // 2,
            panel.y + self.close_offset[1] + bh // 2,
        )
