"""Pista por barra de vida: presença, ausência e deslocamento do alvo."""

from __future__ import annotations

import cv2

from modules.death.detector_base import DeathDetectorBase
from modules.capture.capture import Point


class HealthBarMixin(DeathDetectorBase):
    """Usa a cor da barra somente perto da última posição conhecida."""

    def expected_bar_center(self) -> Point | None:
        """Onde a barra deveria estar com base na última posição conhecida."""
        position = self.tracker.last_enemy_position
        if position is None:
            return None
        dx, dy, w, h = self.bar_search_offset
        return (position[0] + dx + w // 2, position[1] + dy + h // 2)

    def _bar_region(self) -> tuple[int, int, int, int] | None:
        """Recorte da barra, já limitado às bordas da tela."""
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
        return (x, y, w, h)

    def target_bar_visible(self) -> bool | None:
        """True se houver pixels de barra perto da posição do alvo."""
        if not self.health_check_enabled or not self.bar_color_ranges:
            return None
        region = self._bar_region()
        if region is None:
            return None

        image = self.capture.grab(region)
        count = self.capture.count_color_pixels(image, self.bar_color_ranges)
        return count >= self.bar_min_pixels

    def bar_position(self) -> Point | None:
        """Centro real da barra, para corrigir o movimento do inimigo."""
        if not self.bar_color_ranges:
            return None
        region = self._bar_region()
        if region is None:
            return None

        x, y, w, h = region
        crop = self.capture.grab(region)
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
