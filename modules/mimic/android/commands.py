"""Comandos e descoberta do dispositivo ADB."""

from __future__ import annotations

import os
import subprocess

ADB_TIMEOUT = 15.0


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
