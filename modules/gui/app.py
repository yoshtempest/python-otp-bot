"""Composição da janela do bot e ponto de entrada."""

from __future__ import annotations

from modules.dpi import make_dpi_aware

# runner.py importa o bot (e o pynput). Ajuste o DPI antes disso.
make_dpi_aware()

import config as cfg
from modules.bot.modes import DEFAULT_MODE
from modules.gui.base import GuiBase
from modules.gui.keys import KeysMixin
from modules.gui.layout import LayoutMixin
from modules.gui.log import LogMixin
from modules.gui.runner import RunnerMixin
from modules.gui.tk import tk


class BotApp(LayoutMixin, RunnerMixin, KeysMixin, LogMixin, GuiBase):
    """Janela única: layout + log + execução do bot."""

    def __init__(self) -> None:
        """Cria a janela, os widgets e o relógio de atualização."""
        self.root = tk.Tk()
        self.selected = tk.StringVar(value=DEFAULT_MODE.value)

        self.bot = None
        self.thread = None
        self.overlay = None
        self.mode_buttons = []
        self.attack_keys = list(cfg.ATTACK_KEYS)
        self._keys_widgets_state = None

        self._init_logging()
        self._build()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(150, self._refresh)


def main() -> None:
    """Ajusta o DPI e abre a janela do bot."""
    make_dpi_aware()
    BotApp().root.mainloop()
