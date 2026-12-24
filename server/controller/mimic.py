"""Escolha da ação e da gravação do modo Mímico."""

from __future__ import annotations

from typing import Any

import config as cfg
from modules.mimic.reactions import (
    add_reaction,
    describe,
    ensure_room,
    load_reactions,
    normalize_reaction,
    remove_reaction,
)
from modules.mimic.storage import delete_recording, list_recordings
from server.controller.errors import ControllerError
from server.controller.host import ControllerHost
from server.desktop import hide_browser, pick_region, restore_window


class MimicMixin(ControllerHost):
    def mimic_payload(self) -> dict[str, Any]:
        """Retrato das gravações disponíveis e da escolha atual."""
        recordings = list_recordings()
        with self._lock:
            action = self.mimic_action
            recording = self.mimic_recording
            loop = bool(self.mimic_loop)
        if recording not in recordings:
            recording = recordings[0] if recordings else None
        return {
            "action": action,
            "recording": recording,
            "loop": loop,
            "recordings": recordings,
            "recordings_dir": str(cfg.MIMIC_RECORDINGS_DIR),
            "reactions": load_reactions(),
            "max_reactions": int(cfg.MIMIC_REACTIONS_MAX),
        }

    def set_mimic(
        self,
        action: str,
        recording: str | None,
        loop: bool | None = None,
    ) -> dict[str, Any]:
        """Define se a próxima execução grava ou reproduz e qual arquivo usar."""
        action = str(action)
        if action not in ("record", "play"):
            raise ControllerError("Escolha 'record' ou 'play' para o mímico.")
        with self._lock:
            self._ensure_stopped("Não dá para trocar o mímico com o bot em execução.")
        if action == "play":
            recordings = list_recordings()
            if recording not in recordings:
                raise ControllerError("Escolha uma gravação existente para reproduzir.")
        with self._lock:
            self.mimic_action = action
            if recording is not None:
                self.mimic_recording = recording
            if loop is not None:
                self.mimic_loop = bool(loop)
        return self.state_payload()

    def delete_mimic_recording(self, recording: str) -> dict[str, Any]:
        """Exclui uma gravação salva e atualiza a seleção da interface."""
        with self._lock:
            self._ensure_stopped("Não dá para excluir gravações com o bot em execução.")

        if recording not in list_recordings():
            raise ControllerError("Gravação não encontrada.")
        try:
            deleted = delete_recording(recording)
        except (OSError, ValueError) as exc:
            raise ControllerError(f"Falha ao excluir a gravação: {exc}") from exc
        if not deleted:
            raise ControllerError("Gravação não encontrada.")

        with self._lock:
            if self.mimic_recording == recording:
                remaining = list_recordings()
                self.mimic_recording = remaining[0] if remaining else None
        self.log(f"[Mímico] Gravação excluída: {recording}\n")
        return self.state_payload()

    def pick_mimic_reaction(
        self, message: str, keys: list[str], behavior: str
    ) -> dict[str, Any]:
        """Recorta uma imagem da tela e a liga à reação informada."""
        try:
            normalize_reaction(message, keys, behavior)
            ensure_room()
        except (TypeError, ValueError) as exc:
            raise ControllerError(str(exc)) from exc
        with self._lock:
            self._ensure_stopped("Pare o bot antes de adicionar uma reação.")
            if self._picking_reaction:
                raise ControllerError("Já existe uma seleção de imagem em andamento.")
            self._picking_reaction = True
        try:
            # Captura própria: o mss pertence à thread desta requisição.
            from modules.capture.capture import ScreenCapture

            capture = ScreenCapture()
            hwnd = hide_browser()
            try:
                region = pick_region(capture.bounds, "region")
                crop = (
                    capture.grab(region)  # type: ignore[arg-type]
                    if region is not None and region[2] > 0 and region[3] > 0
                    else None
                )
            finally:
                restore_window(hwnd)
            if region is None:
                raise ControllerError("Seleção cancelada.")
            try:
                item = add_reaction(message, keys, behavior, crop)
            except (OSError, TypeError, ValueError) as exc:
                raise ControllerError(str(exc)) from exc
        finally:
            with self._lock:
                self._picking_reaction = False
        self.log(f"[Mímico] Reação adicionada: {describe(item)}\n")
        return self.state_payload()

    def remove_mimic_reaction(self, index: int) -> dict[str, Any]:
        """Remove uma reação e a imagem dela."""
        with self._lock:
            self._ensure_stopped("Pare o bot antes de remover uma reação.")
            try:
                removed = remove_reaction(index)
            except (OSError, ValueError) as exc:
                raise ControllerError(str(exc)) from exc
        self.log(f"[Mímico] Reação removida: {describe(removed)}\n")
        return self.state_payload()
