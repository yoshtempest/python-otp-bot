"""Localização do painel de loot em qualquer posição da tela."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import pytesseract

from modules.screen_capture import Point, Region, ScreenCapture


@dataclass(frozen=True)
class LootPanel:
    x: int
    y: int
    w: int
    h: int

    def region(self) -> Region:
        return (self.x, self.y, self.w, self.h)

    def contains(self, point: Point) -> bool:
        x, y = point
        return self.x <= x < self.x + self.w and self.y <= y < self.y + self.h


@dataclass(frozen=True)
class LootCell:
    index: int
    x: int
    y: int
    w: int
    h: int

    def region(self) -> Region:
        return (self.x, self.y, self.w, self.h)

    def center(self) -> Point:
        return (self.x + self.w // 2, self.y + self.h // 2)


class LootDetector:
    """Ordem: template do painel, template do X, OCR (opcional), contornos."""

    def __init__(
        self,
        capture: ScreenCapture,
        *,
        panel_templates: tuple = (),
        close_template=None,
        template_threshold: float = 0.82,
        ocr_language: str = "eng",
        log_region: Region | None = None,
        use_ocr_anchor: bool = False,
        panel_require_frame: bool = True,
        ocr_anchor_offset: tuple[int, int] = (-14, -30),
        panel_size_from_ocr: tuple[int, int] = (360, 280),
        panel_size_from_template: tuple[int, int] | None = None,
        panel_size_tolerance: float = 0.25,
        panel_min_size: tuple[int, int] = (140, 100),
        panel_max_size: tuple[int, int] = (900, 700),
        close_offset: tuple[int, int] = (330, 12),
        close_size: tuple[int, int] = (18, 18),
        grid_cols: int = 5,
        grid_rows: int = 4,
        cell_size: tuple[int, int] = (32, 32),
        cell_gap: tuple[int, int] = (2, 2),
        grid_offset: tuple[int, int] = (12, 42),
        use_contour_fallback: bool = False,
        tesseract_cmd: str | None = None,
    ) -> None:
        self.capture = capture
        self.panel_templates = tuple(panel_templates)
        self.close_template_path = close_template
        self.template_threshold = template_threshold
        self.ocr_language = ocr_language
        self.log_region = log_region
        self.use_ocr_anchor = use_ocr_anchor
        self.panel_require_frame = panel_require_frame
        self.ocr_anchor_offset = ocr_anchor_offset
        self.panel_size_from_ocr = panel_size_from_ocr
        self.panel_size_from_template = panel_size_from_template or panel_size_from_ocr
        self.panel_size_tolerance = panel_size_tolerance
        self.panel_min_size = panel_min_size
        self.panel_max_size = panel_max_size
        self.close_offset = close_offset
        self.close_size = close_size
        self.grid_cols = grid_cols
        self.grid_rows = grid_rows
        self.cell_size = cell_size
        self.cell_gap = cell_gap
        self.grid_offset = grid_offset
        self.use_contour_fallback = use_contour_fallback
        self._ocr_broken = False

        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    # ------------------------------------------------------------------ API
    def find(self, image: np.ndarray | None = None) -> LootPanel | None:
        """Procura o painel na tela inteira e devolve suas coordenadas."""
        if image is None:
            image = self.capture.grab()
        bounds = self.capture.bounds

        # 1) Template de uma parte característica do painel.
        for path in self.panel_templates:
            template = self.capture.load_template(path)
            if template is None:
                continue
            match = self.capture.find_template(image, template, self.template_threshold)
            if match is None:
                continue
            (mx, my), score = match
            pw, ph = self.panel_size_from_template
            panel = LootPanel(mx + self.ocr_anchor_offset[0], my + self.ocr_anchor_offset[1], pw, ph)
            if self._valid(panel, bounds):
                print(f"Painel por template {Path(path).name}: {panel} (score={score:.2f})")
                return panel

        # 2) Template do botão X: o painel fica a uma distância fixa dele.
        close_template = self.capture.load_template(self.close_template_path) if self.close_template_path else None
        if close_template is not None:
            match = self.capture.find_template(image, close_template, self.template_threshold)
            if match is not None:
                (cx, cy), score = match
                pw, ph = self.panel_size_from_template
                panel = LootPanel(cx - self.close_offset[0], cy - self.close_offset[1], pw, ph)
                if self._valid(panel, bounds):
                    print(f"Painel pelo botão X: {panel} (score={score:.2f})")
                    return panel

        # 3) OCR opcional: "Loot:" no título. Desligado por padrão porque a
        #    mensagem de morte no chat também contém "Loot of ...".
        if self.use_ocr_anchor:
            anchor = self._ocr_anchor(image, bounds)
            if anchor is not None:
                pw, ph = self.panel_size_from_ocr
                panel = LootPanel(
                    anchor[0] + self.ocr_anchor_offset[0],
                    anchor[1] + self.ocr_anchor_offset[1],
                    pw,
                    ph,
                )
                if self._valid(panel, bounds) and self._has_frame(image, panel):
                    print(f"Painel por OCR: {panel}")
                    return panel

        # 4) Último recurso: retângulos detectados por contornos.
        if self.use_contour_fallback:
            panel = self._by_contours(image, bounds)
            if panel is not None:
                print(f"Painel por contornos: {panel}")
                return panel

        return None

    def find_close_button(self, panel: LootPanel, image: np.ndarray | None = None) -> Point:
        """Ponto central do X. O template é casado somente dentro do painel."""
        if image is None:
            image = self.capture.grab()

        close_template = self.capture.load_template(self.close_template_path) if self.close_template_path else None
        if close_template is not None:
            # Procura apenas na região esperada, com pequena margem.
            left, top, width, height = self.capture.bounds
            x0 = max(left, panel.x + self.close_offset[0] - 30)
            y0 = max(top, panel.y + self.close_offset[1] - 30)
            x1 = min(left + width, panel.x + self.close_offset[0] + 60)
            y1 = min(top + height, panel.y + self.close_offset[1] + 60)
            if x1 > x0 and y1 > y0:
                crop = image[y0 - top : y1 - top, x0 - left : x1 - left]
                match = self.capture.find_template(crop, close_template, self.template_threshold)
                if match is not None:
                    (tx, ty), _ = match
                    return (
                        x0 + tx + close_template.shape[1] // 2,
                        y0 + ty + close_template.shape[0] // 2,
                    )

        # Fallback geométrico: X a uma distância fixa do canto do painel.
        bw, bh = self.close_size
        return (
            panel.x + self.close_offset[0] + bw // 2,
            panel.y + self.close_offset[1] + bh // 2,
        )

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

    # -------------------------------------------------------------- internos
    def _valid(self, panel: LootPanel, bounds: Region) -> bool:
        left, top, width, height = bounds
        min_w, min_h = self.panel_min_size
        max_w, max_h = self.panel_max_size
        if not (min_w <= panel.w <= max_w and min_h <= panel.h <= max_h):
            return False
        return (
            panel.x >= left
            and panel.y >= top
            and panel.x + panel.w <= left + width
            and panel.y + panel.h <= top + height
        )

    def _ocr_anchor(self, image: np.ndarray, bounds: Region) -> Point | None:
        if self._ocr_broken:
            return None
        try:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            data = pytesseract.image_to_data(
                gray,
                lang=self.ocr_language,
                output_type=pytesseract.Output.DICT,
            )
        except Exception as exc:
            self._ocr_broken = True
            print(f"OCR do painel indisponível ({exc}).")
            return None

        words = [word.strip().lower() for word in data.get("text", [])]
        for i, word in enumerate(words):
            if not word:
                continue
            title_word = word in ("loot:", "saque:")
            if word == "loot":
                following = [w for w in words[i + 1 : i + 5] if w]
                title_word = any(w.endswith(":") for w in following)
            if not title_word:
                continue

            anchor = (int(data["left"][i]), int(data["top"][i]))
            if self.log_region is not None and self._inside(anchor, self.log_region):
                continue  # mensagem de morte no chat, não o painel
            return (anchor[0] + bounds[0], anchor[1] + bounds[1])
        return None

    @staticmethod
    def _inside(point: Point, region: Region) -> bool:
        x, y = point
        rx, ry, w, h = region
        return rx <= x < rx + w and ry <= y < ry + h

    def _frame_score(self, image: np.ndarray, panel: LootPanel) -> int:
        """Quantas bordas têm uma linha reta perto da posição esperada.

        Usa uma faixa de poucos pixels porque Hough/Tesseract e a calibração
        manual nunca caem exatamente no mesmo pixel. Assim, cor e texto não
        importam; só a existência da moldura.
        """
        left, top, _, _ = self.capture.bounds
        x, y, w, h = panel.x - left, panel.y - top, panel.w, panel.h
        if x < 0 or y < 0 or y + h > image.shape[0] or x + w > image.shape[1]:
            return 0
        edges = cv2.Canny(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), 40, 120)
        rows, cols = edges.shape

        def band(lines: list[np.ndarray]) -> bool:
            best = max(
                (float(np.mean(line > 0)) for line in lines if line.size),
                default=0.0,
            )
            return best >= 0.15

        top = [edges[yy, x : x + w] for yy in range(max(0, y - 3), min(rows, y + 4))]
        bottom = [
            edges[yy, x : x + w]
            for yy in range(max(0, y + h - 4), min(rows, y + h + 3))
        ]
        left = [edges[y : y + h, xx] for xx in range(max(0, x - 3), min(cols, x + 4))]
        right = [
            edges[y : y + h, xx]
            for xx in range(max(0, x + w - 4), min(cols, x + w + 3))
        ]
        return sum(band(group) for group in (top, bottom, left, right))

    def _has_frame(self, image: np.ndarray, panel: LootPanel) -> bool:
        """Confere bordas retas: evita confundir texto do chat com janela."""
        if not self.panel_require_frame:
            return True
        return self._frame_score(image, panel) >= 3

    def _by_contours(self, image: np.ndarray, bounds: Region) -> LootPanel | None:
        """Encontra a janela pelas bordas retas, não por pixels/templates.

        Cores do fundo, texto e nome do inimigo não entram na decisão: só a
        geometria do retângulo e o tamanho calibrado do painel.
        """
        expected_w, expected_h = self.panel_size_from_template
        min_len = max(20, min(expected_w, expected_h) // 3)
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

        tol_w = max(10, int(expected_w * self.panel_size_tolerance))
        tol_h = max(10, int(expected_h * self.panel_size_tolerance))
        left, top, _, _ = bounds
        best: tuple[float, LootPanel] | None = None

        for top_line in horizontal:
            for bottom_line in horizontal:
                height = bottom_line[2] - top_line[2]
                if height <= 0 or abs(height - expected_h) > tol_h:
                    continue

                x0 = max(top_line[0], bottom_line[0])
                x1 = min(top_line[1], bottom_line[1])
                width = x1 - x0
                if width <= 0 or abs(width - expected_w) > tol_w:
                    continue

                left_ok = [
                    line for line in vertical
                    if abs(line[2] - x0) <= tol_w / 2
                    and line[0] <= top_line[2] + tol_h
                    and line[1] >= bottom_line[2] - tol_h
                ]
                right_ok = [
                    line for line in vertical
                    if abs(line[2] - x1) <= tol_w / 2
                    and line[0] <= top_line[2] + tol_h
                    and line[1] >= bottom_line[2] - tol_h
                ]
                if not left_ok or not right_ok:
                    continue

                panel = LootPanel(x0 + left, top_line[2] + top, width, height)
                if not self._valid(panel, bounds):
                    continue
                frame = self._frame_score(image, panel)
                if frame < 2:
                    continue
                # Prefere a borda cujo tamanho mais perto do calibrado.
                size_error = abs(width - expected_w) + abs(height - expected_h)
                score = 10 * frame + len(left_ok) + len(right_ok) - size_error / 10
                if best is None or score > best[0]:
                    best = (score, panel)

        if best is None:
            return None
        return best[1]
