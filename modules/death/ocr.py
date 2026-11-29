"""Pista por OCR: mensagem "Loot of ..." no chat."""

from __future__ import annotations

import time

import cv2
import pytesseract

from modules.death.detector_base import DeathDetectorBase


class LootMessageMixin(DeathDetectorBase):
    """Lê o log com cache e reporta falhas uma única vez."""

    def loot_message_visible(self) -> bool | None:
        """True/False por OCR; None se desativado ou indisponível."""
        if not self.ocr_enabled or self._ocr_broken:
            return None

        now = time.monotonic()
        if self._cached_ocr is not None and now - self._last_ocr < self.ocr_interval:
            return self._cached_ocr
        self._last_ocr = now

        try:
            image = self.capture.grab(self.log_region)
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            # Amplia regiões pequenas; reduz a tela inteira para não travar o loop.
            scale = 1.0 if gray.shape[1] > 1300 else 2.0
            if scale != 1.0:
                gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
            _, threshold = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            text = pytesseract.image_to_string(threshold, lang=self.ocr_language)
        except Exception as exc:  # noqa: BLE001 - OCR pode falhar de várias formas
            self._ocr_broken = True
            if self.health_check_enabled:
                print(f"OCR indisponível ({exc}); usando apenas a barra de vida.")
            else:
                print(f"OCR e barra indisponíveis ({exc}); morte não será detectada.")
            return None

        self._cached_ocr = any(pattern.search(text) for pattern in self.patterns)
        if self._cached_ocr and not self._ocr_reported:
            self._ocr_reported = True
            print("OCR encontrou mensagem 'Loot of'.")
        elif not self._cached_ocr:
            self._ocr_reported = False
        return self._cached_ocr
