"""Música de fundo escolhida pelo usuário na janela Tk."""

from __future__ import annotations

from modules.gui.base import GuiBase
from modules.gui.tk import filedialog, messagebox, ttk
from modules.music import MUSIC, MUSIC_FILETYPES, MusicError, downloads_dir


class MusicMixin(GuiBase):
    """Seleciona um MP3/M4A da pasta Downloads para tocar com o bot ativo."""

    def _build_music(self, parent: ttk.Frame) -> None:
        """Cria o status e os botões de definir/remover música de fundo."""
        frame = ttk.LabelFrame(parent, text="Música de fundo", padding=10)
        frame.pack(fill="x", pady=(8, 0))
        frame.columnconfigure(0, weight=1)

        ttk.Label(
            frame,
            text=(
                "Escolha um arquivo .mp3 ou .m4a (a janela abre em Downloads). "
                "A música toca em loop enquanto o bot estiver ativo."
            ),
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))

        self.music_status = ttk.Label(frame, text="")
        self.music_status.grid(row=1, column=0, columnspan=3, sticky="w", pady=(0, 6))

        self.set_music_button = ttk.Button(
            frame, text="Definir música", command=self._pick_music
        )
        self.set_music_button.grid(row=2, column=0, sticky="w", padx=(0, 6))

        self.clear_music_button = ttk.Button(
            frame, text="Remover música", command=self._clear_music
        )
        self.clear_music_button.grid(row=2, column=1, sticky="w")

        self._refresh_music_status()

    def _music_status_text(self) -> str:
        snapshot = MUSIC.snapshot()
        if not snapshot["name"]:
            return "Nenhuma música definida."
        if not snapshot["available"]:
            return f"Música: {snapshot['name']} (arquivo não encontrado)"
        return f"Música: {snapshot['name']}"

    def _refresh_music_status(self) -> None:
        if not hasattr(self, "music_status"):
            return
        self.music_status.configure(text=self._music_status_text())
        has_music = bool(MUSIC.configured_path())
        state = "normal" if has_music else "disabled"
        if hasattr(self, "clear_music_button"):
            self.clear_music_button.configure(state=state)

    def _apply_music_to_bot(self) -> None:
        if self.bot is None:
            return
        try:
            self.bot.refresh_background_music()
        except Exception as exc:  # noqa: BLE001 - áudio não derruba a janela
            self._append_log(f"[Música] Falha ao atualizar a música de fundo: {exc}\n")

    def _pick_music(self) -> None:
        selected = filedialog.askopenfilename(
            parent=self.root,
            title="Escolher música de fundo",
            initialdir=str(downloads_dir()),
            filetypes=list(MUSIC_FILETYPES),
        )
        if not selected:
            return
        try:
            MUSIC.set_path(selected)
        except MusicError as exc:
            messagebox.showerror("Música de fundo", str(exc), parent=self.root)
            return
        self._append_log(f"[Música] Música de fundo definida: {MUSIC.configured_path().name}\n")
        self._refresh_music_status()
        self._apply_music_to_bot()

    def _clear_music(self) -> None:
        if MUSIC.configured_path() is None:
            return
        try:
            MUSIC.clear()
        except MusicError as exc:
            messagebox.showerror("Música de fundo", str(exc), parent=self.root)
            return
        self._append_log("[Música] Música de fundo removida.\n")
        self._refresh_music_status()
        self._apply_music_to_bot()
