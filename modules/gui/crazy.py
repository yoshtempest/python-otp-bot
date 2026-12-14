"""Editor de regras do modo Crazy na janela Tk."""

from __future__ import annotations

import config as cfg
from modules.gui.base import EditableState, GuiBase
from modules.gui.tk import tk, ttk


class CrazyMixin(GuiBase):
    """Adiciona e remove regras 'tecla gatilho -> extra (chance%)'."""

    def _build_crazy(self, parent: ttk.Frame) -> None:
        """Cria o formulário e a lista de regras."""
        frame = ttk.LabelFrame(parent, text="Crazy (deslizes)", padding=10)
        frame.pack(fill="x", pady=(8, 0))
        frame.columnconfigure(0, weight=1)

        ttk.Label(
            frame,
            text=(
                "Quando a tecla gatilho aparecer na gravação, há uma chance "
                "de enviar a tecla extra. No loop, W↔S e A↔D invertem a cada volta."
            ),
        ).grid(row=0, column=0, columnspan=6, sticky="w", pady=(0, 6))

        self.crazy_trigger_entry = ttk.Entry(frame, width=8)
        self.crazy_trigger_entry.grid(row=1, column=0, sticky="w")
        ttk.Label(frame, text="→").grid(row=1, column=1, padx=4)
        self.crazy_extra_entry = ttk.Entry(frame, width=8)
        self.crazy_extra_entry.grid(row=1, column=2, sticky="w")
        self.crazy_chance_spin = ttk.Spinbox(
            frame,
            from_=0,
            to=100,
            width=5,
            textvariable=self.crazy_chance,
        )
        self.crazy_chance_spin.grid(row=1, column=3, padx=(8, 2))
        ttk.Label(frame, text="%").grid(row=1, column=4, padx=(0, 8))
        self.crazy_add_button = ttk.Button(
            frame, text="Adicionar regra", command=self._add_crazy_rule
        )
        self.crazy_add_button.grid(row=1, column=5, sticky="e")

        self.crazy_list = tk.Listbox(frame, height=4, exportselection=False)
        self.crazy_list.grid(row=2, column=0, columnspan=6, sticky="ew", pady=(8, 0))

        self.crazy_remove_button = ttk.Button(
            frame, text="Remover regra", command=self._remove_crazy_rule
        )
        self.crazy_remove_button.grid(row=3, column=0, sticky="w", pady=(6, 0))

        self._refresh_crazy_list()

    def _refresh_crazy_list(self) -> None:
        """Redesenha a lista de regras."""
        self.crazy_list.delete(0, "end")
        for rule in self.crazy_rules:
            self.crazy_list.insert(
                "end",
                f"{rule['trigger']} → {rule['extra']} ({rule['chance']:g}%)",
            )

    def _add_crazy_rule(self) -> None:
        """Inclui uma regra validada na lista."""
        trigger = self.crazy_trigger_entry.get().strip()
        extra = self.crazy_extra_entry.get().strip()
        if not trigger or not extra:
            self._append_log("[Crazy] Informe a tecla gatilho e a tecla extra.\n")
            return
        try:
            chance = float(self.crazy_chance.get())
        except ValueError:
            self._append_log("[Crazy] Porcentagem inválida.\n")
            return
        if not 0 <= chance <= 100:
            self._append_log("[Crazy] A porcentagem deve ficar entre 0 e 100.\n")
            return
        if len(self.crazy_rules) >= int(cfg.CRAZY_RULES_MAX):
            self._append_log(f"[Crazy] Limite de {cfg.CRAZY_RULES_MAX} regras.\n")
            return
        self.crazy_rules.append(
            {
                "trigger": trigger.lower() if len(trigger) == 1 else trigger,
                "extra": extra.lower() if len(extra) == 1 else extra,
                "chance": chance,
            }
        )
        self._refresh_crazy_list()
        self._append_log(
            f"[Crazy] Regra adicionada: {trigger} → {extra} ({chance:g}%).\n"
        )

    def _remove_crazy_rule(self) -> None:
        """Remove as regras selecionadas na lista."""
        selected = self.crazy_list.curselection()
        if not selected:
            self._append_log("[Crazy] Selecione uma regra para remover.\n")
            return
        for index in sorted(selected, reverse=True):
            if 0 <= index < len(self.crazy_rules):
                removed = self.crazy_rules.pop(index)
                self._append_log(
                    f"[Crazy] Regra removida: {removed['trigger']} → "
                    f"{removed['extra']}.\n"
                )
        self._refresh_crazy_list()

    def _set_crazy_widgets(self, state: EditableState) -> None:
        """Habilita/desabilita o editor enquanto o bot roda."""
        if getattr(self, "_crazy_widgets_state", None) == state:
            return
        for widget in (
            self.crazy_trigger_entry,
            self.crazy_extra_entry,
            self.crazy_chance_spin,
            self.crazy_add_button,
            self.crazy_remove_button,
        ):
            widget.configure(state=state)
        self.crazy_list.configure(state="normal" if state == "normal" else "disabled")
        self._crazy_widgets_state = state
