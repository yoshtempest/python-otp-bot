"""Servidor do Mímico para Android/Termux, sem pynput nem FastAPI.

Roda com a biblioteca padrão + adb:

    python web_server.py --mobile-mimic
    # ou
    python mimic/mobile.py
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import threading
import webbrowser
from http.server import ThreadingHTTPServer
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mimic.mobile_http import MobileHandler
from mimic.mobile_state import MobileMimic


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
