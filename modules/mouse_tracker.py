"""Rastreamento do inimigo selecionado.

Só registra cliques que podem ser seleção de criatura: dentro da área do
jogo, fora da interface, fora do painel de loot e nunca cliques sintéticos
gerados pelo próprio bot. A posição confirmada fica separada da candidata.
"""

from __future__ import annotations

import math
import threading
import time
from contextlib import contextmanager
from typing import Callable

from pynput import mouse

from modules.screen_capture import Region

Point = tuple[int, int]


def _inside(point: Point, region: Region | None) -> bool:
    if region is None:
        return False
    x, y = point
    rx, ry, w, h = region
    return rx <= x < rx + w and ry <= y < ry + h


class MouseTracker:
    """Observa cliques globais e guarda a última posição confirmada do alvo."""

    def __init__(
        self,
        select_button: str = "left",
        game_region: Region | None = None,
        ignored_regions: tuple[Region, ...] | None = None,
        require_confirmation: bool = True,
        confirm_timeout: float = 2.0,
        suppression_seconds: float = 0.25,
        synthetic_tolerance: int = 6,
    ) -> None:
        self.select_button = getattr(mouse.Button, select_button.lower(), mouse.Button.left)
        self.game_region = game_region
        self.ignored_regions: tuple[Region, ...] = ignored_regions or ()
        self.require_confirmation = require_confirmation
        self.confirm_timeout = confirm_timeout
        self.suppression_seconds = suppression_seconds
        self.synthetic_tolerance = synthetic_tolerance

        # last_enemy_position é sempre uma posição confirmada (barra apareceu).
        self.last_enemy_position: Point | None = None
        self.pending_position: Point | None = None
        self.on_enemy_selected: Callable[[Point], None] | None = None

        self._pending_since = 0.0
        self._blocked_regions: tuple[Region, ...] = ()
        self._enabled = False
        # (botão, coordenada, expira_em) dos cliques gerados pelo bot.
        self._expected_synthetic: list[tuple[mouse.Button, Point, float]] = []
        self._lock = threading.Lock()
        self._listener: mouse.Listener | None = None

    # ------------------------------------------------------------------ API
    def start(self) -> None:
        self._listener = mouse.Listener(on_click=self._on_click)
        self._listener.start()

    def stop(self) -> None:
        if self._listener is not None:
            self._listener.stop()
            self._listener.join(timeout=1.0)
            self._listener = None

    def set_enabled(self, enabled: bool) -> None:
        with self._lock:
            self._enabled = bool(enabled)
        if not enabled:
            self.clear_pending()

    def block_regions(self, regions: tuple[Region, ...]) -> None:
        with self._lock:
            self._blocked_regions = regions

    def clear_position(self) -> None:
        with self._lock:
            self.last_enemy_position = None
            self.pending_position = None
            self._pending_since = 0.0

    def clear_pending(self) -> None:
        with self._lock:
            self.pending_position = None
            self._pending_since = 0.0

    def shift_position(
        self,
        detected_bar: Point,
        expected_bar: Point,
        min_delta: int,
        max_delta: int,
    ) -> None:
        """Desloca a posição do alvo conforme a barra de vida se moveu."""
        dx = detected_bar[0] - expected_bar[0]
        dy = detected_bar[1] - expected_bar[1]
        distance = math.hypot(dx, dy)
        if distance < min_delta or distance > max_delta:
            return
        with self._lock:
            if self.last_enemy_position is not None:
                self.last_enemy_position = (
                    int(self.last_enemy_position[0] + dx),
                    int(self.last_enemy_position[1] + dy),
                )
            if self.pending_position is not None:
                self.pending_position = (
                    int(self.pending_position[0] + dx),
                    int(self.pending_position[1] + dy),
                )

    @contextmanager
    def ignore_synthetic_clicks(self, point: Point, button: str):
        """Descarta somente o clique sintético feito nestas coordenadas."""
        expected_button = getattr(mouse.Button, button.lower(), mouse.Button.left)
        with self._lock:
            self._expected_synthetic.append(
                (expected_button, (int(point[0]), int(point[1])), time.monotonic() + self.suppression_seconds)
            )
        yield

    def update(self, bar_visible: bool | None) -> None:
        """Promove a posição pendente quando a barra do alvo aparece.

        Um timeout nunca apaga uma posição já confirmada.
        """
        with self._lock:
            now = time.monotonic()
            self._expected_synthetic = [
                item for item in self._expected_synthetic if item[2] > now
            ]
            if self.pending_position is None:
                return

            elapsed = now - self._pending_since
            if bar_visible is True or (bar_visible is None and not self.require_confirmation):
                position = self.pending_position
                self.last_enemy_position = position
                self.pending_position = None
                self._pending_since = 0.0
                callback = self.on_enemy_selected
            elif self.require_confirmation and elapsed >= self.confirm_timeout:
                print(f"Seleção em {self.pending_position} não confirmada (barra não apareceu).")
                self.pending_position = None
                self._pending_since = 0.0
                return
            else:
                return

        if callback is not None:
            callback(position)

    # ------------------------------------------------------------- interno
    def _on_click(self, x: int, y: int, button: mouse.Button, pressed: bool) -> None:
        if not pressed:
            return
        position = (int(x), int(y))

        with self._lock:
            now = time.monotonic()
            self._expected_synthetic = [
                item for item in self._expected_synthetic if item[2] > now
            ]
            for index, (expected_button, expected_point, _) in enumerate(self._expected_synthetic):
                if button != expected_button:
                    continue
                distance = math.hypot(
                    position[0] - expected_point[0],
                    position[1] - expected_point[1],
                )
                if distance <= self.synthetic_tolerance:
                    self._expected_synthetic.pop(index)
                    return

            if not self._enabled or button != self.select_button:
                return
            if not self._position_allowed(position):
                return

            self.pending_position = position
            self._pending_since = now

        print(f"Inimigo candidato: x={position[0]}, y={position[1]}")

    def _position_allowed(self, position: Point) -> bool:
        if self.game_region is not None and not _inside(position, self.game_region):
            return False
        if any(_inside(position, region) for region in self.ignored_regions):
            return False
        if any(_inside(position, region) for region in self._blocked_regions):
            return False
        return True
