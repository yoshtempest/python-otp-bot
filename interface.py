"""Interface visual de calibração.

Clique em "Selecionar" e arraste na tela. Os valores são salvos em
calibration.json e, opcionalmente, recortes em assets/. O config.py lê isso
sozinho. No modo genérico, meça o painel inteiro (com a grade): é o tamanho
da moldura que o bot procura, não uma imagem idêntica à do recorte.
"""

from __future__ import annotations

try:
    import tkinter as tk
    from tkinter import messagebox, ttk
except ImportError as exc:  # WSL costuma vir sem Tkinter
    raise SystemExit(
        "Tkinter não está instalado neste Python.\n"
        "Windows: reinstale o Python marcando 'tcl/tk and IDLE'.\n"
        "WSL: sudo apt install python3-tk (e use WSLg para abrir a janela)."
    ) from exc
import time
from pathlib import Path

import cv2
import numpy as np

from modules.calibration import (
    BOOL_KEYS,
    CALIBRATION_FILE,
    ROOT,
    derive_overrides,
    load_calibration,
    save_calibration,
)
from modules.dpi import make_dpi_aware
from modules.capture.capture import Region, ScreenCapture

make_dpi_aware()

FIELDS: tuple[dict[str, str], ...] = (
    {"key": "GAME_VIEW_REGION", "label": "Área do jogo (mapa)", "mode": "region"},
    {"key": "PANEL_REGION", "label": "Painel de loot inteiro", "mode": "region"},
    {"key": "PANEL_TEMPLATE_REGION", "label": "Topo/borda do painel", "mode": "region", "template": "loot_panel_top.png"},
    {"key": "CLOSE_BUTTON_REGION", "label": "Botão X", "mode": "region", "template": "close_button.png"},
    {"key": "EMPTY_SLOT_REGION", "label": "1ª célula vazia", "mode": "region", "template": "empty_slot.png"},
    {"key": "SECOND_SLOT_REGION", "label": "2ª célula (espaçamento)", "mode": "region"},
    {"key": "ENEMY_CLICK_POINT", "label": "Ponto do clique no inimigo", "mode": "point"},
    {"key": "TARGET_BAR_REGION", "label": "Barra de vida do alvo", "mode": "region", "template": "target_bar.png"},
    {"key": "LOG_REGION", "label": "Chat / log", "mode": "region"},
)


class RegionPicker:
    """Janela transparente para arrastar um retângulo na tela."""

    def __init__(self, parent: tk.Tk, bounds: Region, mode: str) -> None:
        """Cria a janela transparente da seleção."""
        self.result: Region | None = None
        self.mode = mode
        left, top, width, height = bounds
        self.origin = (left, top)
        self.start: tuple[int, int] | None = None
        self.rect = None

        self.window = tk.Toplevel(parent)
        self.window.overrideredirect(True)
        self.window.attributes("-topmost", True)
        self.window.attributes("-alpha", 0.35)
        self.window.geometry(f"{width}x{height}+{left}+{top}")

        self.canvas = tk.Canvas(
            self.window,
            width=width,
            height=height,
            highlightthickness=0,
            bg="#202020",
        )
        self.canvas.pack()
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.window.bind("<Escape>", self.on_cancel)
        self.canvas.focus_set()

    def on_press(self, event: tk.Event) -> None:
        """Marca o início do retângulo quando o botão é pressionado."""
        self.start = (event.x, event.y)
        if self.rect is not None:
            self.canvas.delete(self.rect)
        self.rect = self.canvas.create_rectangle(
            event.x, event.y, event.x, event.y, outline="#ff3333", width=3
        )

    def on_drag(self, event: tk.Event) -> None:
        """Atualiza o retângulo enquanto o mouse é arrastado."""
        if self.start is None or self.rect is None:
            return
        self.canvas.coords(self.rect, self.start[0], self.start[1], event.x, event.y)

    def on_release(self, event: tk.Event) -> None:
        """Finaliza o arraste e salva a região escolhida."""
        if self.start is None:
            return
        x1, y1 = self.start
        ox, oy = self.origin
        if self.mode == "point":
            self.result = (x1 + ox, y1 + oy, 1, 1)
        else:
            self.result = (
                min(x1, event.x) + ox,
                min(y1, event.y) + oy,
                abs(event.x - x1),
                abs(event.y - y1),
            )
        self.window.destroy()

    def on_cancel(self, event: tk.Event | None = None) -> None:
        """Cancela a seleção e fecha a janela."""
        self.result = None
        self.window.destroy()


