"""Reprodução de gravações no Android usando ``input`` do adb."""

from __future__ import annotations

import shlex
import threading
import time
from collections.abc import Callable
from typing import Any

from modules.mimic.android.commands import ADB_TIMEOUT, run_adb

WAIT_SLICE = 0.01
PLAYER_JOIN_TIMEOUT = 2.0

_SPECIAL_KEYS = {
    "space": 62,
    "enter": 66,
    "esc": 111,
    "tab": 61,
    "backspace": 67,
    "delete": 112,
    "up": 19,
    "down": 20,
    "left": 21,
    "right": 22,
    "home": 3,
    "end": 123,
    "page_up": 92,
    "page_down": 93,
    "shift": 59,
    "ctrl": 113,
    "alt": 57,
}


class AndroidAdbPlayer:
    """Reproduz uma gravação enviando comandos ``input`` pelo adb."""

    def __init__(
        self,
        events: list[dict[str, Any]],
        should_continue: Callable[[], bool],
        on_finished: Callable[[bool], None] | None = None,
        on_log: Callable[[str], None] | None = None,
    ) -> None:
        self._events = list(events)
        self._should_continue = should_continue
        self._on_finished = on_finished
        self._on_log = on_log or (lambda _text: None)
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._pending_click: tuple[int, int, float] | None = None

    @property
    def active(self) -> bool:
        thread = self._thread
        return thread is not None and thread.is_alive()

    def start(self) -> None:
        """Inicia a reprodução em uma thread separada."""
        if self.active:
            return
        self._thread = threading.Thread(
            target=self._run,
            name="android-mimic-player",
            daemon=True,
        )
        self._thread.start()

    def stop(self, timeout: float = PLAYER_JOIN_TIMEOUT) -> None:
        """Interrompe a reprodução e espera a thread sair."""
        self._stop.set()
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=timeout)

    def _can_continue(self) -> bool:
        return not self._stop.is_set() and self._should_continue()

    def _wait(self, seconds: float) -> bool:
        end = time.perf_counter() + max(0.0, seconds)
        while True:
            if not self._can_continue():
                return False
            remaining = end - time.perf_counter()
            if remaining <= 0:
                return True
            time.sleep(min(remaining, WAIT_SLICE))

    def _touch(self, x1: int, y1: int, x2: int, y2: int, duration: int) -> None:
        distance = abs(x2 - x1) + abs(y2 - y1)
        if duration < 150 and distance < 20:
            run_adb("shell", "input", "tap", str(x1), str(y1))
            return
        run_adb(
            "shell",
            "input",
            "swipe",
            str(x1),
            str(y1),
            str(x2),
            str(y2),
            str(max(50, min(5000, duration))),
            timeout=ADB_TIMEOUT + 5,
        )

    def _keyevent(self, code: int) -> None:
        run_adb("shell", "input", "keyevent", str(code))

    def _text(self, text: str) -> None:
        if not text:
            return
        safe = text.replace(" ", "%s")
        run_adb("shell", f"input text {shlex.quote(safe)}")

    def _desktop_key(self, data: dict[str, Any]) -> None:
        kind = data.get("kind")
        value = data.get("value")
        if kind == "char":
            self._text(str(value))
            return
        if kind == "special":
            code = _SPECIAL_KEYS.get(str(value))
            if code is not None:
                self._keyevent(code)

    def _execute(self, event: dict[str, Any]) -> None:
        event_type = event.get("type")
        if event_type == "touch":
            self._touch(
                int(event["x"]),
                int(event["y"]),
                int(event.get("end_x", event["x"])),
                int(event.get("end_y", event["y"])),
                int(event.get("duration", 0)),
            )
        elif event_type == "android_key":
            if event.get("pressed", True):
                self._keyevent(int(event["code"]))
        elif event_type == "click":
            if event.get("pressed"):
                self._pending_click = (
                    int(event["x"]),
                    int(event["y"]),
                    time.perf_counter(),
                )
            elif self._pending_click is not None:
                x1, y1, started = self._pending_click
                self._pending_click = None
                duration = int((time.perf_counter() - started) * 1000)
                self._touch(x1, y1, int(event["x"]), int(event["y"]), duration)
        elif event_type == "key":
            if event.get("pressed"):
                self._desktop_key(event.get("key") or {})
        elif event_type == "scroll":
            dy = int(event.get("dy", 0))
            dx = int(event.get("dx", 0))
            if dy or dx:
                x = int(event["x"])
                y = int(event["y"])
                run_adb(
                    "shell",
                    "input",
                    "swipe",
                    str(x),
                    str(y),
                    str(x + dx * 30),
                    str(y - dy * 30),
                    "120",
                )

    def _run(self) -> None:
        target_time = time.perf_counter()
        finished = False
        try:
            self._on_log("Reproduzindo sequência...")
            for event in self._events:
                if not self._can_continue():
                    break
                target_time += float(event.get("delay", 0.0)) / 1000
                if not self._wait(target_time - time.perf_counter()):
                    break
                self._execute(event)
            else:
                finished = True
        except Exception as exc:  # noqa: BLE001 - adb pode falhar a qualquer momento
            self._on_log(f"Erro na reprodução: {exc}")
        finally:
            if not self._stop.is_set() and self._on_finished is not None:
                self._on_finished(finished)
