"""Entrada e gravação de eventos via ADB no Android/Termux.

O Android não expõe ``pynput``/``pyautogui``. Com a depuração sem fio ligada,
o próprio Termux conversa com o dispositivo por ``adb``: ``input`` envia toques
e ``getevent`` observa o touchscreen.
"""

from __future__ import annotations

import os
import re
import shlex
import subprocess
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

# Constantes do subsistema de entrada do Linux.
EV_KEY = 1
EV_ABS = 3
ABS_X = 0
ABS_Y = 1
ABS_MT_SLOT = 0x2F
ABS_MT_POSITION_X = 0x35
ABS_MT_POSITION_Y = 0x36
ABS_MT_TRACKING_ID = 0x39
BTN_TOUCH = 0x14A
TOUCH_KEY_CODES = {BTN_TOUCH, 0x145, 0x140}  # BTN_TOOL_FINGER, BTN_TOOL_PEN
TRACKING_NONE = 0xFFFFFFFF

WAIT_SLICE = 0.01
ADB_TIMEOUT = 15.0
PLAYER_JOIN_TIMEOUT = 2.0

_EVENT_LINE = re.compile(
    r"^\[\s*(\d+\.\d+)\]\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s*$"
)
_DEVICE_LINE = re.compile(r"add device \d+:\s+(/dev/input/event\d+)")
_NAME_LINE = re.compile(r'name:\s+"(.*)"')
_X_RANGE = re.compile(
    r"ABS_MT_POSITION_X\s*:\s*value\s+-?\d+,\s*min\s+(-?\d+),\s*max\s+(-?\d+)"
)
_Y_RANGE = re.compile(
    r"ABS_MT_POSITION_Y\s*:\s*value\s+-?\d+,\s*min\s+(-?\d+),\s*max\s+(-?\d+)"
)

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


def adb_bin() -> str:
    """Executável do adb (pode ser trocado por MIMIC_ADB)."""
    return os.environ.get("MIMIC_ADB", "adb")


def adb_serial() -> str | None:
    """Serial opcional quando há mais de um dispositivo conectado."""
    serial = os.environ.get("MIMIC_ADB_SERIAL", "").strip()
    return serial or None


def adb_command(*args: str) -> list[str]:
    """Monta o comando adb com o serial configurado."""
    command = [adb_bin()]
    serial = adb_serial()
    if serial:
        command.extend(["-s", serial])
    command.extend(args)
    return command


def run_adb(*args: str, timeout: float = ADB_TIMEOUT) -> subprocess.CompletedProcess[str]:
    """Executa um comando adb e devolve a saída (texto)."""
    return subprocess.run(
        adb_command(*args),
        capture_output=True,
        check=False,
        text=True,
        timeout=timeout,
        encoding="utf-8",
        errors="replace",
    )


def adb_devices() -> list[str]:
    """Lista os dispositivos conectados (vazio se o adb não estiver pronto)."""
    try:
        result = run_adb("devices")
    except (OSError, subprocess.SubprocessError):
        return []
    devices: list[str] = []
    for line in result.stdout.splitlines()[1:]:
        if "\tdevice" in line:
            devices.append(line.split("\t", 1)[0].strip())
    return devices


def adb_available() -> bool:
    """True quando existe pelo menos um dispositivo autorizado."""
    return bool(adb_devices())


@dataclass(frozen=True)
class TouchDevice:
    """Touchscreen descoberto pelo getevent."""

    path: str
    name: str
    x_min: int
    x_max: int
    y_min: int
    y_max: int


def _parse_touch_devices(text: str) -> list[TouchDevice]:
    """Interpreta a saída de ``getevent -lp``."""
    found: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    def flush() -> None:
        if current is None:
            return
        if current.get("x") is not None and current.get("y") is not None:
            found.append(current)

    for line in text.splitlines():
        match = _DEVICE_LINE.search(line)
        if match:
            flush()
            current = {"path": match.group(1), "name": "", "x": None, "y": None}
            continue
        if current is None:
            continue
        match = _NAME_LINE.search(line)
        if match:
            current["name"] = match.group(1)
            continue
        match = _X_RANGE.search(line)
        if match:
            current["x"] = (int(match.group(1)), int(match.group(2)))
            continue
        match = _Y_RANGE.search(line)
        if match:
            current["y"] = (int(match.group(1)), int(match.group(2)))
    flush()

    return [
        TouchDevice(
            path=item["path"],
            name=item["name"],
            x_min=item["x"][0],
            x_max=item["x"][1],
            y_min=item["y"][0],
            y_max=item["y"][1],
        )
        for item in found
    ]


def find_touch_device() -> TouchDevice:
    """Encontra o touchscreen principal (MIMIC_TOUCH_DEVICE força um caminho)."""
    try:
        result = run_adb("shell", "getevent", "-lp")
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(f"Falha ao executar getevent: {exc}") from exc

    devices = _parse_touch_devices(result.stdout)
    if not devices:
        raise RuntimeError(
            "Nenhum touchscreen legível pelo adb. Verifique a depuração sem fio."
        )

    forced = os.environ.get("MIMIC_TOUCH_DEVICE", "").strip()
    if forced:
        for device in devices:
            if device.path == forced:
                return device
        raise RuntimeError(f"Touchscreen {forced} não encontrado.")

    for device in devices:
        if "touch" in device.name.lower():
            return device
    return devices[0]


def screen_size() -> tuple[int, int]:
    """Resolução atual da tela (Override size vence Physical size)."""
    try:
        result = run_adb("shell", "wm", "size")
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(f"Falha ao ler o tamanho da tela: {exc}") from exc

    match = re.search(r"Override size:\s*(\d+)x(\d+)", result.stdout)
    if match is None:
        match = re.search(r"Physical size:\s*(\d+)x(\d+)", result.stdout)
    if match is None:
        raise RuntimeError("Não consegui descobrir a resolução da tela.")
    return int(match.group(1)), int(match.group(2))


def map_coordinate(value: int, low: int, high: int, size: int) -> int:
    """Converte a coordenada bruta do digitizer para pixels da tela."""
    if high <= low or size <= 1:
        return 0
    ratio = (value - low) / (high - low)
    return max(0, min(size - 1, round(ratio * (size - 1))))


def parse_getevent_line(line: str) -> tuple[float, int, int, int] | None:
    """Lê uma linha numérica de ``getevent -t``: (tempo, tipo, código, valor)."""
    match = _EVENT_LINE.match(line.strip())
    if match is None:
        return None
    return (
        float(match.group(1)),
        int(match.group(2), 16),
        int(match.group(3), 16),
        int(match.group(4), 16),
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
