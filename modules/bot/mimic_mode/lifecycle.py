"""Início e fim da gravação/reprodução do Mímico."""

from __future__ import annotations

from modules.bot.base import BotBase
from modules.bot.modes import BotMode
from modules.mimic.player import MimicPlayer
from modules.mimic.reactions import ReactionWatcher, load_reactions
from modules.mimic.recorder import MimicRecorder
from modules.mimic.storage import load_recording, save_recording


class MimicLifecycleMixin(BotBase):
    """Cria e encerra os objetos de gravação e reprodução."""

    def _mimic_start_recording(self) -> None:
        """Começa a observar mouse e teclado em segundo plano."""
        recorder = MimicRecorder(
            should_pause=lambda: self._mode_gate_blocked(BotMode.MIMIC)
        )
        try:
            recorder.start()
        except Exception:
            recorder.stop()
            raise
        self._mimic_recorder = recorder
        print(
            "\n[Mímico] Gravando mouse e teclado. "
            "Pressione F6 para parar e salvar a gravação."
        )

    def _mimic_start_playback(self) -> None:
        """Carrega a gravação escolhida e começa a reproduzi-la."""
        name = self.mimic_recording
        if not name:
            print("\n[Mímico] Nenhuma gravação escolhida na interface.")
            self._pause()
            return
        try:
            events = load_recording(name)
        except (OSError, ValueError, TypeError) as exc:
            print(f"\n[Mímico] Falha ao abrir {name}: {exc}")
            self._pause()
            return
        if not events:
            print(f"\n[Mímico] A gravação {name} está vazia.")
            self._pause()
            return

        reactions = load_reactions()
        watcher = ReactionWatcher(
            reactions,
            can_act=lambda: self._is_active()
            and not self._mode_gate_blocked(BotMode.MIMIC),
        )
        self._mimic_watcher = watcher
        player = MimicPlayer(
            events,
            should_continue=self._is_active,
            on_finished=self._mimic_finished,
            loop=bool(getattr(self, "mimic_loop", False)),
            should_pause=lambda: watcher.holding
            or self._mode_gate_blocked(BotMode.MIMIC),
        )
        self._mimic_player = player
        player.start()
        watcher.start()
        print(
            f"\n[Mímico] Reproduzindo {name} ({len(events)} evento(s)). "
            "F6 pausa."
        )
        if reactions:
            print(f"[Mímico] {len(reactions)} reação(ões) por imagem ativa(s).")

    def _mimic_stop(self) -> None:
        """Encerra a gravação (salvando) ou a reprodução em andamento."""
        recorder = self._mimic_recorder
        self._mimic_recorder = None
        if recorder is not None:
            events = recorder.stop()
            try:
                path = save_recording(events)
                print(
                    f"\n[Mímico] Gravação salva em {path} "
                    f"({len(events)} evento(s))."
                )
            except OSError as exc:
                print(f"\n[Mímico] Falha ao salvar a gravação: {exc}")

        watcher = self._mimic_watcher
        self._mimic_watcher = None
        if watcher is not None:
            watcher.stop()
        player = self._mimic_player
        self._mimic_player = None
        if player is not None:
            player.stop()

        self._mimic_started = False

    def _mimic_finished(self, completed: bool) -> None:
        """Chamado pela thread de reprodução quando a sequência termina."""
        self._mimic_player = None
        watcher = self._mimic_watcher
        self._mimic_watcher = None
        if watcher is not None:
            watcher.stop()
        if len(self.active_modes) <= 1:
            self._mimic_started = False
            self.running.clear()
        if completed:
            print("\n[Mímico] Reprodução concluída. F6 reproduz novamente.")
        else:
            print("\n[Mímico] Reprodução encerrada; bot pausado.")
