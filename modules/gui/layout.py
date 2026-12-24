"""Montagem dos widgets da janela do bot."""

from __future__ import annotations

import config as cfg
from modules.bot.modes import DEFAULT_MODE, available_modes
from modules.gui.base import GuiBase, WidgetState
from modules.gui.tk import ScrolledText, tk, ttk


class LayoutMixin(GuiBase):
    """Cria o layout: título, seleção de modo, botões e log."""

    def _build(self) -> None:
        """Monta todos os widgets da janela."""
        self.root.title("Bot OTP — escolha o modo")
        self.root.geometry("720x700")
        self.root.minsize(640, 560)
        self.root.resizable(True, True)

        outer = ttk.Frame(self.root)
        outer.pack(fill="both", expand=True)
        outer.rowconfigure(0, weight=1)
        outer.columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(outer, highlightthickness=0)
        scrollbar = ttk.Scrollbar(outer, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        self.content_frame = ttk.Frame(self.canvas, padding=14)
        self._content_window = self.canvas.create_window(
            (0, 0), window=self.content_frame, anchor="nw"
        )
        self.content_frame.bind("<Configure>", self._on_content_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self._bind_mousewheel()

        ttk.Label(
            self.content_frame,
            text="Escolha como o bot deve agir e clique em Iniciar.",
            font=("TkDefaultFont", 11, "bold"),
        ).pack(anchor="w", pady=(0, 10))

        self._build_modes(self.content_frame)
        self._build_keys(self.content_frame)
        self._build_capture_points(self.content_frame)
        self._build_mimic(self.content_frame)
        self._build_reactions(self.content_frame)
        self._build_crazy(self.content_frame)
        self._build_music(self.content_frame)
        self._build_controls(self.content_frame)
        self._build_log(self.content_frame)
        self._log_current_keys()  # a widget de log já existe neste ponto
        self._set_radios("normal")

    def _build_modes(self, parent: ttk.Frame) -> None:
        """Cria os botões de rádio, um para cada modo disponível."""
        frame = ttk.LabelFrame(parent, text="Tipo de bot", padding=10)
        frame.pack(fill="x")

        for index, mode in enumerate(available_modes()):
            variable = tk.BooleanVar(value=mode.key is DEFAULT_MODE)
            self.mode_vars[mode.key.value] = variable
            button = ttk.Checkbutton(
                frame,
                text=mode.label,
                variable=variable,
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

        ttk.Label(
            frame,
            text="Tempo entre loops, em segundos (só no modo Apenas teclado):",
        ).grid(row=3, column=0, sticky="w", pady=(8, 0))
        self.loop_interval_spin = ttk.Spinbox(
            frame,
            from_=cfg.KEYBOARD_ONLY_LOOP_INTERVAL_MIN,
            to=cfg.KEYBOARD_ONLY_LOOP_INTERVAL_MAX,
            increment=1,
            width=8,
            textvariable=self.loop_interval,
        )
        self.loop_interval_spin.grid(
            row=3, column=1, columnspan=2, sticky="w", pady=(8, 0)
        )

        self._refresh_key_list()

    def _build_capture_points(self, parent: ttk.Frame) -> None:
        """Cria campo, botões e lista de pontos usados pelo O mais honrado."""
        frame = ttk.LabelFrame(
            parent, text="Pontos (O mais honrado)", padding=10
        )
        frame.pack(fill="x", pady=(8, 0))
        frame.columnconfigure(0, weight=1)

        ttk.Label(
            frame,
            text=(
                "Clique em Adicionar ponto, depois clique no local desejado na tela. "
                f"Máximo: {cfg.CAPTURE_POINTS_MAX} pontos. O modo usa "
                "esta mesma lista."
            ),
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))

        self.add_capture_button = ttk.Button(
            frame, text="Adicionar ponto", command=self._add_capture_point
        )
        self.add_capture_button.grid(row=1, column=0, sticky="w", padx=(0, 6))

        self.remove_capture_button = ttk.Button(
            frame, text="Remover ponto", command=self._remove_capture_point
        )
        self.remove_capture_button.grid(row=1, column=1, sticky="w")

        self.capture_list = tk.Listbox(frame, height=4, exportselection=False)
        self.capture_list.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(8, 0))

        self._refresh_capture_list()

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
        self.fullscreen_button = ttk.Button(
            controls, text="Tela cheia (F11)", command=self._toggle_fullscreen
        )
        self.fullscreen_button.grid(row=0, column=2, padx=(0, 6))
        ttk.Button(controls, text="Sair", command=self._on_close).grid(
            row=0, column=3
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

    def _on_content_configure(self, _event: tk.Event) -> None:
        """Atualiza a área rolável quando o conteúdo muda de tamanho."""
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event: tk.Event) -> None:
        """Faz o conteúdo acompanhar a largura da janela."""
        self.canvas.itemconfigure(self._content_window, width=event.width)

    def _bind_mousewheel(self) -> None:
        """Habilita scroll do mouse na janela."""
        self.root.bind_all("<MouseWheel>", self._on_mousewheel)
        self.root.bind_all("<Button-4>", self._on_mousewheel)
        self.root.bind_all("<Button-5>", self._on_mousewheel)

    def _on_mousewheel(self, event: tk.Event) -> None:
        """Rola o canvas no Windows/macOS (MouseWheel) e Linux (Button-4/5)."""
        if getattr(event, "num", None) == 4 or getattr(event, "delta", 0) > 0:
            self.canvas.yview_scroll(-1, "units")
        elif getattr(event, "num", None) == 5 or getattr(event, "delta", 0) < 0:
            self.canvas.yview_scroll(1, "units")

    def _toggle_fullscreen(self) -> None:
        """Alterna entre janela normal e tela cheia."""
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)
        label = "Sair da tela cheia" if self.fullscreen else "Tela cheia"
        self.fullscreen_button.configure(text=label)

    def _exit_fullscreen(self, _event: tk.Event | None = None) -> None:
        """Sai da tela cheia pelo ESC sem fechar o bot."""
        if not self.fullscreen:
            return
        self.fullscreen = False
        self.root.attributes("-fullscreen", False)
        self.fullscreen_button.configure(text="Tela cheia")
