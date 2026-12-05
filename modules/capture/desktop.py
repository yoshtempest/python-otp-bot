"""Captura do desktop: mss quando disponível, pyautogui como fallback."""

from __future__ import annotations

import cv2
import numpy as np
import pyautogui

from modules.capture.capture_base import ScreenCaptureBase
from modules.capture.models import Point, Region


class DesktopMixin(ScreenCaptureBase):
    """Lê a tela ou um recorte como imagem BGR do OpenCV."""

    @property
    def size(self) -> Point:
        """Devolve (largura, altura) da área capturável."""
        _, _, width, height = self.bounds
        return width, height

    @property
    def bounds(self) -> Region:
        """Retângulo do desktop virtual (cobre vários monitores)."""
        if self._sct is not None:
            monitor = self._sct.monitors[0]
            return (int(monitor["left"]), int(monitor["top"]),
                    int(monitor["width"]), int(monitor["height"]))
        width, height = pyautogui.size()
        return 0, 0, int(width), int(height)

    def _reset_sct(self) -> None:
        """Recria o backend mss após falha (BitBlt/thread/DPI)."""
        try:
            if self._sct is not None:
                self._sct.close()
        except Exception:  # noqa: BLE001,S110 - close best-effort
            pass
        try:
            import mss

            self._sct = mss.mss()
        except Exception:  # noqa: BLE001
            self._sct = None

    def _grab_mss(self, x: int, y: int, w: int, h: int) -> np.ndarray:
        monitor = {"left": x, "top": y, "width": w, "height": h}
        raw = np.asarray(self._sct.grab(monitor))
        if raw.ndim == 3 and raw.shape[2] == 4:
            return cv2.cvtColor(raw, cv2.COLOR_BGRA2BGR)
        if raw.ndim == 3 and raw.shape[2] == 3:
            return cv2.cvtColor(raw, cv2.COLOR_RGB2BGR)
        return raw

    def grab(self, region: Region | None = None) -> np.ndarray:
        """Retorna BGR uint8. ``region`` é (x, y, largura, altura)."""
        if region is None:
            region = self.bounds
        x, y, w, h = (int(v) for v in region)
        w, h = max(1, w), max(1, h)
        if self._sct is not None:
            try:
                return self._grab_mss(x, y, w, h)
            except Exception:  # noqa: BLE001 - BitBlt/mss falha; tenta recuperar
                self._reset_sct()
                try:
                    if self._sct is not None:
                        return self._grab_mss(x, y, w, h)
                except Exception:  # noqa: BLE001
                    self._sct = None
        shot = pyautogui.screenshot(region=(x, y, w, h))
        return cv2.cvtColor(np.asarray(shot), cv2.COLOR_RGB2BGR)

    def grab_gray(self, region: Region | None = None) -> np.ndarray:
        """Captura a tela em cinza (mais rápido para comparar imagens)."""
        return cv2.cvtColor(self.grab(region), cv2.COLOR_BGR2GRAY)
