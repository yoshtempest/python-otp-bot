"""Foco de janelas do Windows pelo título."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_ENUM_PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
_user32.EnumWindows.argtypes = [_ENUM_PROC, wintypes.LPARAM]
_user32.GetForegroundWindow.restype = wintypes.HWND
_user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
_user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_user32.IsWindowVisible.argtypes = [wintypes.HWND]
_user32.IsIconic.argtypes = [wintypes.HWND]
_user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
_user32.SetForegroundWindow.argtypes = [wintypes.HWND]
_SW_RESTORE = 9


def foreground_window() -> int | None:
    """Janela em primeiro plano."""
    return _user32.GetForegroundWindow()


def window_title(hwnd: int | None) -> str:
    """Título da janela; vazio quando ela não existe."""
    if not hwnd:
        return ""
    buffer = ctypes.create_unicode_buffer(_user32.GetWindowTextLengthW(hwnd) + 1)
    _user32.GetWindowTextW(hwnd, buffer, len(buffer))
    return buffer.value


def find_window(text: str) -> int | None:
    """Primeira janela visível cujo título contém o texto."""
    wanted = text.casefold()
    found: list[int] = []

    def visit(hwnd: int, _param: int) -> bool:
        if _user32.IsWindowVisible(hwnd) and wanted in window_title(hwnd).casefold():
            found.append(hwnd)
            return False
        return True

    _user32.EnumWindows(_ENUM_PROC(visit), 0)
    return found[0] if found else None


def focus_window(hwnd: int | None) -> None:
    """Pede o foco para a janela; quem chama confere se funcionou."""
    if not hwnd:
        return
    if _user32.IsIconic(hwnd):
        _user32.ShowWindow(hwnd, _SW_RESTORE)
    _user32.SetForegroundWindow(hwnd)
