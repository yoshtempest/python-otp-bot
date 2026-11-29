"""Localização do painel de loot — composição fina das estratégias.

A ordem é: templates opcionais → OCR opcional → geometria (padrão). Cada
estratégia mora em seu próprio arquivo; aqui só há orquestração e configuração.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytesseract

from modules.capture.capture import Point, Region, ScreenCapture
from modules.loot.detector_base import LootDetectorBase
from modules.loot.geometry import GeometryMixin
from modules.loot.models import LootCell, LootPanel
from modules.loot.ocr import OcrMixin
from modules.loot.templates import TemplateMixin

__all__ = ["LootCell", "LootDetector", "LootPanel"]


class LootDetector(
    TemplateMixin,
    OcrMixin,
    GeometryMixin,
    LootDetectorBase,
):
    """Monta as estratégias e decide qual encontrou o painel primeiro."""

    def __init__(
        self,
        capture: ScreenCapture,
        *,
        panel_templates: tuple[str | Path, ...] = (),
        close_template: str | Path | None = None,
        empty_template: str | Path | None = None,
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
        panel_max_height: int = 400,
        panel_max_aspect: float = 2.0,
        panel_min_frame_score: int = 4,
        use_close_panel_anchor: bool = False,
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
        """Guarda exemplos, limites e configuração da grade."""
        self.capture = capture
        self.panel_templates = tuple(panel_templates)
        self.close_template_path = close_template
        self.empty_template_path = empty_template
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
        self.panel_max_height = panel_max_height
        self.panel_max_aspect = panel_max_aspect
        self.panel_min_frame_score = panel_min_frame_score
        self.use_close_panel_anchor = use_close_panel_anchor
        self._last_panel_log = None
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

        panel = self._panel_from_template(image, bounds)
        if panel is not None:
            self._sync_grid_from_template(image, panel)
            return panel

        if self.use_close_panel_anchor:
            panel = self._panel_from_close_template(image, bounds)
            if panel is not None:
                self._sync_grid_from_template(image, panel)
                return panel

        # OCR é opcional: o chat também contém "Loot of ...".
        if self.use_ocr_anchor:
            panel = self._panel_from_ocr(image, bounds)
            if panel is not None:
                self._sync_grid_from_template(image, panel)
                return panel

        # Caminho padrão: bordas retas + tamanho calibrado.
        if self.use_contour_fallback:
            panel = self._by_contours(image, bounds)
            if panel is not None:
                self._sync_grid_from_template(image, panel)
                self._log_panel("contornos", panel)
                return panel

        return None

    def _log_panel(
        self, origin: str, panel: LootPanel, score: float | None = None
    ) -> None:
        """Evita dezenas de linhas iguais enquanto o painel não muda."""
        key = str(panel)
        if key == self._last_panel_log:
            return
        self._last_panel_log = key
        suffix = f" (score={score:.2f})" if score is not None else ""
        print(f"Painel por {origin}: {panel}{suffix}")

    def find_close_button(
        self, panel: LootPanel, image: np.ndarray | None = None
    ) -> Point:
        """Ponto central do X: template opcional ou offset geométrico."""
        if image is None:
            image = self.capture.grab()

        point = self._close_button_from_template(panel, image)
        if point is not None:
            return point
        return self._close_button_fallback(panel)
