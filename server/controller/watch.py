"""Loop de status."""

from __future__ import annotations

import asyncio

from server.controller.host import ControllerHost


class WatchMixin(ControllerHost):
    async def watch_status(self) -> None:
        while True:
            await asyncio.sleep(0.75)
            message = {"type": "status", "state": self.state_payload()}
            if message != self._last_status:
                self._last_status = message
                self.broadcast(message)
