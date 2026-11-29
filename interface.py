"""Ponto de entrada da interface visual de calibração.

Uso:
    python interface.py

Clique em "Selecionar" e arraste na tela. Os valores são salvos em
calibration.json e, opcionalmente, recortes em assets/. O config.py lê isso
sozinho. No modo genérico, meça o painel inteiro (com a grade): é o tamanho
da moldura que o bot procura, não uma imagem idêntica à do recorte.

O código da janela está dividido em ``modules/calibration_ui/``: campos,
seleção, layout, prévia, ações e composição final.
"""

from __future__ import annotations

from modules.calibration_ui import CalibratorApp, FIELDS, RegionPicker, main

__all__ = ["CalibratorApp", "FIELDS", "RegionPicker", "main"]


if __name__ == "__main__":
    main()
