"""Rotas da música de fundo escolhida pelo usuário."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException

from modules.music import MusicError
from server.controller import AppController, ControllerError


def register_music_routes(app: FastAPI, controller: AppController) -> None:
    @app.get("/api/music")
    def get_music():
        return controller.music_payload()

    @app.post("/api/music/pick")
    def pick_music():
        try:
            return controller.pick_music()
        except MusicError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.delete("/api/music")
    def clear_music():
        try:
            return controller.clear_music()
        except MusicError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
