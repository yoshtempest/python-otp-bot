"""Reações do Mímico: muda a abordagem quando uma imagem aparece na tela."""

from __future__ import annotations

import json
import random
import threading
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

import cv2
import keyboard as keyboard_lib
import numpy as np

import config as cfg
from modules.attack_keys import normalize_keys
from modules.calibration import usable_crop

# "once": aperta cada tecla uma vez e volta à gravação.
# "while_visible": repete as teclas até a imagem sumir e só então volta.
BEHAVIORS = ("once", "while_visible")
_RESERVED_KEYS = {"f6", "esc", "escape"}


def _reactions_dir() -> Path:
    path = Path(cfg.MIMIC_REACTIONS_DIR)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _index_file() -> Path:
    return Path(cfg.MIMIC_REACTIONS_DIR) / "reactions.json"


def normalize_reaction(message: object, keys: object, behavior: object) -> dict[str, Any]:
    """Valida os dados digitados na interface (sem a imagem)."""
    text = str(message or "").strip()
    if not text:
        raise ValueError("Escreva uma mensagem para identificar a reação.")
    if behavior not in BEHAVIORS:
        raise ValueError("Comportamento da reação inválido.")
    raw = [keys] if isinstance(keys, str) else list(keys or [])  # type: ignore[call-overload]
    values = normalize_keys([str(item) for item in raw])
    if not values:
        raise ValueError("Informe pelo menos uma tecla para a reação.")
    for key in values:
        if key.lower() in _RESERVED_KEYS:
            raise ValueError("F6 e ESC controlam o bot e não podem ser usadas na reação.")
        try:
            keyboard_lib.key_to_scan_codes(key)
        except ValueError as exc:
            raise ValueError(f"Tecla desconhecida: {key}") from exc
    return {"message": text[:120], "keys": values, "behavior": str(behavior)}


