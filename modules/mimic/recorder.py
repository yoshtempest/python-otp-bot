"""Gravação global de mouse e teclado usada pelo modo Mímico."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from typing import Any

from pynput import keyboard as pynput_keyboard
from pynput import mouse as pynput_mouse

from modules.mimic.events import ignored_key, serialize_button, serialize_key


class MimicRecorder:
    """Escuta o mouse/teclado e acumula eventos com o atraso em milissegundos."""

    def __init__(self, should_pause: Callable[[], bool] | None = None) -> None:
        self._lock = threading.RLock()
        self._should_pause = should_pause
        self._events: list[dict[str, Any]] = []
        self._last_event_at = 0.0
        self._paused_at: float | None = None
        self._active = False
        self._mouse_listener: pynput_mouse.Listener | None = None
        self._keyboard_listener: pynput_keyboard.Listener | None = None

    @property
    def active(self) -> bool:
        with self._lock:
            return self._active

    def start(self) -> None:
        """Começa a observar os eventos globais."""
        with self._lock:
            if self._active:
                return
            self._events = []
            self._last_event_at = time.perf_counter()
            self._paused_at = None
            self._active = True

        self._mouse_listener = pynput_mouse.Listener(
            on_move=self._on_move,
            on_click=self._on_click,
            on_scroll=self._on_scroll,
        )
        self._keyboard_listener = pynput_keyboard.Listener(
            on_press=self._on_key_press,
            on_release=self._on_key_release,
        )
        self._mouse_listener.start()
        self._keyboard_listener.start()

    def stop(self) -> list[dict[str, Any]]:
        """Para a observação e devolve os eventos gravados."""
        with self._lock:
            self._active = False
            events = list(self._events)

        for listener in (self._mouse_listener, self._keyboard_listener):
            if listener is not None:
                listener.stop()
        self._mouse_listener = None
        self._keyboard_listener = None
        return events

    def _record(self, event_type: str, **data: Any) -> None:
        with self._lock:
            if not self._active:
                return
            now = time.perf_counter()
            # Durante uma pausa de prioridade (captcha/ação exclusiva) o modo
            # não grava os eventos gerados pelo próprio bot.
            if self._should_pause is not None and self._should_pause():
                if self._paused_at is None:
                    self._paused_at = now
                return
            if self._paused_at is not None:
                self._last_event_at += max(0.0, now - self._paused_at)
                self._paused_at = None
            delay = (now - self._last_event_at) * 1000
            self._last_event_at = now
            self._events.append({"type": event_type, "delay": delay, **data})

    def _on_move(self, x: int, y: int) -> None:
        self._record("move", x=int(x), y=int(y))

    def _on_click(self, x: int, y: int, button: object, pressed: bool) -> None:
        self._record(
            "click",
            x=int(x),
            y=int(y),
            button=serialize_button(button),
            pressed=bool(pressed),
        )

    def _on_scroll(self, x: int, y: int, dx: int, dy: int) -> None:
        self._record("scroll", x=int(x), y=int(y), dx=int(dx), dy=int(dy))

    def _on_key_press(self, key: object) -> None:
        if ignored_key(key):
            return
        serialized = serialize_key(key)
        if serialized is not None:
            self._record("key", key=serialized, pressed=True)

    def _on_key_release(self, key: object) -> None:
        if ignored_key(key):
            return
        serialized = serialize_key(key)
        if serialized is not None:
            self._record("key", key=serialized, pressed=False)
