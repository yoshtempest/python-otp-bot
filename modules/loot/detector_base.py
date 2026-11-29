"""Contrato compartilhado pelos mixins do detector de loot.

Declara apenas atributos e assinaturas. Cada estratégia (templates, OCR e
geometria) implementa sua parte sem importar as outras.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from modules.capture.capture import Point, Region, ScreenCapture
from modules.loot.models import LootCell, LootPanel


class LootDetectorBase:
    """Atributos e métodos usados por todas as partes do detector."""

    capture: ScreenCapture

    panel_templates: tuple[str | Path, ...]
    close_template_path: Path | str | None
    empty_template_path: Path | str | None
    template_threshold: float

    ocr_language: str
    log_region: Region | None
    use_ocr_anchor: bool
    _ocr_broken: bool

    panel_require_frame: bool
    ocr_anchor_offset: tuple[int, int]
    panel_size_from_ocr: tuple[int, int]
    panel_size_from_template: tuple[int, int]
    panel_size_tolerance: float
    panel_min_size: tuple[int, int]
    panel_max_size: tuple[int, int]
    panel_max_height: int
    panel_max_aspect: float
    panel_min_frame_score: int
    use_close_panel_anchor: bool

    close_offset: tuple[int, int]
    close_size: tuple[int, int]

    grid_cols: int
    grid_rows: int
    cell_size: tuple[int, int]
    cell_gap: tuple[int, int]
    grid_offset: tuple[int, int]

    use_contour_fallback: bool
    _last_panel_log: str | None

    # ------------------------------------------------------------- API pública
    def find(self, image: np.ndarray | None = None) -> LootPanel | None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def find_close_button(self, panel: LootPanel, image: np.ndarray | None = None) -> Point:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def cell_rects(self, panel: LootPanel) -> list[LootCell]:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    # ------------------------------------------------------------ templates
    def _panel_from_template(self, image: np.ndarray, bounds: Region) -> LootPanel | None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def _panel_from_close_template(
        self, image: np.ndarray, bounds: Region
    ) -> LootPanel | None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def _close_button_from_template(
        self, panel: LootPanel, image: np.ndarray
    ) -> Point | None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def _sync_grid_from_template(self, image: np.ndarray, panel: LootPanel) -> None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    # ------------------------------------------------------------------ OCR
    def _ocr_anchor(self, image: np.ndarray, bounds: Region) -> Point | None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def _panel_from_ocr(self, image: np.ndarray, bounds: Region) -> LootPanel | None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    # ------------------------------------------------------------- geometria
    def _valid(self, panel: LootPanel, bounds: Region) -> bool:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def _has_frame(self, image: np.ndarray, panel: LootPanel) -> bool:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def _frame_score(self, image: np.ndarray, panel: LootPanel) -> int:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def _by_contours(self, image: np.ndarray, bounds: Region) -> LootPanel | None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def _close_button_fallback(self, panel: LootPanel) -> Point:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def _log_panel(self, origin: str, panel: LootPanel, score: float | None = None) -> None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    @staticmethod
    def _inside(point: Point, region: Region) -> bool:
        """Utilitário comum: ponto dentro de região em coordenadas locais."""
        x, y = point
        rx, ry, w, h = region
        return rx <= x < rx + w and ry <= y < ry + h