class CalibratorApp:
    def __init__(self) -> None:
        """Monta a janela e carrega calibration.json."""
        self.capture = ScreenCapture()
        self.data = load_calibration()
        self.pending_images: dict[str, "cv2.typing.MatLike"] = {}
        self.value_labels: dict[str, ttk.Label] = {}

        self.root = tk.Tk()
        self.root.title("Calibração visual — bot OTP")
        self.root.geometry("820x780")
        self.root.resizable(True, True)

        self.bool_vars = {
            key: tk.BooleanVar(value=bool(self.data.get(key, False))) for key in BOOL_KEYS
        }
        self.cols_var = tk.StringVar(value=str(self.data.get("LOOT_GRID_COLS", 5)))
        self.rows_var = tk.StringVar(value=str(self.data.get("LOOT_GRID_ROWS", 4)))

        self._build()

    # --------------------------------------------------------------- interface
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

        texts = {
            "REQUIRE_BAR_CONFIRMATION": "Exigir barra para confirmar inimigo",
            "HEALTH_BAR_CHECK_ENABLED": "Usar barra de vida na detecção de morte",
            "DEATH_REQUIRE_BOTH": "Exigir OCR + barra para detectar morte",
        }
        for column, key in enumerate(BOOL_KEYS):
            ttk.Checkbutton(
                options, text=texts[key], variable=self.bool_vars[key]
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

    def _refresh(self) -> None:
        """Atualiza log e botões a cada 150 milissegundos."""
        for field in FIELDS:
            key = field["key"]
            value = self.data.get(key)
            label = self.value_labels[key]
            if isinstance(value, (list, tuple)) and len(value) >= 2:
                label.configure(text=str(tuple(value)), foreground="#006600")
            else:
                label.configure(text="não medido", foreground="#888888")

        preview_data = dict(self.data)
        preview_data["LOOT_GRID_COLS"] = self.cols_var.get()
        preview_data["LOOT_GRID_ROWS"] = self.rows_var.get()
        for key, var in self.bool_vars.items():
            preview_data[key] = var.get()

        lines = [f"{key} = {value}" for key, value in sorted(derive_overrides(preview_data).items())]
        self.preview_text.configure(state="normal")
        self.preview_text.delete("1.0", "end")
        self.preview_text.insert("1.0", "\n".join(lines) or "Nada calibrado ainda.")
        self.preview_text.configure(state="disabled")

    # ------------------------------------------------------------------ ações
    def _select(self, field: dict[str, str]) -> None:
        """Inicia a seleção visual do campo escolhido."""
        # A janela da interface tem fundo #F0F0F0 (240). Se ela estiver visível
        # na captura, o recorte sai todo branco. Esconde, deixa o Windows
        # redesenhar e só então captura o jogo.
        self.root.withdraw()
        self.root.update_idletasks()
        self.root.update()
        time.sleep(0.25)

        picker = RegionPicker(self.root, self.capture.bounds, field["mode"])
        self.root.wait_window(picker.window)

        # Captura DEPOIS do arraste: a interface já está escondida há alguns
        # segundos e a janela transparente de seleção já foi destruída.
        screenshot = self.capture.grab()
        self.root.deiconify()

        if picker.result is None:
            return

        key = field["key"]
        previous = self.data.get(key)
        self.data[key] = list(picker.result)

        template = field.get("template")
        if template is not None:
            left, top, _, _ = self.capture.bounds
            x, y, w, h = picker.result
            crop = screenshot[y - top : y - top + h, x - left : x - left + w]
            cores = len(np.unique(crop.reshape(-1, 3), axis=0)) if crop.size else 0
            claro_e_simples = cores < 12 and float(crop.mean()) > 180
            if not crop.size or float(crop.std()) < 1.0 or claro_e_simples:
                # Imagem uniforme (ou fundo claro quase sem cor) casa com
                # qualquer lugar da tela. É típico da janela do Tkinter.
                # Não salva; devolve a medida anterior e explica.
                if previous is None:
                    self.data.pop(key, None)
                else:
                    self.data[key] = previous
                self.pending_images.pop(template, None)
                messagebox.showerror(
                    "Recorte vazio",
                    "A imagem ficou branca/quase sem cor — parece a própria "
                    "janela de calibração.\n\n"
                    "Abra o painel de loot no jogo, clique em 'Selecionar' "
                    "de novo e arraste sobre a borda ou o título do painel, "
                    "não sobre esta janela.",
                )
                self._refresh()
                return
            self.pending_images[template] = crop.copy()
        self._refresh()

    def _clear(self, key: str) -> None:
        """Apaga o valor escolhido para um campo."""
        self.data.pop(key, None)
        for field in FIELDS:
            if field.get("template") and key == field["key"]:
                self.pending_images.pop(field["template"], None)
        self._refresh()

    def _save(self) -> None:
        """Salva a calibração em calibration.json."""
        # O bot não usa mais X/Y fixo; estas medidas só servem para capturar
        # os exemplos em assets/. A barra do alvo é opcional.
        required = ("PANEL_TEMPLATE_REGION", "CLOSE_BUTTON_REGION",
                    "EMPTY_SLOT_REGION")
        missing = [key for key in required if key not in self.data]
        if missing and not messagebox.askyesno(
            "Continuar?",
            "Faltam exemplos: " + ", ".join(missing) + "\nSalvar mesmo assim?",
        ):
            return

        try:
            self.data["LOOT_GRID_COLS"] = int(self.cols_var.get())
            self.data["LOOT_GRID_ROWS"] = int(self.rows_var.get())
        except ValueError:
            messagebox.showerror("Erro", "Colunas e linhas devem ser números.")
            return
        for key, var in self.bool_vars.items():
            self.data[key] = var.get()

        save_calibration(self.data, CALIBRATION_FILE)
        assets = ROOT / "assets"
        assets.mkdir(parents=True, exist_ok=True)
        for name, image in self.pending_images.items():
            cv2.imwrite(str(assets / name), image)

        messagebox.showinfo(
            "Salvo",
            f"Preferências salvas em {CALIBRATION_FILE}\n"
            f"Exemplos salvos em {assets}\n\n"
            "O bot procura essas imagens na tela inteira; as posições antigas "
            "não são usadas. Rode: python bot.py",
        )

    def run(self) -> None:
        """Mantém a janela aberta e atualiza a interface."""
        self.root.mainloop()


def main() -> None:
    """Ponto de entrada: configura o ambiente e executa o programa."""
    CalibratorApp().run()


if __name__ == "__main__":
    main()
