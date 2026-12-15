"""Seleção visual de um campo."""

from __future__ import annotations

from typing import Any

import numpy as np

from modules.calibration import usable_crop
from server.calibration_service.errors import CalibrationError
from server.calibration_service.host import CalibrationHost
from server.desktop import hide_browser, pick_region, restore_window


class PickMixin(CalibrationHost):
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
            region = self._saved_region(self.data.get(region_key)) if region_key else None

        hwnd = hide_browser()
        screenshot: np.ndarray | None = None
        try:
            if region is None:
                region = pick_region(self.capture.bounds, field["mode"])
            if region is not None and template is not None:
                screenshot = self.capture.grab()
        finally:
            restore_window(hwnd)

        if region is None:
            return {"cancelled": True, "calibration": self.snapshot()}
        return self._apply_pick(key, template, region_key, region, screenshot)

    def _apply_pick(self, key, template, region_key, region, screenshot) -> dict[str, Any]:
        with self._lock:
            if region_key and self._saved_region(self.data.get(region_key)) is None:
                self.data[region_key] = list(region)
            previous = self.data.get(key)
            previous_image = self.pending_images.get(template) if template else None
            self.data[key] = list(region)
            if template is not None and screenshot is not None:
                self._store_crop(key, template, region, screenshot, previous, previous_image)
        return {"cancelled": False, "calibration": self.snapshot()}

    def _store_crop(self, key, template, region, screenshot, previous, previous_image) -> None:
        left, top, _, _ = self.capture.bounds
        x, y, width, height = region
        crop = screenshot[y - top : y - top + height, x - left : x - left + width]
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
                "clique em Selecionar e arraste sobre o elemento real, não sobre a janela do navegador."
            )
        self.pending_images[template] = crop.copy()
