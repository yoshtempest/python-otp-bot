"""Música de fundo escolhida pelo usuário no controlador."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from server.controller.errors import ControllerError
from server.controller.host import ControllerHost
from server.desktop import pick_audio_file


class MusicMixin(ControllerHost):
    def music_payload(self) -> dict[str, Any]:
        """Retrato da música escolhida (nome e disponibilidade do arquivo)."""
        with self._lock:
            return self.music.snapshot()

    def _refresh_bot_music(self) -> None:
        """Aplica a música nova imediatamente se o bot estiver ativo."""
        bot = self.bot
        if bot is None:
            return
        refresh = getattr(bot, "refresh_background_music", None)
        if refresh is None:
            return
        try:
            refresh()
        except Exception as exc:  # noqa: BLE001 - áudio nunca derruba o bot
            self.log(f"[Música] Falha ao atualizar a música de fundo: {exc}\n")

    def _publish_music(self) -> dict[str, Any]:
        self._refresh_bot_music()
        state = self.state_payload()
        self.publish({"type": "status", "state": state})
        return state

    def pick_music(self) -> dict[str, Any]:
        """Abre o seletor de arquivos na pasta Downloads e salva o escolhido."""
        with self._lock:
            if self._picking_music:
                raise ControllerError("Já existe uma seleção de música em andamento.")
            self._picking_music = True
        try:
            try:
                selected = pick_audio_file()
            except Exception as exc:  # falha de Tk/diálogo
                raise ControllerError(
                    f"Não foi possível abrir o seletor de arquivos: {exc}"
                ) from exc
        finally:
            with self._lock:
                self._picking_music = False
        if selected is None:
            state = self.state_payload()
            return {**state, "cancelled": True}
        self.music.set_path(selected)
        state = self._publish_music()
        self.log(f"[Música] Música de fundo definida: {Path(selected).name}\n")
        return state

    def clear_music(self) -> dict[str, Any]:
        """Remove a música de fundo; o bot deixa de tocar ao ativar."""
        self.music.clear()
        state = self._publish_music()
        self.log("[Música] Música de fundo removida.\n")
        return state
