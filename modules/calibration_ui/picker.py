"""Janela transparente usada para arrastar um retângulo sobre a tela."""

from __future__ import annotations

from modules.capture.capture import Region
from modules.gui.tk import tk


class RegionPicker:
    """Janela transparente para arrastar um retângulo na tela."""

    def __init__(self, parent: tk.Tk, bounds: Region, mode: str) -> None:
        """Cria a janela transparente da seleção."""
        self.result: Region | None = None
        self.mode = mode
        left, top, width, height = bounds
        self.origin = (left, top)
        self.start: tuple[int, int] | None = None
        self.rect = None

        self.window = tk.Toplevel(parent)
        self.window.overrideredirect(True)
        self.window.attributes("-topmost", True)
        self.window.attributes("-alpha", 0.35)
        self.window.geometry(f"{width}x{height}+{left}+{top}")

        self.canvas = tk.Canvas(
            self.window,
            width=width,
            height=height,
            highlightthickness=0,
            bg="#202020",
        )
        self.canvas.pack()
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.window.bind("<Escape>", self.on_cancel)
        self.canvas.focus_set()

    def on_press(self, event: tk.Event) -> None:
        """Marca o início do retângulo quando o botão é pressionado."""
        self.start = (event.x, event.y)
        if self.rect is not None:
            self.canvas.delete(self.rect)
        self.rect = self.canvas.create_rectangle(
            event.x, event.y, event.x, event.y, outline="#ff3333", width=3
        )

    def on_drag(self, event: tk.Event) -> None:
        """Atualiza o retângulo enquanto o mouse é arrastado."""
        if self.start is None or self.rect is None:
            return
        self.canvas.coords(self.rect, self.start[0], self.start[1], event.x, event.y)

    def on_release(self, event: tk.Event) -> None:
        """Finaliza o arraste e salva a região escolhida."""
        if self.start is None:
            return
        x1, y1 = self.start
        ox, oy = self.origin
        if self.mode == "point":
            self.result = (x1 + ox, y1 + oy, 1, 1)
        else:
            self.result = (
                min(x1, event.x) + ox,
                min(y1, event.y) + oy,
                abs(event.x - x1),
                abs(event.y - y1),
            )
        self.window.destroy()

    def on_cancel(self, event: tk.Event | None = None) -> None:
        """Cancela a seleção e fecha a janela."""
        self.result = None
        self.window.destroy()
