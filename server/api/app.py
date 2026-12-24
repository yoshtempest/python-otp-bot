"""Monta a aplicação FastAPI."""

from __future__ import annotations

import asyncio
import contextlib
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from server.api.routes import register_routes
from server.api.stdout import StdoutTee
from server.controller import AppController


def create_app() -> FastAPI:
    """Monta a aplicação FastAPI com as rotas do bot e da calibração."""
    controller = AppController()

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        loop = asyncio.get_running_loop()
        controller.attach_loop(loop)
        original_stdout = sys.stdout
        sys.stdout = StdoutTee(original_stdout, controller)
        watcher = asyncio.create_task(controller.watch_status())
        try:
            yield
        finally:
            watcher.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await watcher
            controller.shutdown()
            sys.stdout = original_stdout

    app = FastAPI(
        title="OTP Bot API",
        description="Controle do bot Python e da calibração visual pela interface React.",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.controller = controller
    app.state.calibration = controller.calibration
    app.state.profile = controller.profile
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_routes(app, controller)
    return app


app = create_app()
