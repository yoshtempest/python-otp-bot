"""Música de fundo escolhida pelo usuário.

O arquivo escolhido é referenciado por caminho absoluto em ``music.json``
(metadado local ignorado pelo Git); nenhum áudio é copiado para o projeto.
A reprodução em si fica em ``modules/sounds.py``.
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
MUSIC_FILE = ROOT / "music.json"

SUPPORTED_MUSIC_EXTENSIONS = (".mp3", ".m4a")
MUSIC_FILETYPES = (
    ("Músicas suportadas (MP3, M4A)", "*.mp3 *.m4a"),
    ("MP3", "*.mp3"),
    ("M4A", "*.m4a"),
)


class MusicError(ValueError):
    """Erro esperado ao validar ou salvar a música escolhida."""


def downloads_dir() -> Path:
    """Pasta Downloads do usuário, com a pasta pessoal como alternativa."""
    home = Path.home()
    downloads = home / "Downloads"
    try:
        if downloads.is_dir():
            return downloads
    except OSError:
        pass
    return home


class MusicStore:
    """Guarda o caminho da música de fundo com acesso seguro entre threads."""

    def __init__(self, music_file: Path | None = None) -> None:
        self._lock = threading.RLock()
        self._music_file = Path(music_file) if music_file else MUSIC_FILE
        self._path: Path | None = None
        self._load()

    def _load(self) -> None:
        if not self._music_file.is_file():
            return
        try:
            data = json.loads(self._music_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if not isinstance(data, dict):
            return
        raw = data.get("path")
        if not isinstance(raw, str) or not raw.strip():
            return
        path = Path(raw).expanduser()
        if path.suffix.lower() in SUPPORTED_MUSIC_EXTENSIONS:
            self._path = path

    def _save_locked(self) -> None:
        self._music_file.parent.mkdir(parents=True, exist_ok=True)
        data = {"path": str(self._path) if self._path is not None else None}
        temp = self._music_file.with_name(self._music_file.name + ".tmp")
        temp.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temp.replace(self._music_file)

    def configured_path(self) -> Path | None:
        """Caminho salvo, mesmo que o arquivo não exista mais."""
        with self._lock:
            return self._path

    def path(self) -> Path | None:
        """Caminho salvo apenas se o arquivo ainda existir e for suportado."""
        with self._lock:
            path = self._path
        if path is None or path.suffix.lower() not in SUPPORTED_MUSIC_EXTENSIONS:
            return None
        try:
            return path if path.is_file() else None
        except OSError:
            return None

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            path = self._path
        if path is None:
            return {"path": None, "name": None, "available": False}
        try:
            available = path.is_file()
        except OSError:
            available = False
        return {
            "path": str(path),
            "name": path.name,
            "available": available,
        }

    def set_path(self, value: str | os.PathLike[str]) -> dict[str, Any]:
        """Valida e salva um arquivo .mp3 ou .m4a existente."""
        try:
            path = Path(value).expanduser()
        except (TypeError, ValueError, OSError) as exc:
            raise MusicError("Informe um arquivo de música válido.") from exc
        if not str(value).strip():
            raise MusicError("Informe um arquivo de música válido.")
        if path.suffix.lower() not in SUPPORTED_MUSIC_EXTENSIONS:
            raise MusicError("Escolha um arquivo .mp3 ou .m4a.")
        try:
            if not path.is_file():
                raise MusicError("Arquivo de música não encontrado.")
            path = path.resolve()
        except OSError as exc:
            raise MusicError("Arquivo de música não encontrado.") from exc
        with self._lock:
            previous = self._path
            self._path = path
            try:
                self._save_locked()
            except OSError as exc:
                self._path = previous
                raise MusicError(f"Não foi possível salvar a música: {exc}") from exc
            return self.snapshot()

    def clear(self) -> dict[str, Any]:
        """Remove a música escolhida; sem música o bot não toca fundo."""
        with self._lock:
            if self._path is not None:
                previous = self._path
                self._path = None
                try:
                    self._save_locked()
                except OSError as exc:
                    self._path = previous
                    raise MusicError(f"Não foi possível remover a música: {exc}") from exc
            return self.snapshot()


MUSIC = MusicStore()
