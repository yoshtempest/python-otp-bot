"""Contrato compartilhado pelos mixins da interface."""

from __future__ import annotations

import queue
import threading
from typing import Any, Literal

from modules.gui.tk import ScrolledText, tk, ttk

WidgetState = Literal["normal", "disabled", "readonly"]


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

    attack_keys: list[str]
    key_entry: tk.Entry
    key_list: tk.Listbox
    add_key_button: ttk.Button
    remove_key_button: ttk.Button
    _keys_widgets_state: WidgetState | None

    # ------------------------------------------------------------- contrato
    def _build(self) -> None:
        """Monta todos os widgets da janela."""
        raise NotImplementedError

    def _build_modes(self, parent: ttk.Frame) -> None:
        """Cria os botões de rádio, um para cada modo disponível."""
        raise NotImplementedError

    def _build_keys(self, parent: ttk.Frame) -> None:
        """Cria o campo, os botões e a lista de teclas de ataque."""
        raise NotImplementedError

    def _build_controls(self, parent: ttk.Frame) -> None:
        """Cria os botões Iniciar, Parar e Sair."""
        raise NotImplementedError

    def _build_log(self, parent: ttk.Frame) -> None:
        """Cria a área de texto onde os prints aparecem."""
        raise NotImplementedError

    def _set_radios(self, state: WidgetState) -> None:
        """Habilita ou desabilita a escolha de modo."""
        raise NotImplementedError

    def _refresh_key_list(self) -> None:
        """Redesenha a lista com as teclas em uso."""
        raise NotImplementedError

    def _log_current_keys(self) -> None:
        """Mostra no log a lista completa depois de cada alteração."""
        raise NotImplementedError

    def _add_keys(self) -> None:
        """Adiciona uma ou mais teclas informadas no campo de texto."""
        raise NotImplementedError

    def _remove_key(self) -> None:
        """Remove a tecla selecionada na lista (ou as teclas digitadas)."""
        raise NotImplementedError

    def _set_key_widgets(self, state: WidgetState) -> None:
        """Habilita ou desabilita a edição enquanto o bot está rodando."""
        raise NotImplementedError

    def _init_logging(self) -> None:
        """Cria as filas de mensagens e eventos da janela."""
        raise NotImplementedError

    def _start_capture(self) -> None:
        """Redireciona print() para a fila da janela."""
        raise NotImplementedError

    def _restore_stdout(self) -> None:
        """Devolve print() ao terminal original."""
        raise NotImplementedError

    def _append_log(self, text: str) -> None:
        """Escreve um texto na área de log."""
        raise NotImplementedError

    def _log_from_thread(self, text: str) -> None:
        """Envia um texto do bot para a fila de log, sem tocar no Tkinter."""
        raise NotImplementedError

    def _drain_log(self) -> None:
        """Passa as mensagens da fila para a área de log."""
        raise NotImplementedError

    def _drain_events(self) -> None:
        """Aplica os eventos do bot no marcador visual."""
        raise NotImplementedError

    def _start(self) -> None:
        """Cria o bot e inicia a thread que o executa."""
        raise NotImplementedError

    def _run_bot(self) -> None:
        """Executa o bot e avisa a janela se houver erro."""
        raise NotImplementedError

    def _on_bot_event(self, name: str, payload: object) -> None:
        """Recebe eventos da thread do bot e os coloca na fila."""
        raise NotImplementedError

    def _stop(self) -> None:
        """Pede para o bot parar e esconde o marcador."""
        raise NotImplementedError

    def _on_close(self) -> None:
        """Para o bot, libera recursos e fecha a janela."""
        raise NotImplementedError

    def _refresh(self) -> None:
        """Atualiza log e botões a cada 150 milissegundos."""
        raise NotImplementedError

    def _sync_controls(self, alive: bool) -> None:
        """Ajusta botões e status conforme o bot está ativo ou parado."""
        raise NotImplementedError
