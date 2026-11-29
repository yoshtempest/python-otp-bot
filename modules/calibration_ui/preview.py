"""Prévia em tempo real das medidas e opções que serão salvas."""

from __future__ import annotations

from modules.calibration import derive_overrides
from modules.calibration_ui.base import CalibrationBase
from modules.calibration_ui.fields import FIELDS


class PreviewMixin(CalibrationBase):
    """Atualiza rótulos e texto de prévia conforme a janela muda."""

    def _refresh(self) -> None:
        """Atualiza medidas e prévia de valores na janela."""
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

        lines = [
            f"{key} = {value}"
            for key, value in sorted(derive_overrides(preview_data).items())
        ]
        self.preview_text.configure(state="normal")
        self.preview_text.delete("1.0", "end")
        self.preview_text.insert("1.0", "\n".join(lines) or "Nada calibrado ainda.")
        self.preview_text.configure(state="disabled")
