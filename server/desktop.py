"""Utilitários de desktop/seleção para a calibração web."""

from server.desktop_pick import pick_audio_file, pick_mouse_point, pick_region
from server.desktop_windows import hide_browser, minimize_foreground, restore_window

__all__ = [
    "hide_browser",
    "minimize_foreground",
    "pick_audio_file",
    "pick_mouse_point",
    "pick_region",
    "restore_window",
]
