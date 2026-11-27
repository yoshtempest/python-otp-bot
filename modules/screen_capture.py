"""Captura de tela e operações básicas de visão computacional."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pyautogui

from modules.dpi import make_dpi_aware

Region = tuple[int, int, int, int]
Point = tuple[int, int]

make_dpi_aware()


class ScreenCapture:
    """Captura a tela (ou uma região) como imagem BGR do OpenCV.

    Usa mss quando disponível (rápido); cai para pyautogui.screenshot se
    necessário. Nunca guarda a tela inteira desnecessariamente entre chamadas.
    """

    def __init__(self, prefer_mss: bool = True) -> None:
        self._sct: Any = None
        if prefer_mss:
            try:
                import mss

                self._sct = mss.mss()
            except Exception:
                self._sct = None

    @property
    def size(self) -> Point:
        _, _, width, height = self.bounds
        return width, height

    @property
    def bounds(self) -> Region:
        """Retângulo do desktop virtual (cobre vários monitores)."""
        if self._sct is not None:
            monitor = self._sct.monitors[0]
            return (
                int(monitor["left"]),
                int(monitor["top"]),
                int(monitor["width"]),
                int(monitor["height"]),
            )
        width, height = pyautogui.size()
        return 0, 0, int(width), int(height)

    def grab(self, region: Region | None = None) -> np.ndarray:
        """Retorna BGR uint8. ``region`` é (x, y, largura, altura)."""
        if region is None:
            region = self.bounds

        x, y, w, h = (int(v) for v in region)
        w, h = max(1, w), max(1, h)

        if self._sct is not None:
            monitor = {"left": x, "top": y, "width": w, "height": h}
            raw = np.asarray(self._sct.grab(monitor))
            if raw.ndim == 3 and raw.shape[2] == 4:
                return cv2.cvtColor(raw, cv2.COLOR_BGRA2BGR)
            if raw.ndim == 3 and raw.shape[2] == 3:
                return cv2.cvtColor(raw, cv2.COLOR_RGB2BGR)
            return raw

        shot = pyautogui.screenshot(region=(x, y, w, h))
        return cv2.cvtColor(np.asarray(shot), cv2.COLOR_RGB2BGR)

    def grab_gray(self, region: Region | None = None) -> np.ndarray:
        return cv2.cvtColor(self.grab(region), cv2.COLOR_BGR2GRAY)

    @staticmethod
    def load_template(path: Path | str) -> np.ndarray | None:
        path = Path(path)
        if not path.is_file():
            return None
        image = cv2.imread(str(path), cv2.IMREAD_COLOR)
        return image if image is not None else None

    @staticmethod
    def find_template(
        image: np.ndarray,
        template: np.ndarray,
        threshold: float = 0.8,
        method: int = cv2.TM_CCOEFF_NORMED,
    ) -> tuple[Point, float] | None:
        """Template matching em qualquer posição da imagem."""
        if image is None or template is None:
            return None
        if template.shape[0] > image.shape[0] or template.shape[1] > image.shape[1]:
            return None

        result = cv2.matchTemplate(image, template, method)
        _, max_value, _, max_location = cv2.minMaxLoc(result)
        score = float(max_value)
        if score < threshold:
            return None
        return (int(max_location[0]), int(max_location[1])), score

    @staticmethod
    def color_mask(
        image: np.ndarray,
        ranges: tuple[tuple[tuple[int, int, int], tuple[int, int, int]], ...],
    ) -> np.ndarray:
        """Máscara dos pixels cujo HSV está dentro de uma das faixas informadas."""
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        mask = np.zeros(hsv.shape[:2], dtype=np.uint8)
        for low, high in ranges:
            region = cv2.inRange(hsv, np.array(low), np.array(high))
            mask = np.asarray(cv2.bitwise_or(mask, region), dtype=np.uint8)
        return mask

    @staticmethod
    def count_color_pixels(
        image: np.ndarray,
        ranges: tuple[tuple[tuple[int, int, int], tuple[int, int, int]], ...],
    ) -> int:
        """Conta pixels cujo HSV está dentro de uma das faixas informadas."""
        if image is None or image.size == 0:
            return 0
        return int(cv2.countNonZero(ScreenCapture.color_mask(image, ranges)))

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

    @staticmethod
    def save_debug(image: np.ndarray, directory: Path, name: str) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(directory / f"{name}.png"), image)

    @staticmethod
    def draw_regions(
        image: np.ndarray,
        regions: list[tuple[Region, tuple[int, int, int]]],
    ) -> np.ndarray:
        output = image.copy()
        for (x, y, w, h), color in regions:
            cv2.rectangle(output, (x, y), (x + w, y + h), color, 1)
        return output
