"""Edição dos pontos usados pelos modos Capture e O mais honrado."""

from __future__ import annotations

import json
from pathlib import Path

from pynput import mouse as pynput_mouse

import config as cfg
from modules.gui.base import EditableState, GuiBase


class CapturePointsMixin(GuiBase):
    """Adiciona e remove pontos (x, y) para Capture e O mais honrado."""

    def _capture_points_path(self) -> Path:
        return Path(cfg.CAPTURE_POINTS_FILE)

    def _load_capture_points(self) -> list[tuple[int, int]]:
        path = self._capture_points_path()
        if not path.is_file():
            return []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001 - arquivo pode estar corrompido
            self._append_log(f"[Capture] Falha ao ler {path.name}: {exc}\n")
            return []
        points: list[tuple[int, int]] = []
        if isinstance(data, list):
            for item in data:
                if (
                    isinstance(item, (list, tuple))
                    and len(item) == 2
                    and all(isinstance(n, int) for n in item)
                ):
                    points.append((int(item[0]), int(item[1])))
                if len(points) >= cfg.CAPTURE_POINTS_MAX:
                    break
        return points

    def _save_capture_points(self) -> None:
        path = self._capture_points_path()
        try:
            path.write_text(
                json.dumps(self.capture_points, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception as exc:  # noqa: BLE001 - persistência é best-effort
            self._append_log(f"[Capture] Falha ao salvar pontos: {exc}\n")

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
        """Esconde a janela e espera o próximo clique do usuário."""
        if len(self.capture_points) >= cfg.CAPTURE_POINTS_MAX:
            self._append_log(
                f"[Capture] Limite de {cfg.CAPTURE_POINTS_MAX} pontos atingido.\n"
            )
            return
        if getattr(self, "_capturing_point", False):
            return

        self._capturing_point = True
        self._set_capture_widgets("disabled")
        self._append_log(
            "[Capture] Clique no local desejado; a janela voltará em seguida.\n"
        )
        self.root.withdraw()
        self.root.after(200, self._start_capture_point_listener)

    def _start_capture_point_listener(self) -> None:
        """Inicia o listener que captura o próximo clique esquerdo."""
        def on_click(x: int, y: int, button: pynput_mouse.Button, pressed: bool) -> bool:
            if not pressed or button != pynput_mouse.Button.left:
                return True
            self.root.after(0, lambda px=x, py=y: self._finish_capture_point(px, py))
            return False

        self._capture_listener = pynput_mouse.Listener(on_click=on_click)
        self._capture_listener.start()

    def _finish_capture_point(self, x: int, y: int) -> None:
        """Registra o ponto capturado e restaura a janela."""
        listener = getattr(self, "_capture_listener", None)
        self._capture_listener = None
        if listener is not None:
            try:
                listener.stop()
            except Exception as exc:  # noqa: BLE001 - stop do listener é best-effort
                print(f"[Capture] Falha ao parar listener: {exc}")

        self._capturing_point = False
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

        point = (int(x), int(y))
        self.capture_points.append(point)
        self._refresh_capture_list()
        self._save_capture_points()
        self._append_log(f"[Capture] Ponto adicionado: ({point[0]}, {point[1]})\n")
        self._log_current_capture_points()
        self._set_capture_widgets("normal")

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
        self._save_capture_points()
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
