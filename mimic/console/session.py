"""Sessão de console do Mímico (gravar/reproduzir com F6)."""

from __future__ import annotations

import threading
import time

from pynput import keyboard as pynput_keyboard

from modules.mimic.player import MimicPlayer
from modules.mimic.recorder import MimicRecorder
from modules.mimic.storage import load_recording, save_recording


class MimicSession:
    """Mantém o estado idle/recording/playing e os listeners do console."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._mode = "record"
        self._state = "idle"
        self._recording_name = ""
        self._action_started = threading.Event()
        self._recorder: MimicRecorder | None = None
        self._player: MimicPlayer | None = None
        self._hotkeys = pynput_keyboard.Listener(on_press=self._on_press)
        self._hotkeys.start()

    @property
    def state(self) -> str:
        with self._lock:
            return self._state

    def choose_record(self) -> None:
        with self._lock:
            self._mode = "record"

    def choose_play(self, recording: str) -> None:
        with self._lock:
            self._mode = "play"
            self._recording_name = recording

    def wait_for_action(self) -> None:
        """Bloqueia até o F6 iniciar a ação escolhida."""
        if self.state != "idle":
            return
        self._action_started.clear()
        self._action_started.wait()

    def wait_until_idle(self) -> None:
        """Acompanha a ação até ela terminar ou ser pausada."""
        while self.state != "idle":
            time.sleep(0.05)

    def close(self) -> None:
        """Encerra gravação/reprodução e solta o listener global."""
        with self._lock:
            if self._state == "recording":
                self._stop_recording()
            elif self._state == "playing":
                self._stop_playback()
        self._hotkeys.stop()

    def _on_press(self, key: object) -> None:
        if key != pynput_keyboard.Key.f6:
            return
        with self._lock:
            state = self._state
            mode = self._mode
        if state == "recording":
            self._stop_recording()
        elif state == "playing":
            self._stop_playback()
        elif state == "idle" and mode == "record":
            self._start_recording()
        elif state == "idle" and mode == "play":
            self._start_playback()

    def _start_recording(self) -> None:
        recorder = MimicRecorder()
        try:
            recorder.start()
        except Exception:
            recorder.stop()
            raise
        with self._lock:
            self._recorder = recorder
            self._state = "recording"
        self._action_started.set()
        print("\n[GRAVANDO] O mímico está observando suas ações.")
        print("F6 de novo para parar e salvar.")

    def _stop_recording(self) -> None:
        recorder = self._recorder
        self._recorder = None
        if recorder is None:
            return
        events = recorder.stop()
        path = save_recording(events)
        with self._lock:
            self._state = "idle"
        print(f"\n[GRAVAÇÃO SALVA] {path}")
        print(f"Total de eventos: {len(events)}")

    def _start_playback(self) -> None:
        with self._lock:
            name = self._recording_name
        try:
            events = load_recording(name)
        except (OSError, ValueError, TypeError) as exc:
            print(f"\nErro ao carregar gravação: {exc}")
            return
        if not events:
            print("\nA gravação está vazia.")
            return
        player = MimicPlayer(
            events,
            should_continue=lambda: self.state == "playing",
            on_finished=self._on_playback_finished,
        )
        with self._lock:
            self._player = player
            self._state = "playing"
        self._action_started.set()
        print(f"\n[REPRODUZINDO] {name} ({len(events)} evento(s)).")
        player.start()

    def _stop_playback(self) -> None:
        player = self._player
        self._player = None
        if player is not None:
            player.stop()
        with self._lock:
            self._state = "idle"

    def _on_playback_finished(self, _completed: bool) -> None:
        with self._lock:
            self._player = None
            self._state = "idle"
        print("[FINALIZADO] Reprodução encerrada.")
