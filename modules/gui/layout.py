"""Montagem dos widgets da janela do bot."""

from __future__ import annotations

from modules.bot.modes import available_modes
from modules.gui.base import GuiBase, WidgetState
from modules.gui.tk import ScrolledText, tk, ttk


class LayoutMixin(GuiBase):
    """Cria o layout: título, seleção de modo, botões e log."""

    def _build(self) -> None:
        """Monta todos os widgets da janela."""
        self.root.title("Bot OTP — escolha o modo")
        self.root.geometry("620x540")
        self.root.resizable(False, False)

        main = ttk.Frame(self.root, padding=14)
        main.pack(fill="both", expand=True)

        ttk.Label(
            main,
            text="Escolha como o bot deve agir e clique em Iniciar.",
            font=("TkDefaultFont", 11, "bold"),
        ).pack(anchor="w", pady=(0, 10))

        self._build_modes(main)
        self._build_keys(main)
        self._build_controls(main)
        self._build_log(main)
        self._log_current_keys()  # a widget de log já existe neste ponto
        self._set_radios("normal")

    def _build_modes(self, parent: ttk.Frame) -> None:
        """Cria os botões de rádio, um para cada modo disponível."""
        frame = ttk.LabelFrame(parent, text="Tipo de bot", padding=10)
        frame.pack(fill="x")

        for index, mode in enumerate(available_modes()):
            button = ttk.Radiobutton(
                frame,
                text=mode.label,
                value=mode.key.value,
                variable=self.selected,
            )
            button.grid(row=index * 2, column=0, sticky="w")
            self.mode_buttons.append(button)
            ttk.Label(
                frame,
                text="    " + mode.description,
                foreground="#666666",
            ).grid(row=index * 2 + 1, column=0, sticky="w", pady=(0, 8))

    def _build_keys(self, parent: ttk.Frame) -> None:
        """Cria campo, botões Adicionar/Remover e a lista de teclas em uso."""
        frame = ttk.LabelFrame(parent, text="Teclas de ataque", padding=10)
        frame.pack(fill="x", pady=(8, 0))
        frame.columnconfigure(0, weight=1)

        ttk.Label(
            frame,
            text="Digite uma ou mais teclas separadas por espaço ou vírgula "
            "(ex.: u i o p a):",
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))

        self.key_entry = ttk.Entry(frame)
        self.key_entry.grid(row=1, column=0, sticky="ew", padx=(0, 6))

        self.add_key_button = ttk.Button(
            frame, text="Adicionar", command=self._add_keys
        )
        self.add_key_button.grid(row=1, column=1, padx=(0, 6))

        self.remove_key_button = ttk.Button(
            frame, text="Remover", command=self._remove_key
        )
        self.remove_key_button.grid(row=1, column=2)

        self.key_list = tk.Listbox(frame, height=4, exportselection=False)
        self.key_list.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(8, 0))

        self._refresh_key_list()

    def _build_controls(self, parent: ttk.Frame) -> None:
        """Cria os botões Iniciar, Parar e Sair."""
        controls = ttk.Frame(parent)
        controls.pack(fill="x", pady=10)

        self.start_button = ttk.Button(
            controls, text="Iniciar", command=self._start
        )
        self.start_button.grid(row=0, column=0, padx=(0, 6))
        self.stop_button = ttk.Button(
            controls, text="Parar", command=self._stop, state="disabled"
        )
        self.stop_button.grid(row=0, column=1, padx=(0, 6))
        ttk.Button(controls, text="Sair", command=self._on_close).grid(
            row=0, column=2
        )

        self.status = ttk.Label(parent, text="Parado.", foreground="#666666")
        self.status.pack(anchor="w", pady=(0, 8))

    def _build_log(self, parent: ttk.Frame) -> None:
        """Cria a área de texto onde os Prints aparecem."""
        ttk.Label(parent, text="Log:").pack(anchor="w")
        self.log = ScrolledText(parent, height=12, state="disabled", wrap="word")
        self.log.pack(fill="both", expand=True)

    def _set_radios(self, state: WidgetState) -> None:
        """Habilita ou desabilita a escolha de modo."""
        for button in self.mode_buttons:
            button.configure(state=state)
