"""Seleção de região/ponto na tela."""

from __future__ import annotations

import time

from pynput import mouse
from screeninfo import get_monitors

from modules.capture.capture import ScreenCapture


def pick_region(bounds: tuple[int, int, int, int], mode: str) -> tuple[int, ...] | None:
    """Abre a janela transparente de seleção e devolve a região arrastada."""
    from modules.calibration_ui.picker import RegionPicker
    from modules.gui.tk import tk

    root = tk.Tk()
    root.withdraw()
    try:
        picker = RegionPicker(root, bounds, mode)
        picker.window.lift()
        picker.window.focus_force()
        root.wait_window(picker.window)
        return picker.result
    finally:
        try:
            root.destroy()
        except Exception:  # noqa: BLE001 - o Tk já pode ter sido destruído
            pass


def pick_mouse_point(timeout: float = 45.0) -> tuple[int, int] | None:
    """Espera o próximo clique esquerdo e devolve a posição absoluta."""
    from pynput import mouse as pynput_mouse

    result: dict[str, tuple[int, int]] = {}
    done = threading.Event()

    def on_click(
        x: int,
        y: int,
        button: Any,
        pressed: bool,
    ) -> bool:
        if not pressed or button != pynput_mouse.Button.left:
            return True
        result["point"] = (int(x), int(y))
        done.set()
        return False

    listener = pynput_mouse.Listener(on_click=on_click)
    listener.start()
    try:
        if not done.wait(timeout):
            return None
    finally:
        try:
            listener.stop()
        except Exception:  # noqa: BLE001 - stop do listener é best-effort
            pass
    return result.get("point")
