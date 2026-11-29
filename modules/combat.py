"""Ciclo de combate: U, I, O e P a cada 3 segundos.

Usa a biblioteca ``keyboard`` (como na versão funcional de referência):
o cliente do jogo aceita melhor esses eventos do que os do PyAutoGUI.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Protocol, cast

import keyboard as keyboard_lib
import pyautogui


class GameWindow(Protocol):
    """Janela do jogo usada apenas para focar o cliente antes das teclas."""

    @property
    def isMinimized(self) -> bool:
        """Indica se a janela do jogo está minimizada."""
        ...

    def restore(self) -> None:
        """Restaura a janela minimizada."""
        ...

    def activate(self) -> None:
        """Traz a janela do jogo para o primeiro plano."""
        ...


class CombatController:
    """Agendador de teclas. ``resume()`` dispara o próximo ciclo imediatamente."""

    def __init__(
        self,
        keys: tuple[str, ...] = ("u", "i", "o", "p", "a"),
        interval: float = 3.0,
        hold_seconds: float = 0.15,
        verbose: bool = True,
        sequential: bool = True,
        gap_seconds: float = 0.05,
        window_title: str = "",
        escape_before_attack: bool = True,
        escape_callback: Callable[[], None] | None = None,
        keys_callback: Callable[[], tuple[str, ...]] | None = None,
    ) -> None:
        """Prepara os atributos e as dependências da instância."""
        self.keys = tuple(keys)
        self.interval = interval
        self.hold_seconds = hold_seconds
        self.verbose = verbose
        self.sequential = sequential
        self.gap_seconds = gap_seconds
        self.window_title = window_title.strip()
        self.escape_before_attack = escape_before_attack
        self.escape_callback = escape_callback
        self.keys_callback = keys_callback
        self.next_press_at = 0.0

    def resume(self) -> None:
        """Faz o próximo ciclo de teclas acontecer imediatamente."""
        self.next_press_at = time.monotonic()

    def set_keys(self, keys: tuple[str, ...]) -> None:
        """Troca as teclas do próximo ciclo quando a regra do BattleMenu muda."""
        keys = tuple(keys)
        if keys == self.keys:
            return
        self.keys = keys
        if self.verbose:
            print(f"[Teclas] Combate usando: {', '.join(keys)}")

    def tick(self, active: bool) -> bool:
        """Retorna False se as teclas não puderam ser enviadas."""
        if not active:
            return True
        now = time.monotonic()
        if now < self.next_press_at:
            return True
        # Consulta o BattleMenu no instante do disparo: o estado pode ter
        # mudado durante o loot, quando o loop não chama o combate.
        if self.keys_callback is not None:
            try:
                self.set_keys(self.keys_callback())
            except Exception as exc:  # noqa: BLE001 - detector nunca trava o combate
                print(f"\nErro ao consultar as teclas de ataque: {exc}")
        try:
            self.press_once()
        except pyautogui.FailSafeException:
            print("\nCombate interrompido pelo fail-safe do PyAutoGUI.")
            return False
        except Exception as exc:  # noqa: BLE001 - teclado pode falhar por backend
            print(f"\nErro ao enviar teclas: {exc}")
            return False
        if self.verbose:
            print(f"Combate: {', '.join(self.keys)}")
        self.next_press_at = now + self.interval
        return True

    def press_once(self) -> None:
        """Pressiona U, I, O e P uma vez."""
        self._focus_game_window()
        if self.escape_before_attack and self.escape_callback is not None:
            self.escape_callback()
            time.sleep(0.05)

        if self.sequential:
            # Mesmo padrão do código funcional de referência:
            # keyboard.press() já faz pressionar + soltar.
            for key in self.keys:
                keyboard_lib.press(key)
                if self.gap_seconds > 0:
                    time.sleep(self.gap_seconds)
            return

        # Modo simultâneo com a mesma biblioteca.
        # Modo simultâneo.
        pressed_keys: list[str] = []

        try:
            for key in self.keys:
                keyboard_lib.press(key)
                pressed_keys.append(key)

            time.sleep(self.hold_seconds)
        finally:
            for key in reversed(pressed_keys):
                keyboard_lib.release(key)

    def _focus_game_window(self) -> None:
        """Foca a janela do jogo quando GAME_WINDOW_TITLE está preenchido."""
        if not self.window_title:
            return
        try:
            import pygetwindow as gw

            get_windows = getattr(gw, "getWindowsWithTitle", None)
            if not callable(get_windows):
                return
            get_windows_typed = cast(Callable[[str], list[GameWindow]], get_windows)
            windows = get_windows_typed(self.window_title)
            if not windows:
                return
            window = windows[0]
            if window.isMinimized:
                window.restore()
            window.activate()
            time.sleep(0.05)
        except Exception as exc:  # noqa: BLE001 - foco depende do sistema de janelas
            print(f"Não foi possível focar a janela '{self.window_title}': {exc}")
