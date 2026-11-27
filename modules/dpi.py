"""Configura consciência de DPI antes de importar bibliotecas de input/captura."""

from __future__ import annotations

import platform


def make_dpi_aware() -> None:
    if platform.system() != "Windows":
        return
    try:
        import ctypes

        # Por monitor é a opção correta quando o jogo está em outro monitor.
        ctypes.windll.shcore.SetProcessDpiAwarenessContext(-4)
        return
    except Exception:
        pass
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            import ctypes

            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
