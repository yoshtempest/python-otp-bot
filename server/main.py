"""Inicialização do servidor que conecta Python e React."""

from __future__ import annotations

import argparse
import threading
import time
import urllib.error
import urllib.request
import webbrowser


def _open_when_ready(url: str) -> None:
    """Espera a API responder e abre o navegador na interface."""
    health = f"{url}/api/health"
    for _ in range(60):
        try:
            with urllib.request.urlopen(health, timeout=0.5):
                break
        except (urllib.error.URLError, OSError, ValueError):
            time.sleep(0.2)
    webbrowser.open(url)


def main(argv: list[str] | None = None) -> None:
    """Sobe a API e o frontend compilado; abre o navegador por padrão."""
    parser = argparse.ArgumentParser(
        description="Serve a interface React e a API do bot OTP."
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="não abre o navegador automaticamente",
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="recarrega o servidor ao alterar arquivos Python",
    )
    args = parser.parse_args(argv)

    url = f"http://{args.host}:{args.port}"
    if not args.no_browser:
        threading.Thread(
            target=_open_when_ready, args=(url,), daemon=True
        ).start()

    import uvicorn

    uvicorn.run(
        "server.api:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level="info",
    )


if __name__ == "__main__":
    main()
