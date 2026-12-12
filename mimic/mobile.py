"""Servidor do Mímico para Android/Termux, sem pynput nem FastAPI.

Roda com a biblioteca padrão + adb:

    python web_server.py --mobile-mimic
    # ou
    python mimic/mobile.py
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules.mimic.android import (
    AndroidAdbPlayer,
    AndroidAdbRecorder,
    adb_available,
)
from modules.mimic.storage import (
    list_recordings,
    load_recording,
    save_recording,
)

HTML_PATH = Path(__file__).resolve().parent / "mobile.html"
RECORD_COUNTDOWN = 3.0


def _drop_stop_tap(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Remove o toque no botão 'Parar', que o getevent grava antes do stop."""
    if not events:
        return events
    last = events[-1]
    if last.get("type") != "touch":
        return events
    if int(last.get("duration", 0)) > 350:
        return events
    distance = abs(int(last.get("end_x", 0)) - int(last.get("x", 0)))
    distance += abs(int(last.get("end_y", 0)) - int(last.get("y", 0)))
    return events[:-1] if distance <= 30 else events


class MobileMimic:
    """Estado compartilhado entre o servidor HTTP e o adb."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._log: deque[str] = deque(maxlen=600)
        self._recorder: AndroidAdbRecorder | None = None
        self._player: AndroidAdbPlayer | None = None
        self._last_recording: str | None = None
        self._adb_checked_at = 0.0
        self._adb_ok = False

    def log(self, text: str) -> None:
        line = str(text).rstrip() + "\n"
        with self._lock:
            self._log.append(line)
        print(line, end="", flush=True)

    def _adb_ready(self, force: bool = False) -> bool:
        now = time.monotonic()
        with self._lock:
            if not force and now - self._adb_checked_at < 2.0:
                return self._adb_ok
        try:
            ready = adb_available()
        except Exception:  # noqa: BLE001 - adb ausente/instável
            ready = False
        with self._lock:
            self._adb_checked_at = now
            self._adb_ok = ready
        return ready

    def _require_adb(self) -> None:
        if not self._adb_ready(force=True):
            raise RuntimeError(
                "ADB sem dispositivo. Rode `pkg install android-tools`, ative a "
                "depuração sem fio e faça `adb pair` + `adb connect 127.0.0.1:PORTA`."
            )

    def state(self) -> dict[str, Any]:
        """Retrato consumido pela página mobile."""
        adb = self._adb_ready()
        with self._lock:
            recorder = self._recorder
            player = self._player
            return {
                "adb": adb,
                "recording": bool(recorder is not None and recorder.active),
                "playing": bool(player is not None and player.active),
                "recordings": list_recordings(),
                "last_recording": self._last_recording,
                "log": "".join(self._log),
            }

    def start_recording(self) -> None:
        """Começa a gravar toques/teclas do Android."""
        with self._lock:
            if self._recorder is not None or self._player is not None:
                raise RuntimeError("Já existe uma gravação ou reprodução em andamento.")
        self._require_adb()
        self.log(
            f"Gravando em {RECORD_COUNTDOWN:g}s… troque para o jogo agora."
        )
        time.sleep(RECORD_COUNTDOWN)
        recorder = AndroidAdbRecorder(on_log=self.log)
        recorder.start()
        with self._lock:
            self._recorder = recorder

    def stop_recording(self) -> None:
        """Encerra a gravação e salva o JSON."""
        with self._lock:
            recorder = self._recorder
            self._recorder = None
        if recorder is None:
            return
        events = _drop_stop_tap(recorder.stop())
        path = save_recording(events)
        self._last_recording = path.name
        self.log(f"Gravação salva: {path.name} ({len(events)} evento(s)).")

    def play(self, recording: str | None) -> None:
        """Reproduz uma gravação escolhida."""
        if not recording:
            raise RuntimeError("Escolha uma gravação.")
        with self._lock:
            if self._recorder is not None or self._player is not None:
                raise RuntimeError("Já existe uma gravação ou reprodução em andamento.")
        self._require_adb()
        events = load_recording(recording)
        if not events:
            raise RuntimeError("A gravação está vazia.")
        player = AndroidAdbPlayer(
            events,
            should_continue=lambda: True,
            on_finished=self._player_finished,
            on_log=self.log,
        )
        with self._lock:
            self._player = player
        player.start()
        self.log(f"Reproduzindo {recording} ({len(events)} evento(s)).")

    def _player_finished(self, completed: bool) -> None:
        with self._lock:
            self._player = None
        self.log("Reprodução concluída." if completed else "Reprodução encerrada.")

    def stop(self) -> None:
        """Para gravação (salvando) e reprodução."""
        with self._lock:
            recorder = self._recorder
            self._recorder = None
            player = self._player
            self._player = None
        if recorder is not None:
            events = _drop_stop_tap(recorder.stop())
            path = save_recording(events)
            self._last_recording = path.name
            self.log(f"Gravação salva: {path.name} ({len(events)} evento(s)).")
        if player is not None:
            player.stop()
            self.log("Reprodução interrompida.")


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


def _open_browser(url: str) -> None:
    if shutil.which("termux-open-url"):
        try:
            subprocess.run(["termux-open-url", url], check=False, timeout=10)
            return
        except (OSError, subprocess.SubprocessError):
            pass
    webbrowser.open(url)


def main(argv: list[str] | None = None) -> None:
    """Sobe o servidor mobile do Mímico."""
    parser = argparse.ArgumentParser(
        description="Mímico mobile: grava/reproduz toques no Android via ADB."
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--adb", default=None, help="caminho do executável adb")
    parser.add_argument("--serial", default=None, help="serial do adb (opcional)")
    args = parser.parse_args(argv)

    if args.adb:
        import os

        os.environ["MIMIC_ADB"] = args.adb
    if args.serial:
        import os

        os.environ["MIMIC_ADB_SERIAL"] = args.serial

    mimic = MobileMimic()
    handler = type("BoundMobileHandler", (MobileHandler,), {"mimic": mimic})
    server = ThreadingHTTPServer((args.host, args.port), handler)
    server.daemon_threads = True

    display_host = "127.0.0.1" if args.host in ("0.0.0.0", "::") else args.host
    url = f"http://{display_host}:{args.port}"
    print(f"Mímico mobile em {url}")
    print("Termux: pkg install android-tools; adb pair ...; adb connect ...")
    if not args.no_browser:
        threading.Thread(target=_open_browser, args=(url,), daemon=True).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando...")
    finally:
        server.server_close()
        mimic.stop()


if __name__ == "__main__":
    main()
