"""Marcador do alvo (modo tester) em uma thread própria do Tkinter.

O bot avisa a posição do inimigo pela thread de execução. Como o Tkinter só
pode ser manipulado na thread que criou a janela, esta classe mantém um loop
Tk dedicado e recebe comandos por fila.
"""

from __future__ import annotations

import queue
import threading
from typing import Any

from modules.dpi import make_dpi_aware

make_dpi_aware()

from modules.gui.tk import tk
from modules.ui.target_overlay import TargetOverlay


class ThreadedOverlay:
    """Cria o marcador sob demanda e o atualiza por comandos enfileirados."""

    def __init__(self) -> None:
        self._commands: queue.Queue[tuple[str, Any]] = queue.Queue()
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()

    def start(self) -> None:
        """Inicia a thread do Tkinter se ela ainda não estiver ativa."""
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._thread = threading.Thread(
                target=self._run, name="target-overlay", daemon=True
            )
            self._thread.start()

    def show(self, point: tuple[int, int], killed: bool = False) -> None:
        """Pede ao marcador para aparecer na posição informada."""
        self.start()
        self._commands.put(("show", (point, killed)))

    def hide(self) -> None:
        """Pede ao marcador para desaparecer sem fechar a thread."""
        if self._thread is not None and self._thread.is_alive():
            self._commands.put(("hide", None))

    def close(self) -> None:
        """Encerra o loop do Tkinter e espera a thread terminar."""
        thread = self._thread
        if thread is None:
            return
        self._commands.put(("close", None))
        thread.join(timeout=2.0)
        self._thread = None

    def _run(self) -> None:
        """Cria o Tk e processa os comandos até receber ``close``."""
        root = tk.Tk()
        root.withdraw()
        try:
            overlay = TargetOverlay(root)
        except Exception as exc:  # noqa: BLE001 - marcador é opcional
            print(f"[Overlay] Falha ao criar o marcador: {exc}")
            root.destroy()
            return

        def poll() -> None:
            try:
                while True:
                    command, payload = self._commands.get_nowait()
                    if command == "show":
                        point, killed = payload
                        overlay.show(point, killed=killed)
                    elif command == "hide":
                        overlay.hide()
                    elif command == "close":
                        root.quit()
                        return
            except queue.Empty:
                pass
            root.after(50, poll)

        root.after(50, poll)
        try:
            root.mainloop()
        finally:
            try:
                overlay.destroy()
            except Exception:  # noqa: BLE001,S110 - janela já pode ter sido destruída
                pass
            try:
                root.destroy()
            except Exception:  # noqa: BLE001,S110 - o loop já pode ter encerrado
                pass
