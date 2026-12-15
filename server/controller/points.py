"""Persistência e seleção de pontos do modo O mais honrado."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import config as cfg
from server.controller.errors import ControllerError
from server.controller.host import ControllerHost
from server.desktop import hide_browser, pick_mouse_point, restore_window


class PointsMixin(ControllerHost):
    def _ensure_stopped(self, message: str) -> None:
        if self.thread is not None and self.thread.is_alive():
            raise ControllerError(message)

    def _capture_points_path(self) -> Path:
        return Path(cfg.CAPTURE_POINTS_FILE)

    def _load_capture_points(self) -> list[tuple[int, int]]:
        path = self._capture_points_path()
        if not path.is_file():
            return []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return []
        points: list[tuple[int, int]] = []
        if isinstance(data, list):
            for item in data:
                if isinstance(item, (list, tuple)) and len(item) == 2 and all(isinstance(n, int) for n in item):
                    points.append((int(item[0]), int(item[1])))
                if len(points) >= int(cfg.CAPTURE_POINTS_MAX):
                    break
        return points

    def _save_capture_points(self) -> None:
        path = self._capture_points_path()
        try:
            path.write_text(json.dumps(self.capture_points, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as exc:  # noqa: BLE001
            self.log(f"[Pontos] Falha ao salvar pontos: {exc}\n")

    def pick_capture_point(self) -> dict[str, Any]:
        with self._lock:
            self._ensure_stopped("Pare o bot antes de adicionar um ponto.")
            if len(self.capture_points) >= int(cfg.CAPTURE_POINTS_MAX):
                raise ControllerError(f"Limite de {cfg.CAPTURE_POINTS_MAX} pontos atingido.")
            if self._picking_point:
                raise ControllerError("Já existe uma captura de ponto em andamento.")
            self._picking_point = True
        hwnd = hide_browser()
        try:
            point = pick_mouse_point()
        finally:
            restore_window(hwnd)
            with self._lock:
                self._picking_point = False
        if point is None:
            raise ControllerError("Nenhum clique foi registrado. Tente novamente.")
        with self._lock:
            self.capture_points.append(point)
            self._save_capture_points()
        self.log(f"[Pontos] Ponto adicionado: ({point[0]}, {point[1]})\n")
        return self.state_payload()

    def remove_capture_point(self, index: int) -> dict[str, Any]:
        with self._lock:
            self._ensure_stopped("Pare o bot antes de remover um ponto.")
            if not 0 <= index < len(self.capture_points):
                raise ControllerError("Ponto inválido.")
            removed = self.capture_points.pop(index)
            self._save_capture_points()
        self.log(f"[Pontos] Ponto removido: ({removed[0]}, {removed[1]})\n")
        return self.state_payload()
