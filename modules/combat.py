"""Ciclo de combate: U, I, O e P a cada 3 segundos.

Usa a biblioteca ``keyboard`` (como na versão funcional de referência):
o cliente do jogo aceita melhor esses eventos do que os do PyAutoGUI.
"""

from __future__ import annotations

import random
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
        keys: tuple[str, ...] = ("u", "i", "o", "p" ),
        interval: float = 3.0,
        hold_seconds: float = 0.15,
        verbose: bool = True,
        sequential: bool = True,
        gap_seconds: float = 0.05,
        window_title: str = "",
        escape_before_attack: bool = True,
        escape_callback: Callable[[], None] | None = None,
        keys_callback: Callable[[], tuple[str, ...]] | None = None,
        gap_range: tuple[float, float] | None = None,
        is_active: Callable[[], bool] | None = None,
        is_blocked: Callable[[], bool] | None = None,
    ) -> None:
        """Prepara os atributos e as dependências da instância.

        Com ``gap_range`` as teclas saem sempre uma por vez, com uma pausa
        sorteada nessa faixa entre elas. ``is_active`` interrompe as esperas
        (pausa/parada) e ``is_blocked`` as prolonga (outro modo tem prioridade).
        """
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
        self.gap_range = gap_range
        self.is_active = is_active
        self.is_blocked = is_blocked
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
        """Pressiona todas as teclas e aguarda ``interval`` segundos."""
        if not active:
            return True

        if self.keys_callback is not None:
            try:
                self.set_keys(self.keys_callback())
            except Exception as exc:  # noqa: BLE001 - callback pode falhar
                print(f"\nErro ao consultar as teclas de ataque: {exc}")

        try:
            completed = self.press_once()
        except pyautogui.FailSafeException:
            print("\nCombate interrompido pelo fail-safe do PyAutoGUI.")
            return False
        except Exception as exc:  # noqa: BLE001 - biblioteca de teclado pode falhar
            print(f"\nErro ao enviar teclas: {exc}")
            return False

        if not completed:
            return True  # pausado/parado no meio do lote; não é erro

        if self.verbose:
            print(f"Combate: {', '.join(self.keys)}")

        # Pausa depois do lote completo (padrão: 1s).
        self._wait(self.interval)

        return True

    def _wait(self, seconds: float) -> bool:
        """Espera em fatias curtas; False se o bot foi pausado ou parado."""
        deadline = time.perf_counter() + seconds
        while True:
            if self.is_active is not None and not self.is_active():
                return False
            remaining = deadline - time.perf_counter()
            if remaining > 0:
                time.sleep(min(0.05, remaining))
            elif self.is_blocked is not None and self.is_blocked():
                time.sleep(0.05)
            else:
                return True

    def _press_spaced(self, gap_range: tuple[float, float]) -> bool:
        """Envia uma tecla por vez, sorteando a pausa antes de cada próxima."""
        waiting = False
        if self.escape_before_attack and self.escape_callback is not None:
            self.escape_callback()
            waiting = True
        for key in self.keys:
            if waiting and not self._wait(random.uniform(*gap_range)):
                return False
            keyboard_lib.send(key)
            waiting = True
        return True

    def press_once(self) -> bool:
        """Pressiona todas as teclas do ciclo; False se foi interrompido."""
        self._focus_game_window()
        if self.gap_range is not None:
            return self._press_spaced(self.gap_range)

        if self.escape_before_attack and self.escape_callback is not None:
            self.escape_callback()
            time.sleep(1)

        if self.sequential:
            # ``send`` pressiona e solta a tecla; ``press`` sozinho deixa a
            # tecla presa e o jogo continua agindo sem parar.
            for key in self.keys:
                keyboard_lib.send(key)
                if self.gap_seconds > 0:
                    time.sleep(self.gap_seconds)
            return True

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
        return True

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
