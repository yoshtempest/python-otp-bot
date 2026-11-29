"""Interface do bot: escolha do modo, iniciar/parar e log na própria janela.

Uso:
    python bot_gui.py

O modo padrão continua sendo "Teclado + mouse". Rodar ``python bot.py``
também continua funcionando exatamente como antes.
"""

from __future__ import annotations

try:
    import tkinter as tk
    from tkinter import messagebox, ttk
    from tkinter.scrolledtext import ScrolledText
except ImportError as exc:  # WSL costuma vir sem Tkinter
    raise SystemExit(
        "Tkinter não está instalado neste Python.\n"
        "Windows: reinstale o Python marcando 'tcl/tk and IDLE'.\n"
        "WSL: sudo apt install python3-tk (e use WSLg para abrir a janela)."
    ) from exc

import io
import queue
import sys
import threading

from bot import Bot
from modules.bot.modes import DEFAULT_MODE, BotMode, available_modes
from modules.dpi import make_dpi_aware
from modules.ui.target_overlay import TargetOverlay


class _QueueWriter(io.TextIOBase):
    """Leva os prints do bot para a janela sem bloquear a thread dele."""

    def __init__(self, messages: queue.Queue[str]) -> None:
        self.messages = messages

    def write(self, text: str) -> int:
        if text:
            self.messages.put(text)
        return len(text)

    def flush(self) -> None:
        return None


class BotApp:
    """Launcher simples: um modo por vez, com F6/ESC ainda ativos."""

    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("Bot OTP — escolha o modo")
        self.root.geometry("620x420")
        self.root.resizable(False, False)

        self.selected = tk.StringVar(value=DEFAULT_MODE.value)
        self.bot: Bot | None = None
        self.thread: threading.Thread | None = None
        self.messages: queue.Queue[str] = queue.Queue()
        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self.overlay: TargetOverlay | None = None
        self.writer = _QueueWriter(self.messages)
        self._original_stdout = sys.stdout
        self._stdout_redirected = False
        self.mode_buttons: list[ttk.Radiobutton] = []

        self._build()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(150, self._refresh)

    # --------------------------------------------------------------- interface
    def _build(self) -> None:
        main = ttk.Frame(self.root, padding=14)
        main.pack(fill="both", expand=True)

        ttk.Label(
            main,
            text="Escolha como o bot deve agir e clique em Iniciar.",
            font=("TkDefaultFont", 11, "bold"),
        ).pack(anchor="w", pady=(0, 10))

        modes = ttk.LabelFrame(main, text="Tipo de bot", padding=10)
        modes.pack(fill="x")

        for index, mode in enumerate(available_modes()):
            button = ttk.Radiobutton(
                modes,
                text=mode.label,
                value=mode.key.value,
                variable=self.selected,
            )
            button.grid(row=index * 2, column=0, sticky="w")
            self.mode_buttons.append(button)
            ttk.Label(
                modes,
                text="    " + mode.description,
                foreground="#666666",
            ).grid(row=index * 2 + 1, column=0, sticky="w", pady=(0, 8))

        controls = ttk.Frame(main)
        controls.pack(fill="x", pady=10)

        self.start_button = ttk.Button(controls, text="Iniciar", command=self._start)
        self.start_button.grid(row=0, column=0, padx=(0, 6))
        self.stop_button = ttk.Button(
            controls, text="Parar", command=self._stop, state="disabled"
        )
        self.stop_button.grid(row=0, column=1, padx=(0, 6))
        ttk.Button(controls, text="Sair", command=self._on_close).grid(row=0, column=2)

        self.status = ttk.Label(main, text="Parado.", foreground="#666666")
        self.status.pack(anchor="w", pady=(0, 8))

        ttk.Label(main, text="Log:").pack(anchor="w")
        self.log = ScrolledText(main, height=12, state="disabled", wrap="word")
        self.log.pack(fill="both", expand=True)

        self._set_radios("normal")

    # ------------------------------------------------------------------ ações
    def _set_radios(self, state: str) -> None:
        for button in self.mode_buttons:
            button.configure(state=state)

    def _start(self) -> None:
        if self.thread is not None and self.thread.is_alive():
            return
        try:
            mode = BotMode(self.selected.get())
        except ValueError:
            messagebox.showerror("Erro", "Escolha um tipo de bot válido.")
            return

        self.bot = Bot(mode=mode)
        self.bot.on_event = self._on_bot_event

        if self.overlay is not None and not self.bot.mode_config.show_target:
            self.overlay.destroy()
            self.overlay = None
        if self.bot.mode_config.show_target and self.overlay is None:
            self.overlay = TargetOverlay(self.root)

        self._append_log(f"\n--- {self.bot.mode_config.label} ---\n")
        sys.stdout = self.writer
        self._stdout_redirected = True

        self.thread = threading.Thread(target=self._run_bot, daemon=True)
        self.thread.start()

        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self._set_radios("disabled")
        self.status.configure(text="Iniciando...", foreground="#006600")

    def _run_bot(self) -> None:
        assert self.bot is not None
        try:
            self.bot.run()
        except Exception as exc:  # não derruba a janela por erro do bot
            self.messages.put(f"\nErro no bot: {exc}\n")

    def _on_bot_event(self, name: str, payload: object) -> None:
        """Chamada pela thread do bot: só enfileira, nunca toca no Tkinter."""
        self.events.put((name, payload))

    def _stop(self) -> None:
        if self.overlay is not None:
            self.overlay.hide()
        if self.bot is None:
            return
        self.bot.running.clear()
        self.bot.shutdown.set()
        self.status.configure(text="Encerrando...", foreground="#990000")

    def _on_close(self) -> None:
        self._stop()
        if self.thread is not None and self.thread.is_alive():
            self.thread.join(timeout=2.0)
        self._restore_stdout()
        if self.overlay is not None:
            self.overlay.destroy()
            self.overlay = None
        self.root.destroy()

    def _restore_stdout(self) -> None:
        if self._stdout_redirected:
            sys.stdout = self._original_stdout
            self._stdout_redirected = False

    # ----------------------------------------------------------------- estado
    def _append_log(self, text: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", text)
        self.log.see("end")
        self.log.configure(state="disabled")

    def _refresh(self) -> None:
        while True:
            try:
                text = self.messages.get_nowait()
            except queue.Empty:
                break
            self._append_log(text)

        while True:
            try:
                name, payload = self.events.get_nowait()
            except queue.Empty:
                break
            if self.overlay is not None and isinstance(payload, tuple) and len(payload) == 2:
                self.overlay.show(payload, killed=name == "enemy_killed")

        alive = self.thread is not None and self.thread.is_alive()
        if not alive and self.bot is not None:
            self._restore_stdout()
            self.start_button.configure(state="normal")
            self.stop_button.configure(state="disabled")
            self._set_radios("normal")
            self.status.configure(text="Parado.", foreground="#666666")
        elif self.bot is not None:
            if self.bot.running.is_set():
                self.status.configure(text="Ativo — F6 pausa.", foreground="#006600")
            else:
                self.status.configure(text="Pausado — F6 retoma.", foreground="#996600")

        self.root.after(150, self._refresh)


def main() -> None:
    make_dpi_aware()
    BotApp().root.mainloop()


if __name__ == "__main__":
    main()
