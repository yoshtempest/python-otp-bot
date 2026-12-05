"""Aplica overrides derivados no módulo config."""

from __future__ import annotations

from typing import Any

from modules.calibration.derive import derive_overrides
from modules.calibration.io import load_calibration


def apply_to_config(module: Any, data: dict[str, Any] | None = None) -> None:
    """Sobrescreve as constantes do config.py com as medidas salvas."""
    data = load_calibration() if data is None else data
    for key, value in derive_overrides(data).items():
        setattr(module, key, value)
