"""Gravação e desenho de imagens de diagnóstico."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from modules.capture.capture_base import ScreenCaptureBase
from modules.capture.models import Region


class DebugMixin(ScreenCaptureBase):
    """Salva imagens e destaca regiões quando ``save_debug`` está ligado."""

    @staticmethod
    def save_debug(image: np.ndarray, directory: Path, name: str) -> None:
        """Salva imagem de depuração quando SAVE_DEBUG_IMAGES está ligado."""
        directory.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(directory / f"{name}.png"), image)

    @staticmethod
    def draw_regions(
        image: np.ndarray,
        regions: list[tuple[Region, tuple[int, int, int]]],
    ) -> np.ndarray:
        """Desenha retângulos na imagem para ajudar na depuração."""
        output = image.copy()
        for (x, y, w, h), color in regions:
            cv2.rectangle(output, (x, y), (x + w, y + h), color, 1)
        return output
