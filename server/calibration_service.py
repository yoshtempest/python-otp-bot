"""Calibração visual exposta para a interface React.

Reaproveita as mesmas regras da janela Tkinter: o arraste de uma região na
tela vira medida em ``calibration.json`` e, quando o campo tem ``template``,
o recorte também é guardado em ``assets/``.
"""

from __future__ import annotations

import copy
import threading
from pathlib import Path
from typing import Any

import cv2
import numpy as np

import config as cfg
from modules.calibration import (
    BOOL_KEYS,
    CALIBRATION_FILE,
    LOOT_CLICK_KEYS,
    derive_overrides,
    load_calibration,
    save_calibration,
    usable_crop,
)
from modules.calibration_ui.fields import FIELDS, OPTION_LABELS, REQUIRED_TEMPLATES
from modules.capture.capture import ScreenCapture
from server.desktop import hide_browser, pick_region, restore_window

TEMPLATE_NAMES = tuple(
    field["template"] for field in FIELDS if field.get("template") is not None
)


class CalibrationError(Exception):
    """Erro esperado da calibração (recorte inválido, operação em andamento)."""


class CalibrationService:
    """Mantém as medidas da calibração e executa as seleções na tela."""

    def __init__(self) -> None:
        self.capture = ScreenCapture()
        self.data: dict[str, Any] = load_calibration()
        self.pending_images: dict[str, np.ndarray] = {}
        self._lock = threading.RLock()
        self._operation = threading.Lock()

    # ------------------------------------------------------------- helpers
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

    def _preview(
        self, cols: int, rows: int, options: dict[str, bool]
    ) -> list[str]:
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

    # ------------------------------------------------------------- leitura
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
                        "value": list(value)
                        if isinstance(value, (list, tuple))
                        else None,
                        "template_exists": exists,
                        "asset_url": asset_url,
                        "required": key in REQUIRED_TEMPLATES,
                    }
                )

            cols = self._int(
                self.data.get("LOOT_GRID_COLS", cfg.LOOT_GRID_COLS),
                int(cfg.LOOT_GRID_COLS),
            )
            rows = self._int(
                self.data.get("LOOT_GRID_ROWS", cfg.LOOT_GRID_ROWS),
                int(cfg.LOOT_GRID_ROWS),
            )
            options = self._options()
            missing = [key for key in REQUIRED_TEMPLATES if key not in self.data]
            return {
                "fields": fields,
                "options": options,
                "option_labels": dict(OPTION_LABELS),
                "bool_keys": list(BOOL_KEYS),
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
            return {
                "missing": missing,
                "required_total": len(REQUIRED_TEMPLATES),
                "measured": len(self.data),
            }

    def preview(
        self, cols: int, rows: int, options: dict[str, bool]
    ) -> dict[str, Any]:
        """Recalcula a prévia para as opções editadas na tela."""
        return {"preview": self._preview(cols, rows, options)}

    def asset_path(self, name: str) -> Path:
        """Caminho de um exemplo salvo, restrito aos templates conhecidos."""
        if name not in TEMPLATE_NAMES:
            raise KeyError(name)
        path = Path(cfg.ASSETS_DIR) / name
        if not path.is_file():
            raise KeyError(name)
        return path

    # ------------------------------------------------------------- ações
    def pick(self, key: str) -> dict[str, Any]:
        """Abre a seleção visual de um campo e atualiza as medidas."""
        field = self._field(key)
        if not self._operation.acquire(blocking=False):
            raise CalibrationError("Já existe uma seleção em andamento.")
        try:
            return self._pick(field)
        finally:
            self._operation.release()

    def _pick(self, field: dict[str, str]) -> dict[str, Any]:
        key = field["key"]
        template = field.get("template")
        region_key = field.get("use_region")

        with self._lock:
            region = (
                self._saved_region(self.data.get(region_key))
                if region_key
                else None
            )

        hwnd = hide_browser()
        screenshot: np.ndarray | None = None
        try:
            if region is None:
                region = pick_region(self.capture.bounds, field["mode"])
            # Captura depois do arraste, com o navegador ainda minimizado.
            if region is not None and template is not None:
                screenshot = self.capture.grab()
        finally:
            restore_window(hwnd)

        if region is None:
            return {"cancelled": True, "calibration": self.snapshot()}

        with self._lock:
            if region_key and self._saved_region(self.data.get(region_key)) is None:
                self.data[region_key] = list(region)

            previous = self.data.get(key)
            previous_image = (
                self.pending_images.get(template) if template else None
            )
            self.data[key] = list(region)

            if template is not None and screenshot is not None:
                left, top, _, _ = self.capture.bounds
                x, y, width, height = region
                crop = screenshot[
                    y - top : y - top + height,
                    x - left : x - left + width,
                ]
                if not usable_crop(crop):
                    if previous is None:
                        self.data.pop(key, None)
                    else:
                        self.data[key] = previous
                    if previous_image is None:
                        self.pending_images.pop(template, None)
                    else:
                        self.pending_images[template] = previous_image
                    raise CalibrationError(
                        "A imagem ficou vazia ou quase sem cor. Abra o jogo, "
                        "clique em Selecionar e arraste sobre o elemento real, "
                        "não sobre a janela do navegador."
                    )
                self.pending_images[template] = crop.copy()

        return {"cancelled": False, "calibration": self.snapshot()}

    def clear(self, key: str) -> dict[str, Any]:
        """Apaga a medida do campo e o exemplo pendente correspondente."""
        field = self._field(key)
        with self._lock:
            self.data.pop(key, None)
            template = field.get("template")
            if template is not None:
                self.pending_images.pop(template, None)
        return {"calibration": self.snapshot()}

    def save(
        self, cols: int, rows: int, options: dict[str, bool]
    ) -> dict[str, Any]:
        """Grava calibration.json, os exemplos em assets/ e o config.py."""
        if not 1 <= int(cols) <= 50 or not 1 <= int(rows) <= 50:
            raise CalibrationError("Colunas e linhas devem ficar entre 1 e 50.")

        if not self._operation.acquire(blocking=False):
            raise CalibrationError("Aguarde a seleção atual terminar.")
        try:
            with self._lock:
                self.data["LOOT_GRID_COLS"] = int(cols)
                self.data["LOOT_GRID_ROWS"] = int(rows)
                for key in BOOL_KEYS:
                    self.data[key] = bool(options.get(key, False))

                save_calibration(self.data, CALIBRATION_FILE)

                assets = Path(cfg.ASSETS_DIR)
                assets.mkdir(parents=True, exist_ok=True)
                written: list[str] = []
                for name, image in self.pending_images.items():
                    if not cv2.imwrite(str(assets / name), image):
                        raise CalibrationError(
                            f"Não foi possível gravar o exemplo {name}."
                        )
                    written.append(name)

                # Novos bots passam a usar as medidas atualizadas.
                from modules.calibration import apply_to_config

                apply_to_config(cfg)

                click_points = sum(
                    1 for item in LOOT_CLICK_KEYS if item in self.data
                )
                battle_images = sum(
                    1
                    for item in (
                        "BATTLE_MENU_WITH_ENEMY",
                        "BATTLE_MENU_NO_ENEMY",
                    )
                    if item in self.data
                )
                missing = [
                    item for item in REQUIRED_TEMPLATES if item not in self.data
                ]
                return {
                    "calibration": self.snapshot(),
                    "summary": {
                        "written": written,
                        "click_points": click_points,
                        "battle_images": battle_images,
                        "missing": missing,
                        "file": str(CALIBRATION_FILE),
                        "assets": str(assets),
                    },
                }
        finally:
            self._operation.release()
