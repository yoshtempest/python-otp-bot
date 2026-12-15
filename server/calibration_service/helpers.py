"""Helpers puros da calibração web."""

from __future__ import annotations

import copy
from pathlib import Path

import config as cfg
from modules.calibration import BOOL_KEYS, derive_overrides
from modules.calibration_ui.fields import FIELDS
from server.calibration_service.host import CalibrationHost


class CalibrationHelpersMixin(CalibrationHost):
    @staticmethod
    def _field(key: str) -> dict[str, str]:
        for field in FIELDS:
            if field["key"] == key:
                return field
        raise KeyError(f"Campo de calibração desconhecido: {key}")

    @staticmethod
    def _saved_region(value: object) -> tuple[int, int, int, int] | None:
        """Converte a região salva em tupla; None se ainda não foi medida."""
        if not isinstance(value, (list, tuple)) or len(value) < 2:
            return None
        try:
            numbers = tuple(int(part) for part in value[:4])
        except (TypeError, ValueError):
            return None
        if len(numbers) < 4 or numbers[2] <= 0 or numbers[3] <= 0:
            return None
        return numbers  # type: ignore[return-value]

    @staticmethod
    def _int(value: object, default: int) -> int:
        try:
            return int(value)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            return default

    def _asset_info(self, template: str | None) -> tuple[bool, str | None]:
        if template is None:
            return False, None
        path = Path(cfg.ASSETS_DIR) / template
        try:
            exists = path.is_file()
        except OSError:
            exists = False
        if not exists:
            return False, None
        try:
            version = int(path.stat().st_mtime)
        except OSError:
            version = 0
        return True, f"/api/calibration/assets/{template}?v={version}"

    def _options(self) -> dict[str, bool]:
        return {key: bool(self.data.get(key, False)) for key in BOOL_KEYS}

    def _preview(self, cols: int, rows: int, options: dict[str, bool]) -> list[str]:
        preview = copy.deepcopy(self.data)
        preview["LOOT_GRID_COLS"] = cols
        preview["LOOT_GRID_ROWS"] = rows
        for key in BOOL_KEYS:
            preview[key] = bool(options.get(key, False))
        try:
            values = derive_overrides(preview)
        except Exception as exc:  # noqa: BLE001 - prévia nunca deve quebrar a API
            return [f"Erro ao calcular a prévia: {exc}"]
        return [f"{key} = {value}" for key, value in sorted(values.items())]
