"""Execução do bot em thread separada e sincronização com a janela."""

from __future__ import annotations

import queue
import threading

import config as cfg
from bot import Bot
from modules.attack_keys import parse_loop_interval
from modules.bot.modes import BotMode, mode_config, normalize_modes
from modules.calibration import apply_to_config
from modules.gui.base import GuiBase
from modules.gui.tk import messagebox
from modules.profile import PROFILE
from modules.ui.target_overlay import TargetOverlay


class RunnerMixin(GuiBase):
    """Inicia, para e acompanha o bot sem travar o Tkinter."""

    def _selected_modes(self) -> list[BotMode] | None:
        """Lê os modos marcados e valida a combinação."""
        keys = [key for key, variable in self.mode_vars.items() if variable.get()]
        if not keys:
            messagebox.showerror("Erro", "Escolha pelo menos um modo.")
            return None
        try:
            return normalize_modes(keys)
        except ValueError as exc:
            messagebox.showerror("Modos incompatíveis", str(exc))
            return None

    def _setup_overlay(self) -> None:
        """Cria ou remove a janela do marcador conforme o modo."""
        assert self.bot is not None
        show_target = any(mode_config(mode).show_target for mode in self.bot.modes)
        if self.overlay is not None and not show_target:
            self.overlay.destroy()
            self.overlay = None
        if show_target and self.overlay is None:
            self.overlay = TargetOverlay(self.root)

    def _start(self) -> None:
        """Cria o bot e inicia a thread que o executa."""
        if self.thread is not None and self.thread.is_alive():
            return

        modes = self._selected_modes()
        if modes is None:
            return

        loop_interval = None
        if BotMode.KEYBOARD_ONLY in modes:
            try:
                loop_interval = parse_loop_interval(self.loop_interval.get())
            except ValueError as exc:
                messagebox.showerror("Tempo entre loops", str(exc))
                return

        # Relê a calibração salva (o assistente do Bobby grava em outro processo).
        apply_to_config(cfg)
        self.bot = Bot(
            modes=modes,
            attack_keys=tuple(self.attack_keys),
            loop_interval=loop_interval,
            capture_points=tuple(self.capture_points),
            mimic_action=self.mimic_action.get(),
            mimic_recording=self.mimic_recording.get() or None,
            mimic_loop=self.mimic_loop.get(),
            crazy_rules=tuple(self.crazy_rules),
        )
        self.bot.on_event = self._on_bot_event
        self._setup_overlay()

        labels = ", ".join(mode_config(mode).label for mode in modes)
        self._append_log(f"\n--- {labels} ---\n")
        self._start_capture()

        self.thread = threading.Thread(target=self._run_bot, daemon=True)
        self.thread.start()

        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self._set_radios("disabled")
        self._set_key_widgets("disabled")
        self._set_capture_widgets("disabled")
        self.status.configure(text="Iniciando...", foreground="#006600")

    def _run_bot(self) -> None:
        """Executa o bot e avisa a janela se houver erro."""
        assert self.bot is not None
        try:
            self.bot.run()
        except Exception as exc:  # noqa: BLE001 - não derruba a janela por erro do bot
            self._log_from_thread(f"\nErro no bot: {exc}\n")

    def _on_bot_event(self, name: str, payload: object) -> None:
        """Chamada pela thread do bot: só enfileira, nunca toca no Tkinter."""
        # Tkinter só aceita uso na thread da janela. A fila faz a ponte segura.
        self.events.put((name, payload))

    def _drain_events(self) -> None:
        """Aplica os eventos do bot no marcador visual."""
        while True:
            try:
                name, payload = self.events.get_nowait()
            except queue.Empty:
                break
            if (
                self.overlay is not None
                and isinstance(payload, tuple)
                and len(payload) == 2
            ):
                self.overlay.show(payload, killed=name == "enemy_killed")

    def _stop(self) -> None:
        """Pede para o bot parar e esconde o marcador."""
        if self.overlay is not None:
            self.overlay.hide()
        if self.bot is None:
            return
        self.bot.running.clear()
        PROFILE.tick(False)
        self.bot.shutdown.set()
        self.status.configure(text="Encerrando...", foreground="#990000")

    def _on_close(self) -> None:
        """Para o bot, libera recursos e fecha a janela."""
        self._stop()
        listener = getattr(self, "_capture_listener", None)
        if listener is not None:
            try:
                listener.stop()
            except Exception as exc:  # noqa: BLE001 - stop do listener é best-effort
                print(f"[Pontos] Falha ao parar listener: {exc}")
            self._capture_listener = None
        if self.thread is not None and self.thread.is_alive():
            self.thread.join(timeout=2.0)
        self._restore_stdout()
        if self.overlay is not None:
            self.overlay.destroy()
            self.overlay = None
        self.root.destroy()

    def _refresh(self) -> None:
        """Atualiza log e botões a cada 150 milissegundos."""
        self._drain_log()
        self._drain_events()

        alive = self.thread is not None and self.thread.is_alive()
        self._set_key_widgets("normal" if not alive else "disabled")
        self._set_capture_widgets("normal" if not alive else "disabled")
        self._set_mimic_widgets("normal" if not alive else "disabled")
        self._set_reaction_widgets("normal" if not alive else "disabled")
        self._set_crazy_widgets("normal" if not alive else "disabled")
        self._sync_controls(alive)
        self.root.after(150, self._refresh)

    def _sync_controls(self, alive: bool) -> None:
        """Ajusta botões e status conforme o bot está ativo ou parado."""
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
                self.status.configure(
                    text="Pausado — F6 retoma.", foreground="#996600"
                )
