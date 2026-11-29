"""Âncora do painel por OCR — desligada por padrão.

Serve como alternativa quando não há moldura confiável. Continua fora do fluxo
padrão porque a mensagem de morte no chat também contém "Loot of".
"""

from __future__ import annotations

import cv2
import numpy as np
import pytesseract

from modules.capture.capture import Point, Region
from modules.loot.detector_base import LootDetectorBase
from modules.loot.models import LootPanel


class OcrMixin(LootDetectorBase):
    """Procura o título "Loot:" e ignora o texto do chat."""

    def _ocr_anchor(self, image: np.ndarray, bounds: Region) -> Point | None:
        """Usa o texto da tela como pista para o painel."""
        if self._ocr_broken:
            return None
        try:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            data = pytesseract.image_to_data(
                gray,
                lang=self.ocr_language,
                output_type=pytesseract.Output.DICT,
            )
        except Exception as exc:  # noqa: BLE001 - OCR pode falhar de várias formas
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

    def _panel_from_ocr(self, image: np.ndarray, bounds: Region) -> LootPanel | None:
        """Calcula o painel a partir da âncora de texto."""
        anchor = self._ocr_anchor(image, bounds)
        if anchor is None:
            return None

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
        return None
