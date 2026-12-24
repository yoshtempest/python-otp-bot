"""Estado, eventos e snapshot para a API."""

from __future__ import annotations

import asyncio
import contextlib
from typing import Any

import config as cfg
from modules.bot.modes import primary_mode
from server.controller.host import ControllerHost


class StateMixin(ControllerHost):
    def state_payload(self) -> dict[str, Any]:
        """Monta o retrato enviado a cada atualização da interface."""
        with self._lock:
            running = self.thread is not None and self.thread.is_alive()
            active = bool(self.bot is not None and self.bot.running.is_set())
            status_text = "Parado." if not running else ("Ativo — F6 pausa." if active else "Pausado — F6 retoma.")
            return {
                "modes": [
                    {"key": m.key.value, "label": m.label, "description": m.description,
                     "capabilities": {"mouse": m.uses_mouse, "clicks": m.uses_clicks, "loot": m.uses_loot, "death": m.detect_death, "target": m.show_target, "mimic": m.records_input}}
                    for m in self.modes
                ],
                "selected_mode": (primary_mode(self.selected_modes) or self.selected_modes[0]).value,
                "selected_modes": [mode.value for mode in self.selected_modes],
                "attack_keys": list(self.attack_keys),
                "loop_interval": {
                    "seconds": self.loop_interval,
                    "min": cfg.KEYBOARD_ONLY_LOOP_INTERVAL_MIN,
                    "max": cfg.KEYBOARD_ONLY_LOOP_INTERVAL_MAX,
                },
                "capture_points": [list(point) for point in self.capture_points],
                "capture_points_max": int(cfg.CAPTURE_POINTS_MAX),
                "capture_points_file": str(cfg.CAPTURE_POINTS_FILE),
                "mimic": self.mimic_payload(),
                "crazy": self.crazy_payload(),
                "status": {"running": running, "active": active, "paused": running and not active, "text": status_text},
                "calibration": self.calibration.summary(),
                "profile": self.profile_payload(),
                "music": self.music_payload(),
            }

    def attach_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    async def subscribe(self) -> asyncio.Queue[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self._clients.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[dict[str, Any]]) -> None:
        self._clients.discard(queue)

    def broadcast(self, message: dict[str, Any]) -> None:
        for queue in list(self._clients):
            queue.put_nowait(message)

    def publish(self, message: dict[str, Any]) -> None:
        loop = self._loop
        if loop is None or loop.is_closed():
            return
        with contextlib.suppress(RuntimeError):
            loop.call_soon_threadsafe(self.broadcast, message)

    def log(self, text: str, echo: bool = False) -> None:
        if echo:
            with contextlib.suppress(Exception):
                self._console.write(text)
                self._console.flush()
        self.publish({"type": "log", "text": text})
