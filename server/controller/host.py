"""Contrato compartilhado pelos mixins do controlador (só para tipagem).

Os mixins são combinados em ``AppController``; este contrato declara o que cada
um pode esperar dos outros sem criar dependência circular em tempo de execução.
As implementações reais vêm dos mixins, que aparecem antes deste contrato na
ordem de resolução do ``AppController``.
"""

from __future__ import annotations

from typing import Any


class ControllerHost:
    """Atributos/métodos fornecidos pela composição final."""

    _lock: Any
    _loop: Any
    _clients: Any
    _console: Any
    _last_status: Any

    selected_modes: list[Any]
    modes: list[Any]
    attack_keys: list[str]
    loop_interval: float
    capture_points: list[tuple[int, int]]
    mimic_action: str
    mimic_recording: str | None
    mimic_loop: bool
    crazy_rules: list[dict]

    bot: Any
    overlay: Any
    thread: Any
    calibration: Any
    profile: Any
    music: Any
    _picking_music: bool
    _picking_reaction: bool

    def _ensure_stopped(self, message: str) -> None:
        raise NotImplementedError

    def state_payload(self) -> dict[str, Any]:
        raise NotImplementedError

    def publish(self, message: dict[str, Any]) -> None:
        raise NotImplementedError

    def broadcast(self, message: dict[str, Any]) -> None:
        raise NotImplementedError

    def log(self, text: str, echo: bool = False) -> None:
        raise NotImplementedError

    def stop(self) -> dict[str, Any]:
        raise NotImplementedError

    def mimic_payload(self) -> dict[str, Any]:
        raise NotImplementedError

    def crazy_payload(self) -> dict[str, Any]:
        raise NotImplementedError

    def profile_payload(self) -> dict[str, Any]:
        raise NotImplementedError

    def music_payload(self) -> dict[str, Any]:
        raise NotImplementedError

    def profile_avatar_path(self) -> Any:
        raise NotImplementedError

    def _run_bot(self, bot: Any) -> None:
        raise NotImplementedError

    def _on_bot_event(self, name: str, payload: object) -> None:
        raise NotImplementedError
