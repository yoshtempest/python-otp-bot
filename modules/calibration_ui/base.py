"""Contrato compartilhado pelos mixins da interface de calibração."""

from __future__ import annotations

from typing import Any

import numpy as np

from modules.capture.capture import ScreenCapture
from modules.gui.tk import tk, ttk


class CalibrationBase:
    """Atributos e assinaturas usados por layout, prévia e ações."""

    capture: ScreenCapture
    data: dict[str, Any]
    pending_images: dict[str, np.ndarray]
    value_labels: dict[str, ttk.Label]

    root: tk.Tk
    bool_vars: dict[str, tk.BooleanVar]
    cols_var: tk.StringVar
    rows_var: tk.StringVar
    preview_text: tk.Text

    # ------------------------------------------------------------- contrato
    def _build(self) -> None:
        """Monta todos os widgets da janela."""
        raise NotImplementedError

    def _refresh(self) -> None:
        """Atualiza medidas e prévia de valores na janela."""
        raise NotImplementedError

    def _select(self, field: dict[str, str]) -> None:
        """Inicia a seleção visual do campo escolhido."""
        raise NotImplementedError

    def _clear(self, key: str) -> None:
        """Apaga o valor escolhido para um campo."""
        raise NotImplementedError

    def _save(self) -> None:
        """Salva a calibração em calibration.json."""
        raise NotImplementedError

    def run(self) -> None:
        """Mantém a janela aberta e atualiza a interface."""
        raise NotImplementedError
