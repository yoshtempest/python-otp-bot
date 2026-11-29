"""Configura consciência de DPI antes de importar bibliotecas de input/captura."""

from __future__ import annotations

import platform


def make_dpi_aware() -> None:
    """Avisa o Windows que a janela usa coordenadas em pixels reais."""
    if platform.system() != "Windows":
        return

    import ctypes

    # getattr evita erro de tipo/atributo em ambientes não Windows (Pylance/WSL).
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        return

    # Por monitor é a opção correta quando o jogo está em outro monitor.
    try:
        windll.shcore.SetProcessDpiAwarenessContext(-4)
        return
    except Exception:
        pass
    try:
        windll.shcore.SetProcessDpiAwareness(1)
        return
    except Exception:
        pass
    try:
        windll.user32.SetProcessDPIAware()
    except Exception:
        pass
