"""HTTP mínimo do servidor mobile do Mímico."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import Any

from mimic.mobile_state import MobileMimic

HTML_PATH = Path(__file__).resolve().parent / "mobile.html"


class MobileHandler(BaseHTTPRequestHandler):
    """Rotas mínimas: página, estado, gravar, reproduzir e parar."""

    mimic: MobileMimic

    def _send(
        self,
        status: int,
        body: bytes,
        content_type: str,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8")

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or 0)
        raw = self.rfile.read(length) if length else b""
        if not raw:
            return {}
        data = json.loads(raw.decode("utf-8"))
        return data if isinstance(data, dict) else {}

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            html = HTML_PATH.read_text(encoding="utf-8")
            self._send(200, html.encode("utf-8"), "text/html; charset=utf-8")
        elif self.path == "/api/state":
            self._json(200, self.mimic.state())
        elif self.path == "/api/health":
            self._json(200, {"ok": True})
        elif self.path == "/favicon.ico":
            self._send(204, b"", "image/x-icon")
        else:
            self._json(404, {"detail": "Rota não encontrada."})

    def do_POST(self) -> None:
        try:
            if self.path == "/api/record/start":
                self.mimic.start_recording()
            elif self.path == "/api/record/stop":
                self.mimic.stop_recording()
            elif self.path == "/api/play":
                self.mimic.play(self._read_json().get("recording"))
            elif self.path == "/api/stop":
                self.mimic.stop()
            else:
                self._json(404, {"detail": "Rota não encontrada."})
                return
        except FileNotFoundError as exc:
            self._json(404, {"detail": str(exc)})
            return
        except (ValueError, TypeError) as exc:
            self._json(400, {"detail": str(exc)})
            return
        except Exception as exc:  # noqa: BLE001 - adb/arquivo podem falhar
            self._json(409, {"detail": str(exc)})
            return
        self._json(200, self.mimic.state())

    def log_message(self, _format: str, *_args: object) -> None:
        """Silencia o log de acesso para não poluir o console do Termux."""
