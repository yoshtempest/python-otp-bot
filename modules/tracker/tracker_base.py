"""Contrato compartilhado pelos mixins do rastreador de mouse."""

from __future__ import annotations

import threading
from collections.abc import Iterator
from typing import Callable

from pynput import mouse

from modules.capture.capture import Point, Region


class MouseTrackerBase:
    """Atributos e assinaturas usados por todas as partes do tracker."""

    select_button: mouse.Button
    game_region: Region | None
    ignored_regions: tuple[Region, ...]
    require_confirmation: bool
    confirm_timeout: float
    suppression_seconds: float
    synthetic_tolerance: int

    last_enemy_position: Point | None
    pending_position: Point | None
    on_enemy_selected: Callable[[Point], None] | None

    _pending_since: float
    _blocked_regions: tuple[Region, ...]
    _enabled: bool
    _expected_synthetic: list[tuple[mouse.Button, Point, float]]
    _lock: threading.Lock
    _listener: mouse.Listener | None

    # ------------------------------------------------------------- API pública
    def start(self) -> None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def stop(self) -> None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def set_enabled(self, enabled: bool) -> None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def block_regions(self, regions: tuple[Region, ...]) -> None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def clear_position(self) -> None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def clear_pending(self) -> None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def shift_position(
        self,
        detected_bar: Point,
        expected_bar: Point,
        min_delta: int,
        max_delta: int,
    ) -> None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def ignore_synthetic_clicks(self, point: Point, button: str) -> Iterator[None]:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def update(self, bar_visible: bool | None) -> None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    # ------------------------------------------------------------ interno
    def _on_click(
        self, x: int, y: int, button: mouse.Button, pressed: bool
    ) -> None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def _position_allowed(self, position: Point) -> bool:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def _is_synthetic(self, button: mouse.Button, position: Point) -> bool:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def _allowed_position(self, position: Point) -> bool:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    @staticmethod
    def _inside(point: Point, region: Region | None) -> bool:
        """Utilitário comum: ponto dentro de região, ou False se não houver região."""
        if region is None:
            return False
        x, y = point
        rx, ry, w, h = region
        return rx <= x < rx + w and ry <= y < ry + h
