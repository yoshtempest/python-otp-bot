"""Modo Mímico: grava e reproduz mouse/teclado pela interface."""

from __future__ import annotations

from modules.bot.base import BotBase
from modules.bot.modes import BotMode
from modules.bot.states import State
from modules.mimic.player import MimicPlayer
from modules.mimic.recorder import MimicRecorder
from modules.mimic.storage import load_recording, recording_path, save_recording


class MimicModeMixin(BotBase):
    """Liga a gravação/reprodução ao F6 e ao ciclo de vida do bot."""

    def _handle_mimic(self) -> None:
        """Inicia a ação escolhida uma única vez por ativação."""
        if self.mode is not BotMode.MIMIC:
            self.state = State.COMBAT
            return
        if self._mimic_started:
            return
        self._mimic_started = True
        if str(self.mimic_action) == "play":
            self._mimic_start_playback()
        else:
            self._mimic_start_recording()

    def _mimic_start_recording(self) -> None:
        """Começa a observar mouse e teclado em segundo plano."""
        recorder = MimicRecorder()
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

        player = MimicPlayer(
            events,
            should_continue=self._can_work,
            on_finished=self._mimic_finished,
        )
        self._mimic_player = player
        player.start()
        print(
            f"\n[Mímico] Reproduzindo {name} ({len(events)} evento(s)). "
            "F6 pausa."
        )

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

        player = self._mimic_player
        self._mimic_player = None
        if player is not None:
            player.stop()

        self._mimic_started = False

    def _mimic_finished(self, completed: bool) -> None:
        """Chamado pela thread de reprodução quando a sequência termina."""
        self._mimic_player = None
        self._mimic_started = False
        self.running.clear()
        if completed:
            print("\n[Mímico] Reprodução concluída. F6 reproduz novamente.")
        else:
            print("\n[Mímico] Reprodução encerrada; bot pausado.")

    def _mimic_print_instructions(self) -> None:
        """Resumo do modo no console/interface."""
        action = "reproduzir" if str(self.mimic_action) == "play" else "gravar"
        print(f"Ação escolhida: {action}.")
        if str(self.mimic_action) == "play":
            name = self.mimic_recording or "(nenhuma)"
            print(f"Gravação: {name}")
            if self.mimic_recording:
                print(f"Arquivo: {recording_path(self.mimic_recording)}")
        else:
            print("Os eventos são salvos ao pausar com F6.")
        print("F6: iniciar/pausar | ESC: encerrar")
