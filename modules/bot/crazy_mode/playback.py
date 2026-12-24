"""Reprodução da gravação no modo Crazy."""

from __future__ import annotations

from modules.bot.base import BotBase
from modules.bot.modes import BotMode
from modules.mimic.crazy import CrazyTransform
from modules.mimic.player import MimicPlayer
from modules.mimic.storage import load_recording


class CrazyPlaybackMixin(BotBase):
    """Aplica as regras do Crazy sobre o player do Mímico."""

    def _crazy_start(self) -> None:
        """Carrega a gravação e inicia o player com as regras."""
        name = self.mimic_recording
        if not name:
            print("\n[Crazy] Nenhuma gravação do Mímico escolhida na interface.")
            self._pause()
            return
        try:
            events = load_recording(name)
        except (OSError, ValueError, TypeError) as exc:
            print(f"\n[Crazy] Falha ao abrir {name}: {exc}")
            self._pause()
            return
        if not events:
            print(f"\n[Crazy] A gravação {name} está vazia.")
            self._pause()
            return

        transform = CrazyTransform(list(self.crazy_rules))
        player = MimicPlayer(
            events,
            should_continue=self._is_active,
            on_finished=self._crazy_finished,
            loop=bool(self.mimic_loop),
            event_processor=transform,
            should_pause=lambda: self._mode_gate_blocked(BotMode.CRAZY),
        )
        self._crazy_player = player
        player.start()
        print(
            f"\n[Crazy] Reproduzindo {name} ({len(events)} evento(s)); "
            f"{len(self.crazy_rules)} regra(s); loop "
            f"{'ligado' if self.mimic_loop else 'desligado'}."
        )

    def _crazy_stop(self) -> None:
        """Encerra a reprodução do Crazy."""
        player = self._crazy_player
        self._crazy_player = None
        if player is not None:
            player.stop()
        self._crazy_started = False

    def _crazy_finished(self, completed: bool) -> None:
        """Chamado quando a reprodução termina (fora do loop)."""
        self._crazy_player = None
        if len(self.active_modes) <= 1:
            self._crazy_started = False
            self.running.clear()
        if completed:
            print("\n[Crazy] Reprodução concluída. F6 reproduz novamente.")
        else:
            print("\n[Crazy] Reprodução encerrada; bot pausado.")
