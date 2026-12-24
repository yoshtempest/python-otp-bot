"""Contrato compartilhado pelos mixins da interface."""

from __future__ import annotations

import queue
import threading
from typing import Any, Literal

from modules.gui.tk import ScrolledText, tk, ttk

WidgetState = Literal["normal", "disabled", "readonly"]
EditableState = Literal["normal", "disabled"]


class GuiBase:
    """Atributos e assinaturas usados por layout, log e execução."""

    root: tk.Tk
    mode_vars: dict[str, tk.BooleanVar]

    bot: Any | None
    thread: threading.Thread | None
    overlay: Any | None

    messages: queue.Queue[str]
    events: queue.Queue[tuple[str, object]]
    writer: Any
    original_stdout: Any
    stdout_redirected: bool

    mode_buttons: list[ttk.Checkbutton]
    start_button: ttk.Button
    stop_button: ttk.Button
    status: ttk.Label
    log: ScrolledText
    canvas: tk.Canvas
    content_frame: ttk.Frame
    _content_window: int
    fullscreen_button: ttk.Button
    fullscreen: bool

    attack_keys: list[str]
    loop_interval: tk.StringVar
    loop_interval_spin: ttk.Spinbox
    key_entry: tk.Entry
    key_list: tk.Listbox
    add_key_button: ttk.Button
    remove_key_button: ttk.Button
    _keys_widgets_state: EditableState | None

    capture_points: list[tuple[int, int]]
    capture_list: tk.Listbox
    add_capture_button: ttk.Button
    remove_capture_button: ttk.Button
    _capture_widgets_state: EditableState | None
    _capturing_point: bool
    _capture_listener: Any | None

    mimic_action: tk.StringVar
    mimic_recording: tk.StringVar
    mimic_loop: tk.BooleanVar
    mimic_combo: ttk.Combobox
    mimic_record_radio: ttk.Radiobutton
    mimic_play_radio: ttk.Radiobutton
    mimic_loop_check: ttk.Checkbutton
    mimic_refresh_button: ttk.Button
    mimic_delete_button: ttk.Button
    _mimic_widgets_state: EditableState | None

    reaction_message_entry: ttk.Entry
    reaction_keys_entry: ttk.Entry
    reaction_repeat: tk.BooleanVar
    reaction_repeat_check: ttk.Checkbutton
    reaction_add_button: ttk.Button
    reaction_list: tk.Listbox
    reaction_remove_button: ttk.Button
    _reaction_widgets_state: EditableState | None
    crazy_rules: list[dict]
    crazy_trigger_entry: ttk.Entry
    crazy_extra_entry: ttk.Entry
    crazy_chance: tk.StringVar
    crazy_chance_spin: ttk.Spinbox
    crazy_add_button: ttk.Button
    crazy_list: tk.Listbox
    crazy_remove_button: ttk.Button
    _crazy_widgets_state: EditableState | None

    music_status: ttk.Label
    set_music_button: ttk.Button
    clear_music_button: ttk.Button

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

    def _toggle_fullscreen(self) -> None:
        """Alterna entre janela normal e tela cheia."""
        raise NotImplementedError

    def _exit_fullscreen(self, _event: tk.Event | None = None) -> None:
        """Sai da tela cheia pelo ESC sem fechar o bot."""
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

    def _set_key_widgets(self, state: EditableState) -> None:
        """Habilita ou desabilita a edição enquanto o bot está rodando."""
        raise NotImplementedError

    def _build_capture_points(self, parent: ttk.Frame) -> None:
        """Cria a lista e botões para pontos do O mais honrado."""
        raise NotImplementedError

    def _refresh_capture_list(self) -> None:
        """Redesenha a lista de pontos em uso."""
        raise NotImplementedError

    def _log_current_capture_points(self) -> None:
        """Mostra no log os pontos completos após cada alteração."""
        raise NotImplementedError

    def _add_capture_point(self) -> None:
        """Adiciona a posição atual do mouse como ponto do O mais honrado."""
        raise NotImplementedError

    def _remove_capture_point(self) -> None:
        """Remove o ponto selecionado na lista."""
        raise NotImplementedError

    def _set_capture_widgets(self, state: EditableState) -> None:
        """Habilita ou desabilita a edição enquanto o bot está rodando."""
        raise NotImplementedError

    def _build_mimic(self, parent: ttk.Frame) -> None:
        """Cria a escolha de gravar/reproduzir e a lista de gravações."""
        raise NotImplementedError

    def _refresh_mimic_list(self) -> None:
        """Recarrega as gravações disponíveis na caixa de seleção."""
        raise NotImplementedError

    def _set_mimic_widgets(self, state: EditableState) -> None:
        """Habilita ou desabilita os controles do mímico."""
        raise NotImplementedError

    def _build_reactions(self, parent: ttk.Frame) -> None:
        """Cria o editor de reações por imagem do Mímico."""
        raise NotImplementedError

    def _set_reaction_widgets(self, state: EditableState) -> None:
        """Habilita ou desabilita o editor de reações."""
        raise NotImplementedError

    def _build_music(self, parent: ttk.Frame) -> None:
        """Cria os controles da música de fundo."""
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
