"""Configura consciência de DPI antes de importar bibliotecas de input/captura.

Importante: ``pyautogui`` chama ``SetProcessDPIAware()`` na própria importação. Isso
fixa o processo no modo antigo (system DPI aware) e faz o ``SetCursorPos`` usado
pelo ``pynput`` receber coordenadas diferentes das da captura de tela. Por isso
todos os pontos de entrada chamam esta função **antes** de importar
``pyautogui``/``pynput``.
"""

from __future__ import annotations

import platform

_done = False


def make_dpi_aware() -> None:
    """Avisa o Windows que a janela usa coordenadas em pixels reais."""
    global _done
    if _done or platform.system() != "Windows":
        return

    import ctypes

    # getattr evita erro de tipo/atributo em ambientes não Windows (Pylance/WSL).
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        return

    # Por monitor é a opção correta quando o jogo está em outro monitor e evita
    # que o pyautogui fixe o processo no modo antigo durante a importação.
    try:
        windll.shcore.SetProcessDpiAwarenessContext(-4)
        _done = True
        return
    except Exception:
        pass
    try:
        windll.shcore.SetProcessDpiAwareness(1)
        _done = True
        return
    except Exception:
        pass
    try:
        windll.user32.SetProcessDPIAware()
        _done = True
    except Exception:
        pass
