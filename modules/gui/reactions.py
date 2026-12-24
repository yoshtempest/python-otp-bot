"""Reações por imagem do Mímico na janela Tk."""

from __future__ import annotations

from modules.gui.base import EditableState, GuiBase
from modules.gui.tk import tk, ttk
from modules.mimic.reactions import (
    add_reaction,
    describe,
    ensure_room,
    load_reactions,
    normalize_reaction,
    remove_reaction,
)


class ReactionsMixin(GuiBase):
    """Liga um recorte da tela às teclas que o Mímico deve apertar."""

    def _build_reactions(self, parent: ttk.Frame) -> None:
        """Cria o formulário e a lista de reações."""
        frame = ttk.LabelFrame(parent, text="Mímico: reações por imagem", padding=10)
        frame.pack(fill="x", pady=(8, 0))
        frame.columnconfigure(1, weight=1)
        ttk.Label(
            frame,
            text=(
                "Se a imagem aparecer durante a reprodução, a gravação espera, as "
                "teclas são pressionadas e ela continua de onde parou."
            ),
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
        ttk.Label(frame, text="Mensagem:").grid(row=1, column=0, sticky="w")
        self.reaction_message_entry = ttk.Entry(frame)
        self.reaction_message_entry.grid(row=1, column=1, sticky="ew", padx=(6, 0))
        ttk.Label(frame, text="Teclas:").grid(row=2, column=0, sticky="w", pady=(6, 0))
        self.reaction_keys_entry = ttk.Entry(frame)
        self.reaction_keys_entry.insert(0, "w a s d")
        self.reaction_keys_entry.grid(
            row=2, column=1, sticky="ew", padx=(6, 0), pady=(6, 0)
        )
        self.reaction_repeat = tk.BooleanVar(value=False)
        self.reaction_repeat_check = ttk.Checkbutton(
            frame,
            text="Repetir as teclas até a imagem sumir",
            variable=self.reaction_repeat,
        )
        self.reaction_repeat_check.grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(6, 0)
        )
        self.reaction_add_button = ttk.Button(
            frame, text="Selecionar imagem na tela", command=self._add_reaction
        )
        self.reaction_add_button.grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(6, 0)
        )
        self.reaction_list = tk.Listbox(frame, height=3, exportselection=False)
        self.reaction_list.grid(
            row=5, column=0, columnspan=2, sticky="ew", pady=(8, 0)
        )
        self.reaction_remove_button = ttk.Button(
            frame, text="Remover reação", command=self._remove_reaction
        )
        self.reaction_remove_button.grid(
            row=6, column=0, columnspan=2, sticky="w", pady=(6, 0)
        )
        self._refresh_reactions()

    def _refresh_reactions(self) -> None:
        self.reaction_list.delete(0, "end")
        for reaction in load_reactions():
            self.reaction_list.insert("end", describe(reaction))

    def _add_reaction(self) -> None:
        """Valida o formulário, recorta a tela e salva."""
        message = self.reaction_message_entry.get()
        keys = self.reaction_keys_entry.get()
        behavior = "while_visible" if self.reaction_repeat.get() else "once"
        try:
            normalize_reaction(message, keys, behavior)
            ensure_room()
            crop = self._pick_reaction_image()
            if crop is None:
                self._append_log("[Mímico] Seleção cancelada.\n")
                return
            item = add_reaction(message, keys, behavior, crop)
        except (OSError, TypeError, ValueError) as exc:
            self._append_log(f"[Mímico] {exc}\n")
            return
        self.reaction_message_entry.delete(0, "end")
        self._refresh_reactions()
        self._append_log(f"[Mímico] Reação adicionada: {describe(item)}\n")

    def _pick_reaction_image(self):
        """Esconde a janela, espera o arraste e devolve o recorte (ou None)."""
        from modules.calibration_ui.picker import RegionPicker
        from modules.capture.capture import ScreenCapture

        capture = ScreenCapture()
        self.root.withdraw()
        try:
            picker = RegionPicker(self.root, capture.bounds, "region")
            picker.window.lift()
            picker.window.focus_force()
            self.root.wait_window(picker.window)
            region = picker.result
            if region is None or region[2] <= 0 or region[3] <= 0:
                return None
            self.root.update()
            return capture.grab(region)
        finally:
            self.root.deiconify()

    def _remove_reaction(self) -> None:
        selected = self.reaction_list.curselection()
        if not selected:
            self._append_log("[Mímico] Selecione uma reação para remover.\n")
            return
        try:
            removed = remove_reaction(int(selected[0]))
        except (OSError, ValueError) as exc:
            self._append_log(f"[Mímico] {exc}\n")
        else:
            self._append_log(f"[Mímico] Reação removida: {describe(removed)}\n")
        self._refresh_reactions()

    def _set_reaction_widgets(self, state: EditableState) -> None:
        """Bloqueia a edição enquanto o bot está rodando."""
        if getattr(self, "_reaction_widgets_state", None) == state:
            return
        for widget in (
            self.reaction_message_entry,
            self.reaction_keys_entry,
            self.reaction_repeat_check,
            self.reaction_add_button,
            self.reaction_list,
            self.reaction_remove_button,
        ):
            widget.configure(state=state)
        self._reaction_widgets_state = state
