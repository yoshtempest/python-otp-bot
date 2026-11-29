"""Composição da janela de calibração e ponto de entrada."""

from __future__ import annotations

from typing import Any

import numpy as np

from modules.dpi import make_dpi_aware

# Mesmo comportamento do antigo interface.py: ajusta o DPI já na importação,
# antes de qualquer coordenada de tela ser lida ou pyautogui ser importado.
make_dpi_aware()

from modules.calibration import BOOL_KEYS, load_calibration
from modules.calibration_ui.actions import ActionsMixin
from modules.calibration_ui.base import CalibrationBase
from modules.calibration_ui.layout import LayoutMixin
from modules.calibration_ui.preview import PreviewMixin
from modules.capture.capture import ScreenCapture
from modules.gui.tk import tk, ttk


class CalibratorApp(LayoutMixin, PreviewMixin, ActionsMixin, CalibrationBase):
    """Janela única: layout + prévia + ações de calibração."""

    def __init__(self) -> None:
        """Monta a janela e carrega calibration.json."""
        self.capture = ScreenCapture()
        self.data: dict[str, Any] = load_calibration()
        self.pending_images: dict[str, np.ndarray] = {}
        self.value_labels: dict[str, ttk.Label] = {}

        self.root = tk.Tk()
        self.root.title("Calibração visual — bot OTP")
        self.root.geometry("820x780")
        self.root.resizable(True, True)

        self.bool_vars = {
            key: tk.BooleanVar(value=bool(self.data.get(key, False))) for key in BOOL_KEYS
        }
        self.cols_var = tk.StringVar(value=str(self.data.get("LOOT_GRID_COLS", 5)))
        self.rows_var = tk.StringVar(value=str(self.data.get("LOOT_GRID_ROWS", 4)))

        self._build()

    def run(self) -> None:
        """Mantém a janela aberta e atualiza a interface."""
        self.root.mainloop()


def main() -> None:
    """Ponto de entrada: configura o ambiente e executa o programa."""
    CalibratorApp().run()
