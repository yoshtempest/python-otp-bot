"""Operações de visão: cor, bordas e similaridade."""

from __future__ import annotations

import cv2
import numpy as np

from modules.capture.capture_base import ScreenCaptureBase
from modules.capture.models import ColorRanges


class VisionMixin(ScreenCaptureBase):
    """Medições simples usadas pela barra e pela grade de loot."""

    @staticmethod
    def color_mask(image: np.ndarray, ranges: ColorRanges) -> np.ndarray:
        """Máscara dos pixels cujo HSV está dentro de uma das faixas informadas."""
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        mask = np.zeros(hsv.shape[:2], dtype=np.uint8)
        for low, high in ranges:
            region = cv2.inRange(hsv, np.array(low), np.array(high))
            mask = np.asarray(cv2.bitwise_or(mask, region), dtype=np.uint8)
        return mask

    @staticmethod
    def count_color_pixels(image: np.ndarray, ranges: ColorRanges) -> int:
        """Conta pixels cujo HSV está dentro de uma das faixas informadas."""
        if image is None or image.size == 0:
            return 0
        return int(cv2.countNonZero(VisionMixin.color_mask(image, ranges)))

    @staticmethod
    def edge_fraction(gray: np.ndarray) -> float:
        """Fração de pixels de borda: bom indicador de 'célula ocupada'."""
        if gray.size == 0:
            return 0.0
        edges = cv2.Canny(gray, 60, 140)
        return float(cv2.countNonZero(edges)) / float(edges.size)

    @staticmethod
    def similarity(a: np.ndarray, b: np.ndarray) -> float:
        """Similaridade normalizada entre duas imagens (1.0 = iguais)."""
        if a is None or b is None or a.shape != b.shape:
            return 0.0
        a_f = a.astype(np.float32)
        b_f = b.astype(np.float32)
        mean_sq = float(np.mean((a_f - b_f) ** 2))
        return 1.0 / (1.0 + mean_sq / 1000.0)
