"""API HTTP/WebSocket que serve a interface React."""

from __future__ import annotations

import asyncio
import contextlib
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from server.calibration_service import CalibrationError
from server.controller import AppController, ControllerError

ROOT = Path(__file__).resolve().parent.parent
WEB_DIST = ROOT / "web" / "dist"
INDEX_HTML = WEB_DIST / "index.html"

_FALLBACK_HTML = """<!doctype html>
<html lang="pt-BR">
<head><meta charset="utf-8"><title>OTP Bot — API</title>
<style>
  body { font-family: system-ui, sans-serif; background:#0d1117; color:#e6edf3;
         display:grid; place-items:center; min-height:100vh; margin:0; }
  main { max-width:640px; padding:32px; border:1px solid #30363d; border-radius:16px;
         background:#161b22; }
  code { background:#21262d; padding:2px 6px; border-radius:6px; }
  li { margin:8px 0; }
</style></head>
<body><main>
  <h1>OTP Bot — API online</h1>
  <p>A interface React ainda não foi compilada.</p>
  <ol>
    <li>Abra a pasta <code>web</code>.</li>
    <li>Rode <code>npm install</code> uma vez.</li>
    <li>Rode <code>npm run build</code>.</li>
    <li>Recarregue esta página.</li>
  </ol>
  <p>Para desenvolver com recarga automática, rode <code>npm run dev</code> em
  <code>web</code> e acesse <code>http://127.0.0.1:5173</code>.</p>
</main></body></html>"""


class _StdoutTee:
    """Leva todo ``print`` do bot para o log do navegador e para o terminal."""

    encoding = "utf-8"

    def __init__(self, original: Any, controller: AppController) -> None:
        self._original = original
        self._controller = controller

    def write(self, text: str) -> int:
        if text:
            self._controller.publish({"type": "log", "text": text})
            with contextlib.suppress(Exception):
                self._original.write(text)
        return len(text)

    def flush(self) -> None:
        with contextlib.suppress(Exception):
            self._original.flush()

    def writable(self) -> bool:
        return True

    def isatty(self) -> bool:
        return False

    def fileno(self) -> int:
        return self._original.fileno()


class ModePayload(BaseModel):
    mode: str


class KeysPayload(BaseModel):
    keys: list[str] = Field(default_factory=list)


class KeyPayload(BaseModel):
    key: str


class CalibrationOptionsPayload(BaseModel):
    cols: int = 5
    rows: int = 4
    options: dict[str, bool] = Field(default_factory=dict)


def create_app() -> FastAPI:
    """Monta a aplicação FastAPI com as rotas do bot e da calibração."""
    controller = AppController()

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        loop = asyncio.get_running_loop()
        controller.attach_loop(loop)
        original_stdout = sys.stdout
        sys.stdout = _StdoutTee(original_stdout, controller)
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
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ---------------------------------------------------------------- status
    @app.get("/api/health")
    def health() -> dict[str, bool]:
        return {"ok": True}

    @app.get("/api/state")
    def get_state() -> dict[str, Any]:
        return controller.state_payload()

    @app.put("/api/mode")
    def set_mode(payload: ModePayload) -> dict[str, Any]:
        try:
            return controller.set_mode(payload.mode)
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.put("/api/attack-keys")
    def set_attack_keys(payload: KeysPayload) -> dict[str, Any]:
        try:
            return controller.set_attack_keys(payload.keys)
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    # ---------------------------------------------------------------- pontos
    @app.post("/api/capture-points/pick")
    def pick_capture_point() -> dict[str, Any]:
        try:
            return controller.pick_capture_point()
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.delete("/api/capture-points/{index}")
    def remove_capture_point(index: int) -> dict[str, Any]:
        try:
            return controller.remove_capture_point(index)
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    # ---------------------------------------------------------------- bot
    @app.post("/api/bot/start")
    def start_bot() -> dict[str, Any]:
        try:
            return controller.start()
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/bot/stop")
    def stop_bot() -> dict[str, Any]:
        return controller.stop()

    @app.post("/api/bot/toggle")
    def toggle_bot() -> dict[str, Any]:
        try:
            return controller.toggle()
        except ControllerError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    # ---------------------------------------------------------------- calibração
    @app.get("/api/calibration")
    def get_calibration() -> dict[str, Any]:
        return controller.calibration.snapshot()

    @app.post("/api/calibration/preview")
    def preview_calibration(
        payload: CalibrationOptionsPayload,
    ) -> dict[str, Any]:
        return controller.calibration.preview(
            payload.cols, payload.rows, payload.options
        )

    @app.post("/api/calibration/pick")
    def pick_calibration(payload: KeyPayload) -> dict[str, Any]:
        if controller.state_payload()["status"]["running"]:
            raise HTTPException(
                status_code=409,
                detail="Pare o bot antes de recalibrar.",
            )
        try:
            return controller.calibration.pick(payload.key)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except CalibrationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.post("/api/calibration/clear")
    def clear_calibration(payload: KeyPayload) -> dict[str, Any]:
        try:
            return controller.calibration.clear(payload.key)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/calibration/save")
    def save_calibration(payload: CalibrationOptionsPayload) -> dict[str, Any]:
        try:
            return controller.calibration.save(
                payload.cols, payload.rows, payload.options
            )
        except CalibrationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.get("/api/calibration/assets/{name}")
    def calibration_asset(name: str) -> FileResponse:
        try:
            path = controller.calibration.asset_path(name)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Exemplo não encontrado.") from exc
        return FileResponse(path)

    # ---------------------------------------------------------------- websocket
    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket) -> None:
        await websocket.accept()
        queue = await controller.subscribe()
        try:
            await websocket.send_json(
                {"type": "hello", "state": controller.state_payload()}
            )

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

    # ---------------------------------------------------------------- frontend
    @app.get("/", include_in_schema=False)
    def index() -> Any:
        if INDEX_HTML.is_file():
            return FileResponse(INDEX_HTML)
        return HTMLResponse(_FALLBACK_HTML)

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str) -> Any:
        candidate = (WEB_DIST / full_path).resolve()
        try:
            candidate.relative_to(WEB_DIST.resolve())
        except ValueError:
            raise HTTPException(status_code=404, detail="Arquivo não encontrado.")
        if candidate.is_file():
            return FileResponse(candidate)
        if INDEX_HTML.is_file():
            return FileResponse(INDEX_HTML)
        return HTMLResponse(_FALLBACK_HTML)

    return app


app = create_app()
