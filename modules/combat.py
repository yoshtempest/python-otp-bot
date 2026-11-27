"""Ciclo de combate: U, I, O e P a cada 3 segundos."""

from __future__ import annotations

import time

import pyautogui


class CombatController:
    """Agendador de teclas. ``resume()`` dispara o próximo ciclo imediatamente."""

    def __init__(
        self,
        keys: tuple[str, ...] = ("u", "i", "o", "p"),
        interval: float = 3.0,
        hold_seconds: float = 0.06,
    ) -> None:
        self.keys = tuple(keys)
        self.interval = interval
        self.hold_seconds = hold_seconds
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
        self.next_press_at = now + self.interval
        return True

    def press_once(self) -> None:
        pressed: list[str] = []
        try:
            for key in self.keys:
                pyautogui.keyDown(key)
                pressed.append(key)
            time.sleep(self.hold_seconds)
        finally:
            # Mesmo se um keyUp falhar, tenta soltar todas as teclas.
            for key in reversed(pressed):
                try:
                    pyautogui.keyUp(key)
                except Exception:
                    pass
