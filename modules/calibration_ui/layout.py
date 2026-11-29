"""Montagem dos widgets da janela de calibração."""

from __future__ import annotations

from modules.calibration import BOOL_KEYS, CALIBRATION_FILE
from modules.calibration_ui.base import CalibrationBase
from modules.calibration_ui.fields import FIELDS, OPTION_LABELS
from modules.gui.tk import tk, ttk


class LayoutMixin(CalibrationBase):
    """Cria título, campos, opções, prévia e botões."""

    @staticmethod
    def _on_mouse_wheel(canvas: tk.Canvas, event: tk.Event) -> None:
        """Move a rolagem com a rodinha do mouse."""
        delta = getattr(event, "delta", 0)
        if delta:
            canvas.yview_scroll(-1 if delta > 0 else 1, "units")

    def _add_scroll(self, parent: tk.Tk) -> ttk.Frame:
        """Cria área com barra de rolagem e devolve o frame de conteúdo."""
        container = ttk.Frame(parent)
        container.pack(fill="both", expand=True)

        canvas = tk.Canvas(container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        content = ttk.Frame(canvas, padding=12)
        window_id = canvas.create_window((0, 0), window=content, anchor="nw")

        # O scrollregion acompanha o tamanho real do conteúdo; a largura do
        # conteúdo acompanha a janela para os dois cartões caberem lado a lado.
        content.bind(
            "<Configure>",
            lambda event: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.bind(
            "<Configure>",
            lambda event: canvas.itemconfigure(window_id, width=event.width),
        )
        canvas.bind_all(
            "<MouseWheel>", lambda event: self._on_mouse_wheel(canvas, event)
        )
        canvas.bind_all("<Button-4>", lambda event: canvas.yview_scroll(-1, "units"))
        canvas.bind_all("<Button-5>", lambda event: canvas.yview_scroll(1, "units"))
        return content

    def _build(self) -> None:
        """Monta todos os widgets da janela."""
        main = self._add_scroll(self.root)

        ttk.Label(
            main,
            text=(
                "1) Abra o jogo com o painel de loot visível e o BattleMenu na tela.\n"
                "2) Arraste sobre cada elemento; ESC cancela. Para o BattleMenu,\n"
                "   marque a área uma vez e capture com e sem inimigo (sem arrastar).\n"
                "3) Mapa e chat só viram limites de clique; não viram PNG.\n"
                "4) Salve e rode bot.py. Você não precisa editar o config.py."
            ),
            justify="left",
        ).pack(anchor="w", pady=(0, 10))

        # Dois campos por linha: cada um vira um "cartão" com nome, medida e
        # botões. Assim cabem mais itens sem rolar a janela.
        fields = ttk.Frame(main)
        fields.pack(fill="x")
        fields.columnconfigure(0, weight=1)
        fields.columnconfigure(1, weight=1)

        for index, field in enumerate(FIELDS):
            key = field["key"]
            card = ttk.Frame(fields, padding=(6, 4))
            card.grid(row=index // 2, column=index % 2, sticky="ew", padx=4, pady=2)

            ttk.Label(card, text=field["label"], width=28).grid(row=0, column=0, sticky="w")
            label = ttk.Label(card, text="não medido", foreground="#888888")
            label.grid(row=0, column=1, sticky="w", padx=(8, 0))
            self.value_labels[key] = label

            ttk.Button(
                card,
                text="Selecionar",
                command=lambda f=field: self._select(f),
            ).grid(row=1, column=0, sticky="w", pady=(4, 0))
            ttk.Button(
                card,
                text="Limpar",
                command=lambda k=key: self._clear(k),
            ).grid(row=1, column=1, sticky="w", padx=(6, 0), pady=(4, 0))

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
