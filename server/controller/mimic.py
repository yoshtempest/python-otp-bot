"""Escolha da ação e da gravação do modo Mímico."""

from __future__ import annotations

from typing import Any

import config as cfg
from modules.mimic.storage import delete_recording, list_recordings
from server.controller.errors import ControllerError
from server.controller.host import ControllerHost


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
