"""Edição dos pontos do mouse usados pelo modo Capture."""

from __future__ import annotations

from pynput import mouse as pynput_mouse

import config as cfg
from modules.gui.base import EditableState, GuiBase


class CapturePointsMixin(GuiBase):
    """Adiciona e remove pontos (x, y) para o modo Capture."""

    def _refresh_capture_list(self) -> None:
        """Redesenha a lista de pontos em uso."""
        self.capture_list.delete(0, "end")
        for index, (x, y) in enumerate(self.capture_points, start=1):
            self.capture_list.insert("end", f"{index}. ({x}, {y})")

    def _log_current_capture_points(self) -> None:
        """Mostra no log os pontos completos após cada alteração."""
        points = ", ".join(f"({x}, {y})" for x, y in self.capture_points)
        self._append_log(f"[Capture] Pontos atuais: {points or 'nenhum'}\n")

    def _add_capture_point(self) -> None:
        """Adiciona a posição atual do mouse como ponto do modo Capture."""
        if len(self.capture_points) >= cfg.CAPTURE_POINTS_MAX:
            self._append_log(
                f"[Capture] Limite de {cfg.CAPTURE_POINTS_MAX} pontos atingido.\n"
            )
            return
        position = pynput_mouse.Controller().position
        if position is None:
            self._append_log("[Capture] Não foi possível ler a posição do mouse.\n")
            return
        point = (int(position[0]), int(position[1]))
        self.capture_points.append(point)
        self._refresh_capture_list()
        self._append_log(f"[Capture] Ponto adicionado: ({point[0]}, {point[1]})\n")
        self._log_current_capture_points()

    def _remove_capture_point(self) -> None:
        """Remove o ponto selecionado na lista."""
        selected = self.capture_list.curselection()
        if not selected:
            self._append_log("[Capture] Selecione um ponto na lista para remover.\n")
            return
        for index in sorted(selected, reverse=True):
            if 0 <= index < len(self.capture_points):
                removed = self.capture_points.pop(index)
                self._append_log(
                    f"[Capture] Ponto removido: ({removed[0]}, {removed[1]})\n"
                )
        self._refresh_capture_list()
        self._log_current_capture_points()

    def _set_capture_widgets(self, state: EditableState) -> None:
        """Habilita ou desabilita a edição enquanto o bot está rodando."""
        if getattr(self, "_capture_widgets_state", None) == state:
            return
        for widget in (
            self.add_capture_button,
            self.remove_capture_button,
            self.capture_list,
        ):
            widget.configure(state=state)
        self._capture_widgets_state = state