def load_reactions() -> list[dict[str, Any]]:
    """Lê as reações salvas; arquivo ausente ou quebrado vira lista vazia."""
    try:
        data = json.loads(_index_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(data, list):
        return []
    result: list[dict[str, Any]] = []
    for item in data:
        if not isinstance(item, dict):
            continue
        image = str(item.get("image", ""))
        if not image or Path(image).name != image:
            continue
        try:
            reaction = normalize_reaction(
                item.get("message"), item.get("keys"), item.get("behavior")
            )
        except (TypeError, ValueError):
            continue
        result.append({**reaction, "image": image})
    return result


def _save_index(reactions: list[dict[str, Any]]) -> None:
    _reactions_dir()
    _index_file().write_text(
        json.dumps(reactions, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def ensure_room() -> None:
    """Recusa novas reações acima do limite (cada uma custa uma busca na tela)."""
    if len(load_reactions()) >= int(cfg.MIMIC_REACTIONS_MAX):
        raise ValueError(f"Máximo de {cfg.MIMIC_REACTIONS_MAX} reações.")


def add_reaction(
    message: object, keys: object, behavior: object, crop: np.ndarray | None
) -> dict[str, Any]:
    """Salva o recorte da tela e a reação ligada a ele."""
    reaction = normalize_reaction(message, keys, behavior)
    ensure_room()
    if crop is None or not usable_crop(crop):
        raise ValueError(
            "A imagem ficou vazia ou quase sem cor. Arraste sobre o elemento "
            "real do jogo, não sobre a janela da interface."
        )
    reactions = load_reactions()
    name = datetime.now().strftime("reaction_%Y%m%d_%H%M%S_%f.png")
    # imencode + write_bytes: cv2.imwrite falha com acentos no caminho.
    ok, encoded = cv2.imencode(".png", crop)
    if not ok:
        raise ValueError("Não foi possível salvar a imagem da reação.")
    (_reactions_dir() / name).write_bytes(encoded.tobytes())
    item = {**reaction, "image": name}
    _save_index([*reactions, item])
    return item


def remove_reaction(index: int) -> dict[str, Any]:
    """Remove a reação e a imagem dela."""
    reactions = load_reactions()
    if not 0 <= index < len(reactions):
        raise ValueError("Reação não encontrada.")
    removed = reactions.pop(index)
    _save_index(reactions)
    (Path(cfg.MIMIC_REACTIONS_DIR) / removed["image"]).unlink(missing_ok=True)
    return removed


def describe(reaction: dict[str, Any]) -> str:
    """Resumo de uma linha usado na janela Tk e no log."""
    how = "enquanto aparecer" if reaction["behavior"] == "while_visible" else "1x cada"
    return f"{reaction['message']} — {', '.join(reaction['keys'])} ({how})"


def _load_image(name: str) -> np.ndarray | None:
    try:
        raw = np.fromfile(Path(cfg.MIMIC_REACTIONS_DIR) / name, dtype=np.uint8)
    except OSError:
        return None
    return cv2.imdecode(raw, cv2.IMREAD_COLOR) if raw.size else None


class ReactionWatcher:
    """Procura as imagens e segura a reprodução enquanto executa a reação."""

    def __init__(
        self,
        reactions: list[dict[str, Any]],
        can_act: Callable[[], bool],
        find: Callable[[np.ndarray], bool] | None = None,
        send: Callable[[str], None] | None = None,
    ) -> None:
        self._can_act = can_act
        self._find = find
        self._send = send or keyboard_lib.send
        self._stop = threading.Event()
        self._holding = threading.Event()
        self._thread: threading.Thread | None = None
        self._items: list[tuple[dict[str, Any], np.ndarray]] = []
        # Só reage de novo depois que a imagem some da tela.
        self._waiting_gone: set[int] = set()
        for reaction in reactions:
            image = _load_image(reaction["image"])
            if image is None:
                print(f"[Mímico] Imagem da reação não encontrada: {reaction['message']}")
                continue
            self._items.append((reaction, image))

    @property
    def holding(self) -> bool:
        """True enquanto a gravação deve ficar parada no ponto atual."""
        return self._holding.is_set()

    def start(self) -> None:
        if not self._items or self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, name="mimic-reactions", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=cfg.MIMIC_PLAYER_JOIN_TIMEOUT)
        self._holding.clear()

    def _run(self) -> None:
        try:
            if self._find is None:
                # O mss pertence à thread que o cria; por isso nasce aqui.
                from modules.capture.capture import ScreenCapture

                capture = ScreenCapture()
                self._find = lambda image: capture.find_template(
                    capture.grab(), image, cfg.MIMIC_REACTION_THRESHOLD
                ) is not None
            while not self._stop.wait(cfg.MIMIC_REACTION_INTERVAL):
                if self._can_act():
                    self._scan()
        except Exception as exc:  # noqa: BLE001 - captura/teclado podem falhar
            print(f"\n[Mímico] Reações desligadas por erro: {exc}")
        finally:
            self._holding.clear()

    def _visible(self, image: np.ndarray) -> bool:
        assert self._find is not None
        return bool(self._find(image))

    def _scan(self) -> None:
        for index, (reaction, image) in enumerate(self._items):
            if self._stop.is_set():
                return
            if not self._visible(image):
                self._waiting_gone.discard(index)
                continue
            if index in self._waiting_gone:
                continue
            self._react(reaction, image)
            if reaction["behavior"] == "once":
                self._waiting_gone.add(index)

    def _react(self, reaction: dict[str, Any], image: np.ndarray) -> None:
        print(f"\n[Mímico] Detectado: {reaction['message']}. Gravação em espera.")
        self._holding.set()
        try:
            # Tempo para o player soltar o que estava pressionado.
            if not self._pause(cfg.MIMIC_REACTION_SETTLE):
                return
            misses = 0
            while self._press_all(reaction["keys"]):
                if reaction["behavior"] == "once":
                    break
                # Uma leitura falha isolada não encerra a reação.
                while misses < cfg.MIMIC_REACTION_GONE_CHECKS and not self._visible(image):
                    misses += 1
                    if not self._pause(cfg.MIMIC_WAIT_SLICE):
                        return
                if misses >= cfg.MIMIC_REACTION_GONE_CHECKS:
                    break
                misses = 0
        finally:
            self._holding.clear()
        if not self._stop.is_set():
            print("[Mímico] Reação concluída; gravação continua de onde parou.")

    def _press_all(self, keys: list[str]) -> bool:
        """Pressiona cada tecla uma vez, em ordem e intervalos aleatórios."""
        for key in random.sample(keys, len(keys)):
            if not self._pause(
                random.uniform(cfg.MIMIC_REACTION_KEY_MIN, cfg.MIMIC_REACTION_KEY_MAX)
            ):
                return False
            self._send(key)
        return True

    def _pause(self, seconds: float) -> bool:
        """Espera e respeita F6/captcha; False quando a reprodução acabou."""
        if self._stop.wait(seconds):
            return False
        while not self._can_act():
            if self._stop.wait(cfg.LOOP_TICK):
                return False
        return True
