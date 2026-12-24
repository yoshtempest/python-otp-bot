"""Rotas do perfil do usuário (apelido, foto e XP)."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from modules.profile import ProfileError
from server.api.models import AvatarPayload, NicknamePayload
from server.controller import AppController


def register_profile_routes(app: FastAPI, controller: AppController) -> None:
    @app.get("/api/profile")
    def get_profile():
        return controller.profile_payload()

    @app.put("/api/profile/nickname")
    def set_profile_nickname(payload: NicknamePayload):
        try:
            return controller.update_nickname(payload.nickname)
        except ProfileError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.put("/api/profile/avatar")
    def set_profile_avatar(payload: AvatarPayload):
        try:
            return controller.update_avatar(payload.image)
        except ProfileError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.get("/api/profile/avatar")
    def get_profile_avatar() -> FileResponse:
        path = controller.profile_avatar_path()
        if path is None:
            raise HTTPException(status_code=404, detail="O usuário ainda não tem foto de perfil.")
        return FileResponse(path, media_type="image/png")
