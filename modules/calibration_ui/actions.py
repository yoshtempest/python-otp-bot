"""Ações dos botões: selecionar, limpar e salvar calibração."""

from __future__ import annotations

import time
from pathlib import Path

import cv2
import numpy as np

from modules.calibration import ROOT, save_calibration
from modules.calibration import CALIBRATION_FILE, LOOT_CLICK_KEYS
from modules.calibration_ui.base import CalibrationBase
from modules.calibration_ui.fields import FIELDS, REQUIRED_TEMPLATES
from modules.calibration_ui.picker import RegionPicker
from modules.gui.tk import messagebox


class ActionsMixin(CalibrationBase):
    """Converte arrastes em medidas, exemplos de imagem e arquivo salvo."""

    @staticmethod
    def _usable_crop(crop: np.ndarray) -> bool:
        """Recusa recortes vazios, uniformes ou quase brancos.

        Uma imagem assim casa com qualquer lugar da tela e normalmente é a
        própria janela do Tkinter, não o painel do jogo.
        """
        if not crop.size:
            return False
        colors = len(np.unique(crop.reshape(-1, 3), axis=0))
        light_and_plain = colors < 12 and float(crop.mean()) > 180
        return float(crop.std()) >= 1.0 and not light_and_plain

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
            if not self._usable_crop(crop):
                # Não salva; devolve a medida anterior e explica o motivo.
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
        missing = [key for key in REQUIRED_TEMPLATES if key not in self.data]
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
        assets: Path = ROOT / "assets"
        assets.mkdir(parents=True, exist_ok=True)
        for name, image in self.pending_images.items():
            cv2.imwrite(str(assets / name), image)

        click_points = sum(1 for key in LOOT_CLICK_KEYS if key in self.data)
        messagebox.showinfo(
            "Salvo",
            f"Preferências salvas em {CALIBRATION_FILE}\n"
            f"Exemplos salvos em {assets}\n"
            f"Locais de clique no loot: {click_points}/3\n\n"
            "O bot procura essas imagens na tela inteira; as posições antigas "
            "não são usadas. Rode: python bot.py",
        )
