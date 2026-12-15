"""Leitura/snapshot da calibração."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import config as cfg
from modules.calibration import CALIBRATION_FILE
from modules.calibration_ui.fields import FIELDS, OPTION_LABELS, REQUIRED_TEMPLATES
from server.calibration_service.host import CalibrationHost


class SnapshotMixin(CalibrationHost):
    def snapshot(self) -> dict[str, Any]:
        """Devolve tudo o que a tela de calibração precisa renderizar."""
        with self._lock:
            fields: list[dict[str, Any]] = []
            for field in FIELDS:
                key = field["key"]
                value = self.data.get(key)
                template = field.get("template")
                exists, asset_url = self._asset_info(template)
                fields.append(
                    {
                        "key": key,
                        "label": field["label"],
                        "mode": field["mode"],
                        "template": template,
                        "use_region": field.get("use_region"),
                        "value": list(value) if isinstance(value, (list, tuple)) else None,
                        "template_exists": exists,
                        "asset_url": asset_url,
                        "required": key in REQUIRED_TEMPLATES,
                    }
                )

            cols = self._int(self.data.get("LOOT_GRID_COLS", cfg.LOOT_GRID_COLS), int(cfg.LOOT_GRID_COLS))
            rows = self._int(self.data.get("LOOT_GRID_ROWS", cfg.LOOT_GRID_ROWS), int(cfg.LOOT_GRID_ROWS))
            options = self._options()
            missing = [key for key in REQUIRED_TEMPLATES if key not in self.data]
            return {
                "fields": fields,
                "options": options,
                "option_labels": dict(OPTION_LABELS),
                "bool_keys": list(__import__('modules.calibration', fromlist=['BOOL_KEYS']).BOOL_KEYS),
                "cols": cols,
                "rows": rows,
                "preview": self._preview(cols, rows, options),
                "required": list(REQUIRED_TEMPLATES),
                "missing": missing,
                "pending": sorted(self.pending_images),
                "file": CALIBRATION_FILE.name,
                "file_path": str(CALIBRATION_FILE),
                "assets_dir": str(cfg.ASSETS_DIR),
            }

    def summary(self) -> dict[str, Any]:
        """Resumo leve usado pelo painel principal do bot."""
        with self._lock:
            missing = [key for key in REQUIRED_TEMPLATES if key not in self.data]
            return {"missing": missing, "required_total": len(REQUIRED_TEMPLATES), "measured": len(self.data)}

    def preview(self, cols: int, rows: int, options: dict[str, bool]) -> dict[str, Any]:
        """Recalcula a prévia para as opções editadas na tela."""
        return {"preview": self._preview(cols, rows, options)}

    def asset_path(self, name: str) -> Path:
        """Caminho de um exemplo salvo, restrito aos templates conhecidos."""
        from server.calibration_service.constants import TEMPLATE_NAMES

        if name not in TEMPLATE_NAMES:
            raise KeyError(name)
        path = Path(cfg.ASSETS_DIR) / name
        if not path.is_file():
            raise KeyError(name)
        return path
