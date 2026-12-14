"""Controles do modo Mímico na janela Tk."""

from __future__ import annotations

from modules.gui.base import EditableState, GuiBase
from modules.gui.tk import messagebox, ttk
from modules.mimic.storage import delete_recording, list_recordings


class MimicMixin(GuiBase):
    """Escolhe entre gravar e reproduzir e qual gravação usar."""

    def _build_mimic(self, parent: ttk.Frame) -> None:
        """Cria a escolha de ação e a caixa de gravações."""
        frame = ttk.LabelFrame(parent, text="Mímico", padding=10)
        frame.pack(fill="x", pady=(8, 0))
        frame.columnconfigure(0, weight=1)

        ttk.Label(
            frame,
            text=(
                "Grave seus movimentos ou escolha uma gravação para reproduzir. "
                "F6 inicia e pausa; ao pausar uma gravação, ela é salva."
            ),
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))

        actions = ttk.Frame(frame)
        actions.grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 6))
        self.mimic_record_radio = ttk.Radiobutton(
            actions, text="Gravar", value="record", variable=self.mimic_action
        )
        self.mimic_record_radio.pack(side="left", padx=(0, 10))
        self.mimic_play_radio = ttk.Radiobutton(
            actions, text="Reproduzir", value="play", variable=self.mimic_action
        )
        self.mimic_play_radio.pack(side="left")

        self.mimic_loop_check = ttk.Checkbutton(
            frame,
            text="Repetir em loop até F6 parar",
            variable=self.mimic_loop,
        )
        self.mimic_loop_check.grid(row=2, column=0, columnspan=2, sticky="w", pady=(0, 6))

        self.mimic_combo = ttk.Combobox(
            frame,
            textvariable=self.mimic_recording,
            state="readonly",
        )
        self.mimic_combo.grid(row=3, column=0, sticky="ew", padx=(0, 6))

        self.mimic_refresh_button = ttk.Button(
            frame, text="Atualizar lista", command=self._refresh_mimic_list
        )
        self.mimic_refresh_button.grid(row=3, column=1, sticky="w")

        self.mimic_delete_button = ttk.Button(
            frame, text="Excluir gravação", command=self._delete_mimic_recording
        )
        self.mimic_delete_button.grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(6, 0)
        )

    def _delete_mimic_recording(self) -> None:
        """Exclui a gravação escolhida, com confirmação."""
        name = self.mimic_recording.get()
        if not name:
            self._append_log("[Mímico] Escolha uma gravação para excluir.\n")
            return
        if not messagebox.askyesno("Excluir gravação", f"Excluir {name}?"):
            return
        try:
            deleted = delete_recording(name)
        except (OSError, ValueError) as exc:
            self._append_log(f"[Mímico] Falha ao excluir {name}: {exc}\n")
            return
        if deleted:
            self._append_log(f"[Mímico] Gravação excluída: {name}\n")
        else:
            self._append_log(f"[Mímico] Gravação não encontrada: {name}\n")
        self._refresh_mimic_list()

    def _refresh_mimic_list(self) -> None:
        """Recarrega as gravações disponíveis na caixa de seleção."""
        names = list_recordings()
        self.mimic_combo.configure(values=names)
        if self.mimic_recording.get() not in names:
            self.mimic_recording.set(names[0] if names else "")

    def _set_mimic_widgets(self, state: EditableState) -> None:
        """Habilita ou desabilita os controles enquanto o bot está rodando."""
        if getattr(self, "_mimic_widgets_state", None) == state:
            return
        for widget in (
            self.mimic_record_radio,
            self.mimic_play_radio,
            self.mimic_loop_check,
            self.mimic_refresh_button,
            self.mimic_delete_button,
        ):
            widget.configure(state=state)
        self.mimic_combo.configure(
            state="readonly" if state == "normal" else "disabled"
        )
        self._mimic_widgets_state = state
