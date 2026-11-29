"""Pista por barra de vida: presença, ausência e deslocamento do alvo.

A imagem salva em ``assets/target_bar.png`` é a fonte principal. Sem ela, a cor
só é usada perto da última posição confirmada — nunca na tela inteira.
"""

from __future__ import annotations

import time

import cv2
import numpy as np

from modules.capture.capture import Point
from modules.death.detector_base import DeathDetectorBase

_CACHE_SECONDS = 0.05


class HealthBarMixin(DeathDetectorBase):
    """Usa a barra como pista local, sem ancorar a janela em X/Y fixo."""

    def expected_bar_center(self) -> Point | None:
        """Onde a barra deveria estar com base na última posição conhecida."""
        region = self._bar_region()
        if region is None:
            return None
        x, y, w, h = region
        return (x + w // 2, y + h // 2)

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

    def _load_bar_template(self) -> np.ndarray | None:
        """Carrega o exemplo uma vez; troca o arquivo sem precisar reiniciar."""
        if not self.bar_template_path:
            return None
        key = str(self.bar_template_path)
        if getattr(self, "_bar_template_path", None) == key:
            return getattr(self, "_bar_template", None)
        template = self.capture.load_template(key)
        self._bar_template_path = key
        self._bar_template = template
        return template

    def bar_uses_image(self) -> bool:
        """True quando há um exemplo de barra para guiar o rastreamento."""
        return self._load_bar_template() is not None

    def _bar_from_template(
        self, image: np.ndarray | None = None, expected: Point | None = None
    ) -> Point | None:
        """Caso o exemplo da barra perto do alvo; não aceita barra distante."""
        template = self._load_bar_template()
        if template is None:
            return None
        if expected is None:
            expected = self.expected_bar_center()
        if expected is None:
            return None

        if image is None:
            image = self.capture.grab()
        matches = self.capture.find_templates(
            image, template, self.bar_template_threshold
        )
        if not matches:
            return None

        left, top, _, _ = self.capture.bounds
        best: Point | None = None
        best_distance = float("inf")
        for point, _score in matches:
            absolute = (point[0] + left, point[1] + top)
            distance = (
                (absolute[0] - expected[0]) ** 2
                + (absolute[1] - expected[1]) ** 2
            ) ** 0.5
            if distance < best_distance:
                best = absolute
                best_distance = distance

        if best_distance > self.bar_match_max_distance:
            return None
        return best

    def _color_bar_position(
        self, crop: np.ndarray, region: tuple[int, int, int, int]
    ) -> Point | None:
        """Último recurso: mancha horizontal dentro do recorte local."""
        x, y, w, h = region
        mask = self.capture.color_mask(crop, self.bar_color_ranges)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return None

        contour = max(contours, key=cv2.contourArea)
        if cv2.contourArea(contour) < max(4.0, self.bar_min_pixels / 2):
            return None

        bx, by, bw, bh = cv2.boundingRect(contour)
        # Uma barra é uma faixa horizontal larga e baixa. Blocos de chat e
        # retângulos altos não podem puxar a posição do inimigo.
        min_width = max(8, w // 3)
        max_height = max(8, h // 3)
        if bw < min_width or bh > max_height or bw < 2 * bh:
            return None
        if bw > w * 2 or bh > h * 2:
            return None

        return (x + bx + bw // 2, y + by + bh // 2)

    def _observe_bar(self) -> tuple[bool | None, Point | None]:
        """Uma única observação por tick, compartilhada por todas as pistas."""
        # Vários trechos perguntam pela barra no mesmo instante; o cache evita
        # repetir a captura e a busca da imagem várias vezes por ciclo.
        now = time.monotonic()
        cached = getattr(self, "_bar_cache", None)
        if cached is not None and now - cached[0] <= _CACHE_SECONDS:
            return cached[1], cached[2]

        visible: bool | None = None
        position: Point | None = None
        template = self._load_bar_template()
        expected = self.expected_bar_center()

        if template is not None and expected is not None:
            position = self._bar_from_template(expected=expected)
            visible = position is not None
        elif self.health_check_enabled and self.bar_color_ranges:
            region = self._bar_region()
            if region is not None:
                crop = self.capture.grab(region)
                count = self.capture.count_color_pixels(crop, self.bar_color_ranges)
                visible = count >= self.bar_min_pixels
                if visible:
                    position = self._color_bar_position(crop, region)

        self._bar_cache = (now, visible, position)
        return visible, position

    def target_bar_visible(self) -> bool | None:
        """True se a barra do alvo estiver perto da última posição conhecida."""
        return self._observe_bar()[0]

    def bar_position(self) -> Point | None:
        """Centro confiável da barra, para corrigir o movimento do inimigo."""
        return self._observe_bar()[1]
