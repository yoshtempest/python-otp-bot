"""Log da interface e captura dos prints vindos da thread do bot."""

from __future__ import annotations

import io
import queue
import sys

from modules.gui.base import GuiBase


class _QueueWriter(io.TextIOBase):
    """Leva os prints do bot para a janela sem bloquear a thread dele."""

    def __init__(self, messages: queue.Queue[str]) -> None:
        """Guarda a fila para onde os prints serão enviados."""
        self.messages = messages

    def write(self, text: str) -> int:
        """Envia um texto para a fila de mensagens da janela."""
        if text:
            self.messages.put(text)
        return len(text)

    def flush(self) -> None:
        """Não faz nada: a fila já entrega as mensagens na hora."""
        return None


class LogMixin(GuiBase):
    """Filas de mensagens/eventos e área de texto do log."""

    def _init_logging(self) -> None:
        """Cria as filas de mensagens e eventos da janela."""
        self.messages = queue.Queue()
        self.events = queue.Queue()
        self.writer = _QueueWriter(self.messages)
        self.original_stdout = sys.stdout
        self.stdout_redirected = False

    def _start_capture(self) -> None:
        """Redireciona print() para a fila da janela."""
        sys.stdout = self.writer
        self.stdout_redirected = True

    def _restore_stdout(self) -> None:
        """Devolve print() ao terminal original."""
        if self.stdout_redirected:
            sys.stdout = self.original_stdout
            self.stdout_redirected = False

    def _log_from_thread(self, text: str) -> None:
        """Usado pela thread do bot; nunca toca no Tkinter."""
        self.messages.put(text)

    def _append_log(self, text: str) -> None:
        """Escreve um texto na área de log."""
        self.log.configure(state="normal")
        self.log.insert("end", text)
        self.log.see("end")
        self.log.configure(state="disabled")

    def _drain_log(self) -> None:
        """Passa as mensagens da fila para a área de log."""
        while True:
            try:
                text = self.messages.get_nowait()
            except queue.Empty:
                break
            self._append_log(text)
