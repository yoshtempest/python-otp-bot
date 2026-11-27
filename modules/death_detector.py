"""Detecção da morte do inimigo selecionado.

Combina duas pistas: mensagem "Loot of ..." no log e desaparecimento da
barra de vida perto da última posição conhecida do alvo.
"""

from __future__ import annotations

import re
import time

import cv2
import pytesseract

from modules.mouse_tracker import MouseTracker
from modules.screen_capture import Point, Region, ScreenCapture


class DeathDetector:
    def __init__(
        self,
        capture: ScreenCapture,
        tracker: MouseTracker,
        *,
        ocr_enabled: bool = True,
        ocr_language: str = "eng",
        tesseract_cmd: str | None = None,
        log_region: Region | None = None,
        loot_patterns: tuple[str, ...] = (r"\bLoot\s+(?:of|de)\b",),
        health_check_enabled: bool = True,
        bar_search_offset: tuple[int, int, int, int] = (-45, -65, 90, 55),
        bar_color_ranges: tuple = (),
        bar_min_pixels: int = 25,
        require_armed: bool = True,
        confirmations: int = 2,
        check_interval: float = 0.15,
        require_both: bool = True,
        ocr_interval: float = 0.6,
        verbose: bool = False,
    ) -> None:
        self.capture = capture
        self.tracker = tracker
        self.ocr_enabled = ocr_enabled
        self.ocr_language = ocr_language
        self.log_region = log_region
        self.patterns = tuple(re.compile(pattern, re.IGNORECASE) for pattern in loot_patterns)
        self.health_check_enabled = health_check_enabled
        self.bar_search_offset = bar_search_offset
        self.bar_color_ranges = bar_color_ranges
        self.bar_min_pixels = bar_min_pixels
        self.require_armed = require_armed
        self.confirmations = max(1, confirmations)
        self.check_interval = check_interval
        self.require_both = require_both
        self.ocr_interval = ocr_interval
        self.verbose = verbose

        self._ocr_reported = False
        self.armed = not require_armed
        self._hits = 0
        self._last_check = 0.0
        self._cached_ocr: bool | None = None
        self._last_ocr = 0.0
        self._ocr_broken = False

        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    # ------------------------------------------------------------------ API
    def arm(self) -> None:
        """Chamado quando um novo inimigo é confirmado na tela."""
        self.armed = True
        self._hits = 0

    def disarm(self) -> None:
        """Evita que a mesma mensagem dispare a coleta uma segunda vez."""
        self.armed = not self.require_armed
        self._hits = 0

    def check(self) -> bool:
        """Retorna True após N checagens consecutivas indicando morte."""
        now = time.monotonic()
        if now - self._last_check < self.check_interval:
            return False
        self._last_check = now

        if self.require_armed and not self.armed:
            self._hits = 0
            return False
        if self.tracker.last_enemy_position is None:
            self._hits = 0
            return False

        ocr = self.loot_message_visible()
        bar = self.target_bar_visible()

        # None = informação indisponível; nesse caso a outra pista decide.
        if ocr is None:
            dead = bar is False
        elif bar is None:
            dead = ocr is True
        elif self.require_both:
            dead = ocr is True and bar is False
        else:
            dead = ocr is True or bar is False

        if self.verbose:
            print(f"[morte] OCR={ocr}, barra={bar}, morto={dead}, acertos={self._hits}")
        self._hits = self._hits + 1 if dead else 0
        if self._hits >= self.confirmations:
            self._hits = 0
            return True
        return False

    # ------------------------------------------------------ rastreamento da barra
    def expected_bar_center(self) -> Point | None:
        """Onde a barra deveria estar com base na última posição conhecida."""
        position = self.tracker.last_enemy_position
        if position is None:
            return None
        dx, dy, w, h = self.bar_search_offset
        return (position[0] + dx + w // 2, position[1] + dy + h // 2)

    def bar_position(self) -> Point | None:
        """Centro real da barra perto do alvo, para corrigir a posição dele."""
        if not self.bar_color_ranges:
            return None
        position = self.tracker.last_enemy_position
        if position is None:
            return None

        dx, dy, w, h = self.bar_search_offset
        width, height = self.capture.size
        x = min(max(0, position[0] + dx), width - 1)
        y = min(max(0, position[1] + dy), height - 1)
        w = min(w, width - x)
        h = min(h, height - y)
        if w <= 0 or h <= 0:
            return None

        crop = self.capture.grab((x, y, w, h))
        mask = self.capture.color_mask(crop, self.bar_color_ranges)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return None

        contour = max(contours, key=cv2.contourArea)
        if cv2.contourArea(contour) < max(4.0, self.bar_min_pixels / 2):
            return None

        bx, by, bw, bh = cv2.boundingRect(contour)
        if bw < max(4, w // 3) or bh < max(3, h // 3):
            return None
        if bw > w * 2 or bh > h * 2:
            return None

        return (x + bx + bw // 2, y + by + bh // 2)

    # -------------------------------------------------------------- checagens
    def loot_message_visible(self) -> bool | None:
        """True/False por OCR; None se o OCR estiver desativado ou falhar."""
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
        except Exception as exc:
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

    def target_bar_visible(self) -> bool | None:
        """True se houver pixels de barra perto da posição do alvo."""
        if not self.health_check_enabled or not self.bar_color_ranges:
            return None
        position = self.tracker.last_enemy_position
        if position is None:
            return None

        dx, dy, w, h = self.bar_search_offset
        width, height = self.capture.size
        x = min(max(0, position[0] + dx), width - 1)
        y = min(max(0, position[1] + dy), height - 1)
        w = min(w, width - x)
        h = min(h, height - y)
        if w <= 0 or h <= 0:
            return None

        image = self.capture.grab((x, y, w, h))
        count = self.capture.count_color_pixels(image, self.bar_color_ranges)
        return count >= self.bar_min_pixels
