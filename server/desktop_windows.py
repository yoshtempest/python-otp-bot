"""Ajudas de desktop usadas pela API: esconder o navegador e selecionar áreas.

A interface web roda no navegador, mas a calibração continua medindo a tela
real. Antes de abrir a janela transparente do Tkinter, minimizamos a janela em
primeiro plano (o navegador) para que o recorte não capture a própria interface.
"""

from __future__ import annotations

import ctypes
import platform
import threading
import time
from typing import Any

from modules.dpi import make_dpi_aware

# Feito antes de importar pynput/pyautogui em qualquer parte do servidor.
make_dpi_aware()

_SW_MINIMIZE = 6
_SW_RESTORE = 9


def minimize_foreground() -> int | None:
    """Minimiza a janela em primeiro plano e devolve o handle, se possível."""
    if platform.system() != "Windows":
        return None
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if hwnd:
            user32.ShowWindow(hwnd, _SW_MINIMIZE)
        return int(hwnd) if hwnd else None
    except (AttributeError, OSError, ctypes.ArgumentError):
        return None


def restore_window(hwnd: int | None) -> None:
    """Restaura e traz de volta a janela minimizada pelo servidor."""
    if platform.system() != "Windows" or not hwnd:
        return
    try:
        user32 = ctypes.windll.user32
        user32.ShowWindow(hwnd, _SW_RESTORE)
        user32.SetForegroundWindow(hwnd)
    except (AttributeError, OSError, ctypes.ArgumentError):
        pass


def hide_browser() -> int | None:
    """Minimiza o navegador e espera o Windows redesenhar o desktop."""
    hwnd = minimize_foreground()
    if hwnd is not None:
        time.sleep(0.3)
    return hwnd

