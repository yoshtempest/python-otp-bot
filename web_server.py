"""Ponto de entrada da interface React do bot.

Uso:
    python web_server.py

Serve a API em Python e o frontend compilado em ``web/dist``. Para editar o
visual com recarga automática, rode ``npm run dev`` dentro de ``web`` e abra
``http://127.0.0.1:5173``; o Vite encaminha ``/api`` e ``/ws`` para cá.
"""

from __future__ import annotations

import sys

from modules.dpi import make_dpi_aware

# Antes de importar pynput/pyautogui (feito pela API e pelo bot).
make_dpi_aware()

__all__ = ["main"]


def main(argv: list[str] | None = None) -> None:
    """Abre a interface do PC ou o servidor mobile do Mímico."""
    args = list(sys.argv[1:] if argv is None else argv)
    if "--mobile-mimic" in args:
        args.remove("--mobile-mimic")
        from mimic.mobile import main as mobile_main

        mobile_main(args)
        return

    from server.main import main as server_main

    server_main(args)


if __name__ == "__main__":
    main()
