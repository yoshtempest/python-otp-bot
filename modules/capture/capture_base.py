"""Contrato compartilhado pelos mixins de captura de tela."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from modules.capture.models import ColorRanges, Point, Region


class ScreenCaptureBase:
    """Atributos e assinaturas usados por todas as partes da captura."""

    _sct: Any

    @property
    def size(self) -> Point:
        raise NotImplementedError

    @property
    def bounds(self) -> Region:
        raise NotImplementedError

    def grab(self, region: Region | None = None) -> np.ndarray:
        raise NotImplementedError

    def grab_gray(self, region: Region | None = None) -> np.ndarray:
        raise NotImplementedError

    @staticmethod
    def load_template(path: Path | str) -> np.ndarray | None:
        raise NotImplementedError

    @staticmethod
    def find_template(
        image: np.ndarray,
        template: np.ndarray,
        threshold: float = 0.8,
        method: int = 0,
    ) -> tuple[Point, float] | None:
        raise NotImplementedError

    @staticmethod
    def find_templates(
        image: np.ndarray,
        template: np.ndarray,
        threshold: float = 0.8,
        method: int = 0,
        max_matches: int = 40,
    ) -> list[tuple[Point, float]]:
        raise NotImplementedError

    @staticmethod
    def color_mask(image: np.ndarray, ranges: ColorRanges) -> np.ndarray:
        raise NotImplementedError

    @staticmethod
    def count_color_pixels(image: np.ndarray, ranges: ColorRanges) -> int:
        raise NotImplementedError

    @staticmethod
    def edge_fraction(gray: np.ndarray) -> float:
        raise NotImplementedError

    @staticmethod
    def similarity(a: np.ndarray, b: np.ndarray) -> float:
        raise NotImplementedError

    @staticmethod
    def save_debug(image: np.ndarray, directory: Path, name: str) -> None:
        raise NotImplementedError

    @staticmethod
    def draw_regions(
        image: np.ndarray,
        regions: list[tuple[Region, tuple[int, int, int]]],
    ) -> np.ndarray:
        raise NotImplementedError
