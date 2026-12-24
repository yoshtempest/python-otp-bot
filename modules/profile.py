"""Perfil do usuário: apelido, foto e experiência (XP) sem limite de nível.

O XP sobe 1 ponto por segundo enquanto o bot está ativo (``running`` setado).
Os dados ficam em ``profile.json`` e a foto em ``profile_avatar.png`` na raiz.
"""

from __future__ import annotations

import base64
import binascii
import io
import json
import threading
import time
from pathlib import Path
from typing import Any

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PROFILE_FILE = ROOT / "profile.json"
AVATAR_FILE = ROOT / "profile_avatar.png"

DEFAULT_NICKNAME = "Jogador"
NICKNAME_MAX_LENGTH = 32
AVATAR_SIZE = 256
AVATAR_MAX_BYTES = 4 * 1024 * 1024


class ProfileError(ValueError):
    """Erro esperado ao validar apelido ou imagem de perfil."""


def xp_required(level: int) -> int:
    """XP necessário para subir do nível informado para o próximo.

    Níveis 1-9: 10, 20, ..., 90 (10 x nível).
    A partir do 10 o expoente sobe a cada faixa de 10 níveis:
    10-19 ao quadrado, 20-29 ao cubo, 30-39 à quarta potência e assim por diante.
    """
    if level < 1:
        raise ValueError("O nível deve ser maior ou igual a 1.")
    if level < 10:
        return 10 * level
    return level ** (level // 10 + 1)


def level_progress(total_xp: int) -> tuple[int, int, int]:
    """Converte XP total em (nível, XP no nível atual, XP necessário)."""
    remaining = max(0, int(total_xp))
    level = 1
    while True:
        needed = xp_required(level)
        if remaining < needed:
            return level, remaining, needed
        remaining -= needed
        level += 1


class ProfileStore:
    """Guarda perfil e XP em disco, com acesso seguro entre threads."""

    def __init__(self, profile_file: Path | None = None, avatar_file: Path | None = None) -> None:
        self._lock = threading.RLock()
        self._profile_file = Path(profile_file) if profile_file else PROFILE_FILE
        self._avatar_file = Path(avatar_file) if avatar_file else AVATAR_FILE
        self._nickname = DEFAULT_NICKNAME
        self._total_xp = 0
        self._avatar_version = 0
        self._last_tick: float | None = None
        self._was_active = False
        self._fraction = 0.0
        self._load()

    def _load(self) -> None:
        """Lê o JSON do perfil; valores inválidos voltam ao padrão."""
        if not self._profile_file.is_file():
            return
        try:
            data = json.loads(self._profile_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if not isinstance(data, dict):
            return
        nickname = data.get("nickname")
        if isinstance(nickname, str):
            normalized = " ".join(nickname.split())[:NICKNAME_MAX_LENGTH]
            if normalized:
                self._nickname = normalized
        total = data.get("total_xp")
        if isinstance(total, int) and not isinstance(total, bool) and total >= 0:
            self._total_xp = total
        version = data.get("avatar_version")
        if isinstance(version, int) and not isinstance(version, bool) and version >= 0:
            self._avatar_version = version

    def _save_locked(self) -> None:
        """Grava o perfil de forma atômica (chamar com o lock adquirido)."""
        self._profile_file.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "nickname": self._nickname,
            "total_xp": self._total_xp,
            "avatar_version": self._avatar_version,
        }
        temp = self._profile_file.with_name(self._profile_file.name + ".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(self._profile_file)

    def tick(self, active: bool, now: float | None = None) -> int:
        """Acumula o tempo ativo e converte cada segundo em 1 XP.

        Retorna quantos pontos de XP foram ganhos nesta chamada. A primeira
        chamada só marca o instante inicial.
        """
        with self._lock:
            current = time.monotonic() if now is None else float(now)
            if self._last_tick is None:
                self._last_tick = current
                self._was_active = bool(active)
                return 0
            elapsed = max(0.0, current - self._last_tick)
            self._last_tick = current
            gained = 0
            if self._was_active and elapsed > 0:
                self._fraction += elapsed
                gained = int(self._fraction)
                if gained > 0:
                    self._fraction -= gained
                    self._total_xp += gained
                    self._save_locked()
            self._was_active = bool(active)
            return gained

    def snapshot(self) -> dict[str, Any]:
        """Resumo enviado à interface (nível, XP e URL do avatar)."""
        with self._lock:
            level, xp, required = level_progress(self._total_xp)
            avatar_url = None
            if self._avatar_file.is_file():
                version = self._avatar_version
                if version <= 0:
                    version = self._avatar_file.stat().st_mtime_ns
                avatar_url = f"/api/profile/avatar?v={version}"
            return {
                "nickname": self._nickname,
                "level": level,
                "xp": xp,
                "xp_required": required,
                "total_xp": self._total_xp,
                "avatar_url": avatar_url,
            }

    def set_nickname(self, nickname: str) -> dict[str, Any]:
        """Troca o apelido; pode ser chamado a qualquer momento."""
        if not isinstance(nickname, str):
            raise ProfileError("Informe um apelido válido.")
        normalized = " ".join(nickname.split())
        if not normalized:
            raise ProfileError("Informe um apelido.")
        if len(normalized) > NICKNAME_MAX_LENGTH:
            raise ProfileError(
                f"O apelido pode ter no máximo {NICKNAME_MAX_LENGTH} caracteres."
            )
        with self._lock:
            if normalized != self._nickname:
                self._nickname = normalized
                self._save_locked()
            return self.snapshot()

    def set_avatar(self, data_url: str) -> dict[str, Any]:
        """Valida, recorta em quadrado e salva a foto de perfil (PNG)."""
        raw = self._decode_avatar_data_url(data_url)
        try:
            with Image.open(io.BytesIO(raw)) as image:
                image.load()
                rgba = image.convert("RGBA")
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
            raise ProfileError("Não foi possível ler a imagem enviada.") from exc
        side = min(rgba.width, rgba.height)
        if side <= 0:
            raise ProfileError("Imagem inválida.")
        left = (rgba.width - side) // 2
        top = (rgba.height - side) // 2
        avatar = rgba.crop((left, top, left + side, top + side)).resize(
            (AVATAR_SIZE, AVATAR_SIZE), Image.Resampling.LANCZOS
        )
        with self._lock:
            self._avatar_file.parent.mkdir(parents=True, exist_ok=True)
            temp = self._avatar_file.with_name(self._avatar_file.name + ".tmp")
            avatar.save(temp, format="PNG")
            temp.replace(self._avatar_file)
            self._avatar_version = max(
                int(time.time() * 1000), self._avatar_version + 1
            )
            self._save_locked()
            return self.snapshot()

    @staticmethod
    def _decode_avatar_data_url(data_url: str) -> bytes:
        """Converte um data URL base64 de imagem em bytes, limitando o tamanho."""
        if not isinstance(data_url, str) or not data_url.startswith("data:image/"):
            raise ProfileError("Envie uma imagem de perfil válida.")
        try:
            header, payload = data_url.split(",", 1)
        except ValueError as exc:
            raise ProfileError("Envie uma imagem de perfil válida.") from exc
        if ";base64" not in header:
            raise ProfileError("Envie uma imagem de perfil válida.")
        try:
            raw = base64.b64decode(payload, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise ProfileError("Imagem em base64 inválida.") from exc
        if not raw:
            raise ProfileError("Imagem vazia.")
        if len(raw) > AVATAR_MAX_BYTES:
            raise ProfileError("A imagem deve ter no máximo 4 MB.")
        return raw

    def avatar_path(self) -> Path | None:
        """Caminho da foto atual, ou None se ainda não foi enviada."""
        with self._lock:
            return self._avatar_file if self._avatar_file.is_file() else None


PROFILE = ProfileStore()
