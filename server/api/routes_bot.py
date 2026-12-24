"""Rotas do bot."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException

from server.api.models import (
    CrazyPayload,
    KeysPayload,
    LoopIntervalPayload,
    MimicPayload,
    MimicReactionPayload,
    ModesPayload,
    ModePayload,
)
from server.controller import AppController, ControllerError


def register_bot_routes(app: FastAPI, controller: AppController) -> None:
    @app.get("/api/health")
    def health() -> dict[str, bool]:
        return {"ok": True}

    @app.get("/api/state")
    def get_state():
        return controller.state_payload()

    @app.put("/api/mode")
    def set_mode(payload: ModePayload):
        try:
            return controller.set_mode(payload.mode)
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.put("/api/modes")
    def set_modes(payload: ModesPayload):
        try:
            return controller.set_modes(payload.modes)
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.put("/api/attack-keys")
    def set_attack_keys(payload: KeysPayload):
        try:
            return controller.set_attack_keys(payload.keys)
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.put("/api/loop-interval")
    def set_loop_interval(payload: LoopIntervalPayload):
        try:
            return controller.set_loop_interval(payload.seconds)
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.put("/api/mimic")
    def set_mimic(payload: MimicPayload):
        try:
            return controller.set_mimic(payload.action, payload.recording, payload.loop)
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.delete("/api/mimic/recordings/{name}")
    def delete_mimic_recording(name: str):
        try:
            return controller.delete_mimic_recording(name)
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/mimic/reactions/pick")
    def pick_mimic_reaction(payload: MimicReactionPayload):
        try:
            return controller.pick_mimic_reaction(
                payload.message, payload.keys, payload.behavior
            )
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.delete("/api/mimic/reactions/{index}")
    def remove_mimic_reaction(index: int):
        try:
            return controller.remove_mimic_reaction(index)
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.put("/api/crazy")
    def set_crazy(payload: CrazyPayload):
        try:
            return controller.set_crazy_rules(payload.rules)
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/capture-points/pick")
    def pick_capture_point():
        try:
            return controller.pick_capture_point()
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.delete("/api/capture-points/{index}")
    def remove_capture_point(index: int):
        try:
            return controller.remove_capture_point(index)
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/bot/start")
    def start_bot():
        try:
            return controller.start()
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/bot/stop")
    def stop_bot():
        return controller.stop()

    @app.post("/api/bot/toggle")
    def toggle_bot():
        try:
            return controller.toggle()
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
