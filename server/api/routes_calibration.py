"""Rotas de calibração."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from server.api.models import CalibrationOptionsPayload, KeyPayload
from server.calibration_service import CalibrationError
from server.controller import AppController


def register_calibration_routes(app: FastAPI, controller: AppController) -> None:
    @app.get("/api/calibration")
    def get_calibration():
        return controller.calibration.snapshot()

    @app.post("/api/calibration/preview")
    def preview_calibration(payload: CalibrationOptionsPayload):
        return controller.calibration.preview(payload.cols, payload.rows, payload.options)

    @app.post("/api/calibration/pick")
    def pick_calibration(payload: KeyPayload):
        if controller.state_payload()["status"]["running"]:
            raise HTTPException(status_code=409, detail="Pare o bot antes de recalibrar.")
        try:
            return controller.calibration.pick(payload.key)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except CalibrationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.post("/api/calibration/clear")
    def clear_calibration(payload: KeyPayload):
        try:
            return controller.calibration.clear(payload.key)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/calibration/save")
    def save_calibration(payload: CalibrationOptionsPayload):
        try:
            return controller.calibration.save(payload.cols, payload.rows, payload.options)
        except CalibrationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.get("/api/calibration/assets/{name}")
    def calibration_asset(name: str) -> FileResponse:
        try:
            path = controller.calibration.asset_path(name)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Exemplo não encontrado.") from exc
        return FileResponse(path)
