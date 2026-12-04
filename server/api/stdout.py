"""Tee de stdout para enviar logs ao navegador."""

from __future__ import annotations

import contextlib
from typing import Any

from server.controller import AppController


class StdoutTee:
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
