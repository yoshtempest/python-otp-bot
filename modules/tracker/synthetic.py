"""Supressão dos cliques gerados pelo próprio bot."""

from __future__ import annotations

import math
import time
from contextlib import contextmanager
from collections.abc import Iterator

from pynput import mouse

from modules.capture.capture import Point
from modules.tracker.tracker_base import MouseTrackerBase


class SyntheticMixin(MouseTrackerBase):
    """Registra um clique sintético e descarta só o evento correspondente."""

    @contextmanager
    def ignore_synthetic_clicks(self, point: Point, button: str) -> Iterator[None]:
        """Ignora por um instante os cliques enviados pelo bot."""
        expected_button = getattr(mouse.Button, button.lower(), mouse.Button.left)
        with self._lock:
            self._expected_synthetic.append(
                (
                    expected_button,
                    (int(point[0]), int(point[1])),
                    time.monotonic() + self.suppression_seconds,
                )
            )
        yield

    def _is_synthetic(self, button: mouse.Button, position: Point) -> bool:
        """True se o evento corresponder a um clique injetado. Lock já adquirido."""
        now = time.monotonic()
        self._expected_synthetic = [
            item for item in self._expected_synthetic if item[2] > now
        ]
        for index, (expected_button, expected_point, _) in enumerate(
            self._expected_synthetic
        ):
            if button != expected_button:
                continue
            distance = math.hypot(
                position[0] - expected_point[0],
                position[1] - expected_point[1],
            )
            if distance <= self.synthetic_tolerance:
                self._expected_synthetic.pop(index)
                return True
        return False
