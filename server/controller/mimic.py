"""Escolha da ação e da gravação do modo Mímico."""

from __future__ import annotations

from typing import Any

import config as cfg
from modules.mimic.storage import list_recordings
from server.controller.errors import ControllerError


class MimicMixin:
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
