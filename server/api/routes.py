"""Registro das rotas HTTP/WebSocket."""

from __future__ import annotations

from fastapi import FastAPI

from server.api.routes_bobby import register_bobby_routes
from server.api.routes_bot import register_bot_routes
from server.api.routes_calibration import register_calibration_routes
from server.api.routes_music import register_music_routes
from server.api.routes_profile import register_profile_routes
from server.api.routes_ws import register_ws_routes
from server.controller import AppController


def register_routes(app: FastAPI, controller: AppController) -> None:
    register_bot_routes(app, controller)
    register_bobby_routes(app, controller)
    register_calibration_routes(app, controller)
    register_profile_routes(app, controller)
    register_music_routes(app, controller)
    register_ws_routes(app, controller)
