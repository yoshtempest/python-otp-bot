"""Leitura do touchscreen: getevent, resolução e conversão de coordenadas."""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass
from typing import Any

from modules.mimic.android.commands import run_adb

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
