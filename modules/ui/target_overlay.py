"""Marcador visual do alvo para o modo tester.

A janela é pequena e fica só sobre o inimigo, então não bloqueia cliques no
resto da tela. O fundo usa uma cor transparente quando o Windows permite; se
não permitir, cai para uma janela levemente opaca.
"""

from __future__ import annotations

import contextlib
import platform
import tkinter as tk

from modules.capture.capture import Point

_TRANSPARENT = "#010203"


class TargetOverlay:
    """Quadrado sobre o inimigo: azul ao selecionar, vermelho ao abater."""

    def __init__(self, parent: tk.Tk, size: int = 56) -> None:
        """Cria a janela transparente do marcador."""
        self.size = size
        self.width = size + 8
        self.height = size + 26

        self.window = tk.Toplevel(parent)
        self.window.overrideredirect(True)
        self.window.attributes("-topmost", True)

        self._transparent = False
        try:
            # No Windows, essa opção torna a cor escolhida invisível.
            self.window.attributes("-transparentcolor", _TRANSPARENT)
            background = _TRANSPARENT
            self._transparent = True
        except tk.TclError:
            background = "#101010"

        self.canvas = tk.Canvas(
            self.window,
            width=self.width,
            height=self.height,
            highlightthickness=0,
            bg=background,
        )
        self.canvas.pack()
        self.window.geometry(f"{self.width}x{self.height}+0+0")
        self.window.update_idletasks()
        self._make_click_through()
        self.window.withdraw()

    def _make_click_through(self) -> None:
        """No Windows, deixa os cliques passarem pelo marcador."""
        if platform.system() != "Windows":
            return
        import ctypes

        # Sem suporte do Windows a janela simplesmente fica opaca.
        with contextlib.suppress(AttributeError, OSError, ctypes.ArgumentError):
            hwnd = int(self.window.winfo_id())
            user32 = ctypes.windll.user32
            style = user32.GetWindowLongW(hwnd, -20)
            user32.SetWindowLongW(hwnd, -20, style | 0x00000020)

    def show(self, point: Point, killed: bool = False) -> None:
        """Move o marcador para ``point`` e troca a cor conforme o evento."""
        x, y = int(point[0]), int(point[1])
        half = self.size // 2
        self.window.geometry(f"+{x - half - 4}+{y - half - 20}")
        self.canvas.delete("marker")

        if killed:
            self.canvas.create_rectangle(
                4,
                20,
                self.width - 4,
                self.height - 4,
                fill="#ff0000",
                stipple="gray50",
                outline="#ff5555",
                width=4,
                tags="marker",
            )
            self.canvas.create_text(
                self.width // 2,
                10,
                text="ABATIDO",
                fill="#ff7777",
                font=("TkDefaultFont", 9, "bold"),
                tags="marker",
            )
        else:
            self.canvas.create_rectangle(
                4,
                20,
                self.width - 4,
                self.height - 4,
                outline="#00d0ff",
                width=2,
                tags="marker",
            )
            self.canvas.create_text(
                self.width // 2,
                10,
                text="ALVO",
                fill="#66ddff",
                font=("TkDefaultFont", 9, "bold"),
                tags="marker",
            )

        self.window.attributes("-alpha", 1.0 if self._transparent else 0.35)
        self.window.deiconify()
        self.window.lift()

    def hide(self) -> None:
        """Esconde o marcador sem destruir a janela."""
        self.canvas.delete("marker")
        self.window.withdraw()

    def destroy(self) -> None:
        """Fecha a janela do marcador."""
        try:
            self.window.destroy()
        except tk.TclError:
            pass
