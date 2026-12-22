"""Rotas do dataset/captura do BobbyFischer."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException

from modules.bobby import dataset, model
from server.controller import AppController
from server.desktop import hide_browser, restore_window


def register_bobby_routes(app: FastAPI, controller: AppController) -> None:
    @app.get("/api/bobby/dataset")
    def bobby_dataset_status():
        try:
            return dataset.status(controller.calibration.capture)
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/bobby/dataset/capture")
    def bobby_dataset_capture():
        hwnd = hide_browser()
        try:
            return dataset.capture_crop(controller.calibration.capture)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
        finally:
            restore_window(hwnd)

    @app.post("/api/bobby/dataset/mutations")
    def bobby_dataset_mutations():
        try:
            return dataset.generate_mutations()
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.get("/api/bobby/model")
    def bobby_model_info():
        try:
            return model.info()
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.post("/api/bobby/train")
    def bobby_train():
        try:
            return model.build()
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
