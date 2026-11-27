"""Localização por templates — modo legado, opcional.

No modo genérico estes métodos não são chamados: os templates ficam vazios no
``config.py``. Foram isolados aqui para não misturar pixel fixo com geometria.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from modules.loot.detector_base import LootDetectorBase
from modules.loot.models import LootPanel
from modules.capture.capture import Point, Region


class TemplateMixin(LootDetectorBase):
    """Casamento de imagens salvas em ``assets/``."""

    def _panel_from_template(
        self, image: np.ndarray, bounds: Region
    ) -> LootPanel | None:
        for path in self.panel_templates:
            template = self.capture.load_template(path)
            if template is None:
                continue
            match = self.capture.find_template(image, template, self.template_threshold)
            if match is None:
                continue
            (mx, my), score = match
            pw, ph = self.panel_size_from_template
            panel = LootPanel(
                mx + self.ocr_anchor_offset[0],
                my + self.ocr_anchor_offset[1],
                pw,
                ph,
            )
            if self._valid(panel, bounds):
                print(f"Painel por template {Path(path).name}: {panel} (score={score:.2f})")
                return panel
        return None

    def _panel_from_close_template(
        self, image: np.ndarray, bounds: Region
    ) -> LootPanel | None:
        close_template = (
            self.capture.load_template(self.close_template_path)
            if self.close_template_path
            else None
        )
        if close_template is None:
            return None

        match = self.capture.find_template(image, close_template, self.template_threshold)
        if match is None:
            return None

        (cx, cy), score = match
        pw, ph = self.panel_size_from_template
        panel = LootPanel(
            cx - self.close_offset[0],
            cy - self.close_offset[1],
            pw,
            ph,
        )
        if self._valid(panel, bounds):
            print(f"Painel pelo botão X: {panel} (score={score:.2f})")
            return panel
        return None

    def _close_button_from_template(
        self, panel: LootPanel, image: np.ndarray
    ) -> Point | None:
        close_template = (
            self.capture.load_template(self.close_template_path)
            if self.close_template_path
            else None
        )
        if close_template is None:
            return None

        # Procura apenas perto do canto esperado, nunca na tela inteira.
        left, top, width, height = self.capture.bounds
        x0 = max(left, panel.x + self.close_offset[0] - 30)
        y0 = max(top, panel.y + self.close_offset[1] - 30)
        x1 = min(left + width, panel.x + self.close_offset[0] + 60)
        y1 = min(top + height, panel.y + self.close_offset[1] + 60)
        if x1 <= x0 or y1 <= y0:
            return None

        crop = image[y0 - top : y1 - top, x0 - left : x1 - left]
        match = self.capture.find_template(crop, close_template, self.template_threshold)
        if match is None:
            return None

        (tx, ty), _ = match
        return (
            x0 + tx + close_template.shape[1] // 2,
            y0 + ty + close_template.shape[0] // 2,
        )
