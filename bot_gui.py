"""Ponto de entrada da interface do bot.

Uso:
    python bot_gui.py
    python bot.py --gui

O código da janela está dividido em ``modules/gui/``:
layout, log e execução em thread separada. Rodar ``python bot.py`` continua
usando o modo padrão, sem janela.
"""

from __future__ import annotations

from modules.dpi import make_dpi_aware

# A janela importa o bot; configure o DPI antes disso para manter cliques e
# calibração no mesmo espaço de coordenadas.
make_dpi_aware()

from modules.gui import BotApp, main

__all__ = ["BotApp", "main"]


if __name__ == "__main__":
    main()
