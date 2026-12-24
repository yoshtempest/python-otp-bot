"""Perfil e XP do usuário no controlador."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from server.controller.host import ControllerHost


class ProfileMixin(ControllerHost):
    def profile_payload(self) -> dict[str, Any]:
        """Retrato atual do perfil (apelido, nível e XP)."""
        return self.profile.snapshot()

    def update_nickname(self, nickname: str) -> dict[str, Any]:
        """Troca o apelido e publica o estado atualizado."""
        self.profile.set_nickname(nickname)
        state = self.state_payload()
        self.publish({"type": "status", "state": state})
        return state

    def update_avatar(self, image: str) -> dict[str, Any]:
        """Troca a foto de perfil e publica o estado atualizado."""
        self.profile.set_avatar(image)
        state = self.state_payload()
        self.publish({"type": "status", "state": state})
        return state

    def profile_avatar_path(self) -> Path | None:
        """Caminho do PNG da foto ou None quando ainda não existe."""
        return self.profile.avatar_path()
