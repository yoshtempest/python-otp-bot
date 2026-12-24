"""Composição da janela do bot e ponto de entrada."""

from __future__ import annotations

from modules.dpi import make_dpi_aware

# runner.py importa o bot (e o pynput). Ajuste o DPI antes disso.
make_dpi_aware()

import config as cfg
from modules.attack_keys import default_loop_interval
from modules.gui.base import GuiBase
from modules.gui.capture_points import CapturePointsMixin
from modules.gui.crazy import CrazyMixin
from modules.gui.keys import KeysMixin
from modules.gui.layout import LayoutMixin
from modules.gui.log import LogMixin
from modules.gui.mimic import MimicMixin
from modules.gui.music import MusicMixin
from modules.gui.reactions import ReactionsMixin
from modules.gui.runner import RunnerMixin
from modules.gui.tk import tk


class BotApp(
    LayoutMixin,
    RunnerMixin,
    KeysMixin,
    CapturePointsMixin,
    MimicMixin,
    ReactionsMixin,
    CrazyMixin,
    MusicMixin,
    LogMixin,
    GuiBase,
):
    """Janela única: layout + log + execução do bot."""

    def __init__(self) -> None:
        """Cria a janela, os widgets e o relógio de atualização."""
        self.root = tk.Tk()
        self.mode_vars: dict[str, tk.BooleanVar] = {}
        self.mimic_action = tk.StringVar(value=cfg.MIMIC_DEFAULT_ACTION)
        self.mimic_recording = tk.StringVar(value="")
        self.mimic_loop = tk.BooleanVar(value=bool(cfg.MIMIC_LOOP))
        self.crazy_rules: list[dict] = []
        self.crazy_chance = tk.StringVar(value="10")

        self.bot = None
        self.thread = None
        self.overlay = None
        self.mode_buttons = []
        self.attack_keys = list(cfg.ATTACK_KEYS)
        self.loop_interval = tk.StringVar(value=f"{default_loop_interval():g}")
        self._keys_widgets_state = None
        self.capture_points = []
        self._capture_widgets_state = None
        self._mimic_widgets_state = None
        self._crazy_widgets_state = None
        self._capturing_point = False
        self._capture_listener = None
        self.fullscreen = False

        self._init_logging()
        self._build()
        self.capture_points = self._load_capture_points()
        self._refresh_capture_list()
        self._log_current_capture_points()
        self._refresh_mimic_list()
        self.root.bind("<F11>", lambda _e: self._toggle_fullscreen())
        self.root.bind("<Escape>", self._exit_fullscreen)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(150, self._refresh)


def main() -> None:
    """Ajusta o DPI e abre a janela do bot."""
    make_dpi_aware()
    BotApp().root.mainloop()
