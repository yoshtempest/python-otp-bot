"""Estado compartilhado do servidor mobile do Mímico."""

from __future__ import annotations

import threading
import time
from collections import deque
from typing import Any

from modules.mimic.android import (
    AndroidAdbPlayer,
    AndroidAdbRecorder,
    adb_available,
)
from modules.mimic.storage import list_recordings, load_recording, save_recording

RECORD_COUNTDOWN = 3.0


def _drop_stop_tap(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Remove o toque no botão 'Parar', que o getevent grava antes do stop."""
    if not events:
        return events
    last = events[-1]
    if last.get("type") != "touch":
        return events
    if int(last.get("duration", 0)) > 350:
        return events
    distance = abs(int(last.get("end_x", 0)) - int(last.get("x", 0)))
    distance += abs(int(last.get("end_y", 0)) - int(last.get("y", 0)))
    return events[:-1] if distance <= 30 else events


class MobileMimic:
    """Estado compartilhado entre o servidor HTTP e o adb."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._log: deque[str] = deque(maxlen=600)
        self._recorder: AndroidAdbRecorder | None = None
        self._player: AndroidAdbPlayer | None = None
        self._last_recording: str | None = None
        self._adb_checked_at = 0.0
        self._adb_ok = False

    def log(self, text: str) -> None:
        line = str(text).rstrip() + "\n"
        with self._lock:
            self._log.append(line)
        print(line, end="", flush=True)

    def _adb_ready(self, force: bool = False) -> bool:
        now = time.monotonic()
        with self._lock:
            if not force and now - self._adb_checked_at < 2.0:
                return self._adb_ok
        try:
            ready = adb_available()
        except Exception:  # noqa: BLE001 - adb ausente/instável
            ready = False
        with self._lock:
            self._adb_checked_at = now
            self._adb_ok = ready
        return ready

    def _require_adb(self) -> None:
        if not self._adb_ready(force=True):
            raise RuntimeError(
                "ADB sem dispositivo. Rode `pkg install android-tools`, ative a "
                "depuração sem fio e faça `adb pair` + `adb connect 127.0.0.1:PORTA`."
            )

    def state(self) -> dict[str, Any]:
        """Retrato consumido pela página mobile."""
        adb = self._adb_ready()
        with self._lock:
            recorder = self._recorder
            player = self._player
            return {
                "adb": adb,
                "recording": bool(recorder is not None and recorder.active),
                "playing": bool(player is not None and player.active),
                "recordings": list_recordings(),
                "last_recording": self._last_recording,
                "log": "".join(self._log),
            }

    def start_recording(self) -> None:
        """Começa a gravar toques/teclas do Android."""
        with self._lock:
            if self._recorder is not None or self._player is not None:
                raise RuntimeError("Já existe uma gravação ou reprodução em andamento.")
        self._require_adb()
        self.log(f"Gravando em {RECORD_COUNTDOWN:g}s… troque para o jogo agora.")
        time.sleep(RECORD_COUNTDOWN)
        recorder = AndroidAdbRecorder(on_log=self.log)
        recorder.start()
        with self._lock:
            self._recorder = recorder

    def stop_recording(self) -> None:
        """Encerra a gravação e salva o JSON."""
        with self._lock:
            recorder = self._recorder
            self._recorder = None
        if recorder is None:
            return
        events = _drop_stop_tap(recorder.stop())
        path = save_recording(events)
        self._last_recording = path.name
        self.log(f"Gravação salva: {path.name} ({len(events)} evento(s)).")

    def play(self, recording: str | None) -> None:
        """Reproduz uma gravação escolhida."""
        if not recording:
            raise RuntimeError("Escolha uma gravação.")
        with self._lock:
            if self._recorder is not None or self._player is not None:
                raise RuntimeError("Já existe uma gravação ou reprodução em andamento.")
        self._require_adb()
        events = load_recording(recording)
        if not events:
            raise RuntimeError("A gravação está vazia.")
        player = AndroidAdbPlayer(
            events,
            should_continue=lambda: True,
            on_finished=self._player_finished,
            on_log=self.log,
        )
        with self._lock:
            self._player = player
        player.start()
        self.log(f"Reproduzindo {recording} ({len(events)} evento(s)).")

    def _player_finished(self, completed: bool) -> None:
        with self._lock:
            self._player = None
        self.log("Reprodução concluída." if completed else "Reprodução encerrada.")

    def stop(self) -> None:
        """Para gravação (salvando) e reprodução."""
        with self._lock:
            recorder = self._recorder
            self._recorder = None
            player = self._player
            self._player = None
        if recorder is not None:
            events = _drop_stop_tap(recorder.stop())
            path = save_recording(events)
            self._last_recording = path.name
            self.log(f"Gravação salva: {path.name} ({len(events)} evento(s)).")
        if player is not None:
            player.stop()
            self.log("Reprodução interrompida.")
