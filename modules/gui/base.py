"""Contrato compartilhado pelos mixins da interface."""

from __future__ import annotations

import queue
import threading
from typing import Any

from modules.gui.tk import ScrolledText, tk, ttk


class GuiBase:
    """Atributos e assinaturas usados por layout, log e execução."""

    root: tk.Tk
    selected: tk.StringVar

    bot: Any | None
    thread: threading.Thread | None
    overlay: Any | None

    messages: queue.Queue[str]
    events: queue.Queue[tuple[str, object]]
    writer: Any
    original_stdout: Any
    stdout_redirected: bool

    mode_buttons: list[ttk.Radiobutton]
    start_button: ttk.Button
    stop_button: ttk.Button
    status: ttk.Label
    log: ScrolledText

    # ------------------------------------------------------------- contrato
    def _build(self) -> None:
        raise NotImplementedError

    def _build_modes(self, parent: ttk.Frame) -> None:
        raise NotImplementedError

    def _build_controls(self, parent: ttk.Frame) -> None:
        raise NotImplementedError

    def _build_log(self, parent: ttk.Frame) -> None:
        raise NotImplementedError

    def _set_radios(self, state: str) -> None:
        raise NotImplementedError

    def _init_logging(self) -> None:
        raise NotImplementedError

    def _start_capture(self) -> None:
        raise NotImplementedError

    def _restore_stdout(self) -> None:
        raise NotImplementedError

    def _append_log(self, text: str) -> None:
        raise NotImplementedError

    def _drain_log(self) -> None:
        raise NotImplementedError

    def _drain_events(self) -> None:
        raise NotImplementedError

    def _start(self) -> None:
        raise NotImplementedError

    def _run_bot(self) -> None:
        raise NotImplementedError

    def _on_bot_event(self, name: str, payload: object) -> None:
        raise NotImplementedError

    def _stop(self) -> None:
        raise NotImplementedError

    def _on_close(self) -> None:
        raise NotImplementedError

    def _refresh(self) -> None:
        raise NotImplementedError

    def _sync_controls(self, alive: bool) -> None:
        raise NotImplementedError
