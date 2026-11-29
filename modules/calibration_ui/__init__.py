"""Interface visual de calibração dividida por responsabilidade.

Campos em ``fields.py``, janela de arraste em ``picker.py``, widgets em
``layout.py``, prévia em ``preview.py``, ações em ``actions.py`` e composição
final em ``app.py``.
"""

from __future__ import annotations

from modules.calibration_ui.app import CalibratorApp, main
from modules.calibration_ui.fields import FIELDS
from modules.calibration_ui.picker import RegionPicker

__all__ = ["CalibratorApp", "FIELDS", "RegionPicker", "main"]
