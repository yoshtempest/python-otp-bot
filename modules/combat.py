"""Ciclo de combate: U, I, O e P a cada 3 segundos."""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol, cast

import time

import pyautogui

class GameWindow(Protocol):
    @property
    def isMinimized(self) -> bool: ...

    def restore(self) -> None: ...

    def activate(self) -> None: ...


class CombatController:
    """Agendador de teclas. ``resume()`` dispara o próximo ciclo imediatamente."""

    def __init__(
        self,
        keys: tuple[str, ...] = ("1", "2", "3", "4"),
        interval: float = 3.0,
        hold_seconds: float = 0.15,
        verbose: bool = True,
        sequential: bool = False,
        gap_seconds: float = 0.05,
        window_title: str = "",
        escape_before_attack: bool = True,
        escape_callback=None,
    ) -> None:
        self.keys = tuple(keys)
        self.interval = interval
        self.hold_seconds = hold_seconds
        self.verbose = verbose
        self.sequential = sequential
        self.gap_seconds = gap_seconds
        self.window_title = window_title.strip()
        self.escape_before_attack = escape_before_attack
        self.escape_callback = escape_callback
        self.next_press_at = 0.0

    def resume(self) -> None:
        self.next_press_at = time.monotonic()

    def tick(self, active: bool) -> bool:
        """Retorna False se as teclas não puderam ser enviadas."""
        if not active:
            return True
        now = time.monotonic()
        if now < self.next_press_at:
            return True
        try:
            self.press_once()
        except pyautogui.FailSafeException:
            print("\nCombate interrompido pelo fail-safe do PyAutoGUI.")
            return False
        except Exception as exc:
            print(f"\nErro ao enviar teclas: {exc}")
            return False
        if self.verbose:
            print(f"Combate: {', '.join(self.keys)}")
        self.next_press_at = now + self.interval
        return True

    def press_once(self) -> None:
        self._focus_game_window()
        if self.escape_before_attack and self.escape_callback is not None:
            # Fecha o campo de texto do jogo, se algum estiver aberto.
            self.escape_callback()
            time.sleep(0.05)
        if self.sequential:
            for key in self.keys:
                pyautogui.keyDown(key)
                try:
                    time.sleep(self.hold_seconds)
                finally:
                    pyautogui.keyUp(key)
                time.sleep(self.gap_seconds)
            return

        # Modo simultâneo (comportamento original).
        pressed: list[str] = []
        try:
            for key in self.keys:
                pyautogui.keyDown(key)
                pressed.append(key)
            time.sleep(self.hold_seconds)
        finally:
            for key in reversed(pressed):
                try:
                    pyautogui.keyUp(key)
                except Exception:
                    pass

    def _focus_game_window(self) -> None:
        if not self.window_title:
            return

        try:
            import pygetwindow as gw

            get_windows = getattr(gw, "getWindowsWithTitle", None)

            if not callable(get_windows):
                print("PyGetWindow não disponibiliza getWindowsWithTitle.")
                return

            get_windows_typed = cast(
                Callable[[str], list[GameWindow]],
                get_windows,
            )

            windows = get_windows_typed(self.window_title)

            if not windows:
                return

            window = windows[0]

            if window.isMinimized:
                window.restore()

            window.activate()
            time.sleep(0.05)

        except Exception as exc:
            print(
                f"Não foi possível focar a janela "
                f"'{self.window_title}': {exc}"
            )