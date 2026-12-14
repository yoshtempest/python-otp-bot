"""Leitura e gravação das sequências do mímico em JSON."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import config as cfg


def recordings_dir() -> Path:
    """Pasta compartilhada pelo mímico de console e pela interface."""
    path = Path(cfg.MIMIC_RECORDINGS_DIR)
    path.mkdir(parents=True, exist_ok=True)
    return path


def recording_path(name: str) -> Path:
    """Resolve um nome de gravação sem permitir sair da pasta."""
    clean = Path(str(name)).name
    if clean != str(name) or not clean.lower().endswith(".json"):
        raise ValueError("Nome de gravação inválido.")
    return recordings_dir() / clean


def list_recordings() -> list[str]:
    """Nomes das gravações, da mais recente para a mais antiga."""
    try:
        files = sorted(
            recordings_dir().glob("*.json"),
            key=lambda item: item.stat().st_mtime,
            reverse=True,
        )
    except OSError:
        return []
    return [item.name for item in files]


def load_recording(name: str) -> list[dict[str, Any]]:
    """Carrega os eventos de uma gravação existente."""
    path = recording_path(name)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise TypeError("A gravação não contém uma lista de eventos.")
    return [event for event in data if isinstance(event, dict)]


def save_recording(events: list[dict[str, Any]]) -> Path:
    """Salva uma nova gravação com data e hora no nome, sem sobrescrever."""
    base = datetime.now().strftime("recording_%Y%m%d_%H%M%S")
    path = recordings_dir() / f"{base}.json"
    suffix = 2
    while path.exists():
        path = recordings_dir() / f"{base}_{suffix}.json"
        suffix += 1
    path.write_text(
        json.dumps(events, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return path


def delete_recording(name: str) -> bool:
    """Exclui uma gravação; devolve False se ela não existia."""
    path = recording_path(name)
    try:
        path.unlink()
    except FileNotFoundError:
        return False
    return True
