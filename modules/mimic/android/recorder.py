"""Gravação de toques pelo ``getevent`` do Android."""

from __future__ import annotations

import subprocess
import threading
import time
from collections.abc import Callable
from typing import Any

from modules.mimic.android.commands import adb_command
from modules.mimic.android.input_parser import (
    ABS_MT_POSITION_X,
    ABS_MT_POSITION_Y,
    ABS_MT_SLOT,
    ABS_MT_TRACKING_ID,
    ABS_X,
    ABS_Y,
    BTN_TOUCH,
    EV_ABS,
    EV_KEY,
    TOUCH_KEY_CODES,
    TRACKING_NONE,
    TouchDevice,
    find_touch_device,
    map_coordinate,
    parse_getevent_line,
    screen_size,
)


class AndroidAdbRecorder:
    """Grava toques e teclas pelo ``getevent`` do Android."""

    def __init__(self, on_log: Callable[[str], None] | None = None) -> None:
        self._on_log = on_log or (lambda _text: None)
        self._lock = threading.RLock()
        self._events: list[dict[str, Any]] = []
        self._last_emit_at: float | None = None
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._process: subprocess.Popen[str] | None = None
        self._device: TouchDevice | None = None
        self._screen: tuple[int, int] = (0, 0)

    @property
    def active(self) -> bool:
        thread = self._thread
        return thread is not None and thread.is_alive()

    def start(self) -> None:
        """Descobre o touchscreen e começa a ler eventos em uma thread."""
        if self.active:
            return
        self._device = find_touch_device()
        self._screen = screen_size()
        with self._lock:
            self._events = []
            self._last_emit_at = None
        self._stop.clear()
        self._process = subprocess.Popen(
            adb_command("shell", "getevent", "-t", self._device.path),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            encoding="utf-8",
            errors="replace",
        )
        self._thread = threading.Thread(
            target=self._read_loop,
            name="android-mimic-recorder",
            daemon=True,
        )
        self._thread.start()
        self._on_log(
            f"Gravando em {self._device.path} ({self._device.name or 'touchscreen'}) "
            f"{self._screen[0]}x{self._screen[1]}."
        )

    def stop(self) -> list[dict[str, Any]]:
        """Para o getevent e devolve os eventos gravados."""
        self._stop.set()
        process = self._process
        self._process = None
        if process is not None:
            try:
                process.terminate()
            except OSError:
                pass
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
        thread = self._thread
        self._thread = None
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2)
        with self._lock:
            return list(self._events)

    def _emit(self, event: dict[str, Any], timestamp: float) -> None:
        with self._lock:
            delay = (
                0.0
                if self._last_emit_at is None
                else max(0.0, (timestamp - self._last_emit_at) * 1000)
            )
            self._last_emit_at = timestamp
            self._events.append({"type": event.pop("type"), "delay": delay, **event})

    def _point(self, x: int | None, y: int | None) -> tuple[int, int] | None:
        if self._device is None or x is None or y is None:
            return None
        width, height = self._screen
        return (
            map_coordinate(x, self._device.x_min, self._device.x_max, width),
            map_coordinate(y, self._device.y_min, self._device.y_max, height),
        )

    def _finish_slot(
        self,
        slots: dict[int, dict[str, Any]],
        slot: int,
        timestamp: float,
        last_position: dict[int, tuple[int | None, int | None]],
    ) -> None:
        data = slots.pop(slot, None)
        last_position.pop(slot, None)
        if data is None:
            return
        start = self._point(data.get("x0"), data.get("y0"))
        end = self._point(
            data.get("x") if data.get("x") is not None else data.get("x0"),
            data.get("y") if data.get("y") is not None else data.get("y0"),
        )
        if start is None or end is None:
            return
        duration = max(0, int((timestamp - float(data.get("start", timestamp))) * 1000))
        self._emit(
            {
                "type": "touch",
                "x": start[0],
                "y": start[1],
                "end_x": end[0],
                "end_y": end[1],
                "duration": duration,
            },
            timestamp,
        )

    def _read_loop(self) -> None:
        process = self._process
        if process is None or process.stdout is None:
            return

        slots: dict[int, dict[str, Any]] = {}
        last_position: dict[int, tuple[int | None, int | None]] = {}
        current_slot = 0
        last_timestamp = time.monotonic()

        try:
            for line in process.stdout:
                if self._stop.is_set():
                    break
                parsed = parse_getevent_line(line)
                if parsed is None:
                    continue
                timestamp, event_type, code, value = parsed
                last_timestamp = timestamp

                if event_type == EV_ABS:
                    if code == ABS_MT_SLOT:
                        current_slot = value
                    elif code == ABS_MT_TRACKING_ID:
                        if value == TRACKING_NONE:
                            self._finish_slot(slots, current_slot, timestamp, last_position)
                        else:
                            previous = last_position.get(current_slot, (None, None))
                            slots[current_slot] = {
                                "start": timestamp,
                                "x0": previous[0],
                                "y0": previous[1],
                                "x": previous[0],
                                "y": previous[1],
                            }
                    elif code in (ABS_MT_POSITION_X, ABS_X):
                        _, y = last_position.get(current_slot, (None, None))
                        last_position[current_slot] = (value, y)
                        if current_slot in slots:
                            slots[current_slot]["x"] = value
                            if slots[current_slot]["x0"] is None:
                                slots[current_slot]["x0"] = value
                    elif code in (ABS_MT_POSITION_Y, ABS_Y):
                        x, _ = last_position.get(current_slot, (None, None))
                        last_position[current_slot] = (x, value)
                        if current_slot in slots:
                            slots[current_slot]["y"] = value
                            if slots[current_slot]["y0"] is None:
                                slots[current_slot]["y0"] = value
                elif event_type == EV_KEY:
                    if code == BTN_TOUCH:
                        if value == 0:
                            for slot in list(slots):
                                self._finish_slot(slots, slot, timestamp, last_position)
                        elif not slots:
                            previous = last_position.get(0, (None, None))
                            slots[0] = {
                                "start": timestamp,
                                "x0": previous[0],
                                "y0": previous[1],
                                "x": previous[0],
                                "y": previous[1],
                            }
                    elif code not in TOUCH_KEY_CODES and value == 1:
                        self._emit(
                            {"type": "android_key", "code": int(code), "pressed": True},
                            timestamp,
                        )
        finally:
            for slot in list(slots):
                self._finish_slot(slots, slot, last_timestamp, last_position)
