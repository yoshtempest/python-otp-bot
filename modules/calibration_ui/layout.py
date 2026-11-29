"""Montagem dos widgets da janela de calibração."""

from __future__ import annotations

from modules.calibration import BOOL_KEYS, CALIBRATION_FILE
from modules.calibration_ui.base import CalibrationBase
from modules.calibration_ui.fields import FIELDS, OPTION_LABELS
from modules.gui.tk import tk, ttk


class LayoutMixin(CalibrationBase):
    """Cria título, campos, opções, prévia e botões."""

    def _build(self) -> None:
        """Monta todos os widgets da janela."""
        main = ttk.Frame(self.root, padding=12)
        main.pack(fill="both", expand=True)

        ttk.Label(
            main,
            text=(
                "1) Abra o jogo com o baú/painel de loot visível.\n"
                "2) Clique em 'Selecionar' e arraste sobre o elemento; ESC cancela.\n"
                "3) Mapa e chat só viram limites de clique; não viram PNG.\n"
                "4) Salve e rode bot.py. Você não precisa editar o config.py."
            ),
            justify="left",
        ).pack(anchor="w", pady=(0, 10))

        rows = ttk.Frame(main)
        rows.pack(fill="x")

        for index, field in enumerate(FIELDS):
            key = field["key"]
            ttk.Label(rows, text=field["label"], width=28).grid(row=index, column=0, sticky="w", pady=2)
            label = ttk.Label(rows, text="não medido", foreground="#888888")
            label.grid(row=index, column=1, sticky="w", padx=8)
            self.value_labels[key] = label
            ttk.Button(
                rows,
                text="Selecionar",
                command=lambda f=field: self._select(f),
            ).grid(row=index, column=2, padx=4)
            ttk.Button(
                rows,
                text="Limpar",
                command=lambda k=key: self._clear(k),
            ).grid(row=index, column=3)

        options = ttk.LabelFrame(main, text="Opções", padding=8)
        options.pack(fill="x", pady=10)
        ttk.Label(options, text="Colunas:").grid(row=0, column=0, sticky="w")
        ttk.Spinbox(options, from_=1, to=20, width=5, textvariable=self.cols_var).grid(row=0, column=1, padx=(4, 16))
        ttk.Label(options, text="Linhas:").grid(row=0, column=2, sticky="w")
        ttk.Spinbox(options, from_=1, to=20, width=5, textvariable=self.rows_var).grid(row=0, column=3, padx=4)

        for column, key in enumerate(BOOL_KEYS):
            ttk.Checkbutton(
                options, text=OPTION_LABELS[key], variable=self.bool_vars[key]
            ).grid(row=1, column=column, sticky="w", pady=(6, 0))

        preview = ttk.LabelFrame(main, text="Valores que serão usados", padding=8)
        preview.pack(fill="both", expand=True)
        self.preview_text = tk.Text(preview, height=10, wrap="none")
        self.preview_text.pack(fill="both", expand=True)
        self.preview_text.configure(state="disabled")

        buttons = ttk.Frame(main)
        buttons.pack(fill="x", pady=10)
        ttk.Button(buttons, text="Salvar tudo", command=self._save).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Sair", command=self.root.destroy).pack(side="left")
        ttk.Label(buttons, text=f"Arquivo: {CALIBRATION_FILE.name}").pack(side="right")

        self._refresh()
