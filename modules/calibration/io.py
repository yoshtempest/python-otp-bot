"""Leitura e gravação de calibration.json."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from modules.calibration.constants import BOOL_KEYS, CALIBRATION_FILE, LOOT_CLICK_KEYS


def load_calibration(path: Path | None = None) -> dict[str, Any]:
    """Carrega calibration.json; devolve dict vazio se não existir."""
    source = path or CALIBRATION_FILE
    if not source.is_file():
        return {}
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 - arquivo pode estar quebrado/corrompido
        return {}
    return data if isinstance(data, dict) else {}


def save_calibration(data: dict[str, Any], path: Path | None = None) -> None:
    """Grava a calibração em JSON legível."""
    target = path or CALIBRATION_FILE
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def usable_crop(crop: Any) -> bool:
    """Rejeita recortes vazios ou quase brancos (janela capturada por engano)."""
    import numpy as np

    if crop is None or getattr(crop, "size", 0) == 0:
        return False
    if crop.shape[0] < 4 or crop.shape[1] < 4:
        return False
    # Recorte quase uniforme costuma ser parte da própria janela da interface.
    if float(np.std(crop)) < 3.0:
        return False
    gray = crop.mean(axis=2) if crop.ndim == 3 else crop.astype(float)
    return float((gray > 245).mean()) < 0.985
