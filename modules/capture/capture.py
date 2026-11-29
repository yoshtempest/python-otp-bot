"""Captura de tela — composição fina das operações de imagem.

Cada parte mora em ``modules/capture/``: desktop, templates, visão e debug.
Aqui só há configuração do backend e montagem dos mixins.
"""

from __future__ import annotations

from typing import Any

from modules.dpi import make_dpi_aware

# Feito antes de importar desktop.py: ele importa pyautogui, que por sua vez
# chama SetProcessDPIAware() e fixaria o processo no modo antigo. Isso faria o
# pynput clicar em coordenadas diferentes das marcadas na calibração.
make_dpi_aware()

from modules.capture.capture_base import ScreenCaptureBase
from modules.capture.debug import DebugMixin
from modules.capture.desktop import DesktopMixin
from modules.capture.models import ColorRange, ColorRanges, Point, Region
from modules.capture.templates import TemplateMixin
from modules.capture.vision import VisionMixin

__all__ = [
    "ColorRange",
    "ColorRanges",
    "Point",
    "Region",
    "ScreenCapture",
]


class ScreenCapture(
    DesktopMixin,
    TemplateMixin,
    VisionMixin,
    DebugMixin,
    ScreenCaptureBase,
):
    """Captura a tela (ou uma região) como imagem BGR do OpenCV.

    Usa mss quando disponível (rápido); cai para pyautogui.screenshot se
    necessário. Nunca guarda a tela inteira desnecessariamente entre chamadas.
    """

    def __init__(self, prefer_mss: bool = True) -> None:
        """Prepara os atributos e as dependências da instância."""
        self._sct: Any = None
        if prefer_mss:
            try:
                import mss

                self._sct = mss.mss()
            except Exception:  # noqa: BLE001 - mss pode falhar conforme o driver
                self._sct = None
