"""Ponto de entrada da interface React do bot.

Uso:
    python web_server.py

Serve a API em Python e o frontend compilado em ``web/dist``. Para editar o
visual com recarga automática, rode ``npm run dev`` dentro de ``web`` e abra
``http://127.0.0.1:5173``; o Vite encaminha ``/api`` e ``/ws`` para cá.
"""

from __future__ import annotations

from modules.dpi import make_dpi_aware

# Antes de importar pynput/pyautogui (feito pela API e pelo bot).
make_dpi_aware()

from server.main import main

__all__ = ["main"]


if __name__ == "__main__":
    main()
