"""Início e fim da reprodução combinada do Megazord."""

from __future__ import annotations

from modules.bot.base import BotBase
from modules.bot.modes import BotMode
from modules.mimic.player import MimicPlayer
from modules.mimic.storage import load_recording


class MegazordPlaybackMixin(BotBase):
    """Carrega a gravação e coordena as threads do Megazord."""

    def _megazord_start(self) -> None:
        """Valida a gravação, sobe as threads e inicia o Mímico."""
        name = self.mimic_recording
        if str(self.mimic_action) != "play":
            print(
                "\n[Megazord] A ação do Mímico é sempre reproduzir; "
                "a opção Gravar é ignorada neste modo."
            )
        if not name:
            print("\n[Megazord] Nenhuma gravação do Mímico escolhida na interface.")
            self._pause()
            return
        try:
            events = load_recording(name)
        except (OSError, ValueError, TypeError) as exc:
            print(f"\n[Megazord] Falha ao abrir {name}: {exc}")
            self._pause()
            return
        if not events:
            print(f"\n[Megazord] A gravação {name} está vazia.")
            self._pause()
            return

        self._megazord_start_workers()
        player = MimicPlayer(
            events,
            should_continue=self._is_active,
            on_finished=self._megazord_finished,
            loop=bool(self.mimic_loop),
            on_event=self._megazord_on_event,
            should_pause=lambda: self._mode_gate_blocked(BotMode.MEGAZORD),
        )
        self._megazord_player = player
        player.start()
        print(
            f"\n[Megazord] Reproduzindo {name} ({len(events)} evento(s)) "
            f"com loop {'ligado' if self.mimic_loop else 'desligado'}; "
            "O mais honrado ativo."
        )

    def _megazord_finished(self, completed: bool) -> None:
        """Chamado pela thread do Mímico quando a reprodução termina."""
        self._megazord_player = None
        self._megazord_stop_workers()
        if len(self.active_modes) <= 1:
            self._megazord_started = False
            self.running.clear()
        if completed:
            print("\n[Megazord] Reprodução concluída; bot pausado.")
        else:
            print("\n[Megazord] Reprodução encerrada; bot pausado.")

    def _megazord_stop(self) -> None:
        """Encerra o Mímico e todas as threads auxiliares."""
        player = self._megazord_player
        self._megazord_player = None
        if player is not None:
            player.stop()
        self._megazord_stop_workers()
        self._megazord_started = False
