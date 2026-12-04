"""WebSocket e rotas de SPA."""

from __future__ import annotations

import asyncio
import contextlib

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from server.api.frontend import index_response, spa_response
from server.controller import AppController


def register_ws_routes(app: FastAPI, controller: AppController) -> None:
    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket) -> None:
        await websocket.accept()
        queue = await controller.subscribe()
        try:
            await websocket.send_json({"type": "hello", "state": controller.state_payload()})

            async def sender() -> None:
                while True:
                    await websocket.send_json(await queue.get())

            send_task = asyncio.create_task(sender())
            try:
                while True:
                    await websocket.receive_text()
            except WebSocketDisconnect:
                pass
            finally:
                send_task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await send_task
        finally:
            controller.unsubscribe(queue)

    @app.get("/", include_in_schema=False)
    def index():
        return index_response()

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        return spa_response(full_path)
