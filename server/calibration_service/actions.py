"""Ações de limpar e salvar calibração."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2

import config as cfg
from modules.calibration import (
    BOOL_KEYS,
    CALIBRATION_FILE,
    LOOT_CLICK_KEYS,
    save_calibration,
)
from modules.calibration_ui.fields import REQUIRED_TEMPLATES
from server.calibration_service.errors import CalibrationError
from server.calibration_service.host import CalibrationHost


class ActionsMixin(CalibrationHost):
    def clear(self, key: str) -> dict[str, Any]:
        """Apaga a medida do campo e o exemplo pendente correspondente."""
        field = self._field(key)
        with self._lock:
            self.data.pop(key, None)
            template = field.get("template")
            if template is not None:
                self.pending_images.pop(template, None)
        return {"calibration": self.snapshot()}

    def save(self, cols: int, rows: int, options: dict[str, bool]) -> dict[str, Any]:
        """Grava calibration.json, os exemplos em assets/ e o config.py."""
        if not 1 <= int(cols) <= 50 or not 1 <= int(rows) <= 50:
            raise CalibrationError("Colunas e linhas devem ficar entre 1 e 50.")
        if not self._operation.acquire(blocking=False):
            raise CalibrationError("Aguarde a seleção atual terminar.")
        try:
            return self._save_locked(cols, rows, options)
        finally:
            self._operation.release()

    def _save_locked(self, cols: int, rows: int, options: dict[str, bool]) -> dict[str, Any]:
        with self._lock:
            self.data["LOOT_GRID_COLS"] = int(cols)
            self.data["LOOT_GRID_ROWS"] = int(rows)
            for key in BOOL_KEYS:
                self.data[key] = bool(options.get(key, False))
            save_calibration(self.data, CALIBRATION_FILE)
            written = self._write_pending()
            from modules.calibration import apply_to_config

            apply_to_config(cfg)
            summary = {
                "written": written,
                "click_points": sum(1 for item in LOOT_CLICK_KEYS if item in self.data),
                "battle_images": sum(1 for item in ("BATTLE_MENU_WITH_ENEMY", "BATTLE_MENU_NO_ENEMY") if item in self.data),
                "missing": [item for item in REQUIRED_TEMPLATES if item not in self.data],
                "file": str(CALIBRATION_FILE),
                "assets": str(Path(cfg.ASSETS_DIR)),
            }
            return {"calibration": self.snapshot(), "summary": summary}

    def _write_pending(self) -> list[str]:
        assets = Path(cfg.ASSETS_DIR)
        assets.mkdir(parents=True, exist_ok=True)
        written: list[str] = []
        for name, image in self.pending_images.items():
            if not cv2.imwrite(str(assets / name), image):
                raise CalibrationError(f"Não foi possível gravar o exemplo {name}.")
            written.append(name)
        return written
