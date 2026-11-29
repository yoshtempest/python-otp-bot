"""Listener global de cliques e registro do candidato a inimigo."""

from __future__ import annotations

import time

from pynput import mouse

from modules.tracker.tracker_base import MouseTrackerBase


class ListenerMixin(MouseTrackerBase):
    """Observa cliques e guarda a última posição candidata."""

    def start(self) -> None:
        """Inicia o listener (teclado ou mouse)."""
        self._listener = mouse.Listener(on_click=self._on_click)
        self._listener.start()

    def stop(self) -> None:
        """Para o listener e libera o recurso."""
        if self._listener is not None:
            self._listener.stop()
            self._listener.join(timeout=1.0)
            self._listener = None

    def _on_click(
        self, x: int, y: int, button: mouse.Button, pressed: bool
    ) -> None:
        """Recebe cliques do mouse e guarda o candidato a inimigo."""
        if not pressed:
            return
        position = (int(x), int(y))

        with self._lock:
            if self._is_synthetic(button, position):
                return
            if not self._enabled or button != self.select_button:
                return
            if not self._position_allowed(position):
                return

            self.pending_position = position
            self._pending_since = time.monotonic()

        print(f"Inimigo candidato: x={position[0]}, y={position[1]}")
