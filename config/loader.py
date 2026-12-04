"""Aplica calibration.json sobre os valores padrão."""

from __future__ import annotations

import platform
import sys
from pathlib import Path

from config.death import TESSERACT_CMD


def apply_saved_calibration() -> None:
    """Sobrescreve constantes com as medidas salvas pela calibração visual."""
    from modules.calibration import apply_to_config

    module = sys.modules["config"]
    apply_to_config(module)

    # Procura o Tesseract nos locais padrão do Windows quando não está no PATH.
    if not getattr(module, "TESSERACT_CMD", None) and platform.system() == "Windows":
        for candidate in (
            Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
            Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
        ):
            if candidate.is_file():
                module.TESSERACT_CMD = str(candidate)
                break
