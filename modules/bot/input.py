"""Entrada global: hotkeys, cliques sintéticos e ESC seguro."""

from __future__ import annotations

import time

import keyboard as keyboard_lib
import pyautogui
from pynput import mouse as pynput_mouse

import config as cfg
from modules.bot.base import BotBase
from modules.bot.states import State
from modules.capture.capture import Point


class InputMixin(BotBase):
    """Lida com F6/ESC, cliques injetados e eventos de seleção do usuário."""

    def toggle(self) -> None:
        """Liga ou pausa o bot (tecla F6)."""
        if self.running.is_set():
            self._pause()
            print("\nBOT DESATIVADO")
            return

        if self.state is not State.COMBAT:
            # Bot foi pausado no meio do loot: volta com estado limpo.
            self._finish_loot()
        self.tracker.set_enabled(True)
        self.running.set()
        self.combat.resume()
        print("\nBOT ATIVADO")

    def _pause(self) -> None:
        """Pausa o bot e avisa o usuário no log."""
        self.running.clear()
        self.tracker.set_enabled(False)

    def click(self, point: Point, button: str) -> None:
        """Clique sintético; o tracker ignora o evento gerado por ele."""
        if not self.mode_config.uses_clicks:
            return
        if cfg.VERBOSE_CLICKS:
            print(f"Clique {button} em ({point[0]}, {point[1]}) via {cfg.MOUSE_BACKEND}.")
        try:
            with self.tracker.ignore_synthetic_clicks(point, button):
                if cfg.MOUSE_BACKEND == "pynput":
                    self._click_pynput(point, button)
                else:
                    pyautogui.click(point[0], point[1], button=button)
        except pyautogui.FailSafeException:
            self._pause()
            print("\nClique abortado pelo fail-safe do PyAutoGUI.")
        except Exception as exc:
            print(f"\nErro ao enviar clique: {exc}")
        else:
            if cfg.VERBOSE_CLICKS:
                print("Clique enviado.")

    def _click_pynput(self, point: Point, button: str) -> None:
        """Envia o clique usando o backend pynput."""
        target = pynput_mouse.Button.left if button == "left" else pynput_mouse.Button.right
        controller = pynput_mouse.Controller()
        self._move_pointer(controller, point)
        controller.press(target)
        time.sleep(cfg.MOUSE_HOLD_SECONDS)
        controller.release(target)

    def _move_pointer(self, controller: pynput_mouse.Controller, point: Point) -> None:
        """Move o cursor e compensa diferenças de DPI antes do clique."""
        target_x, target_y = int(point[0]), int(point[1])
        x, y = target_x, target_y
        controller.move(x, y)
        time.sleep(0.03)
        for _ in range(3):
            actual = controller.position
            if actual is None:
                return
            dx, dy = target_x - int(actual[0]), target_y - int(actual[1])
            if abs(dx) <= 2 and abs(dy) <= 2:
                return
            # pynput move e position podem usar espaços diferentes quando o DPI
            # foi fixado depois da importação. Aproxima o alvo passo a passo.
            x += dx
            y += dy
            controller.move(x, y)
            time.sleep(0.02)
        actual = controller.position
        if actual is None or (
            abs(target_x - int(actual[0])) <= 2
            and abs(target_y - int(actual[1])) <= 2
        ):
            return
        print(
            f"AVISO: cursor em {actual} ao tentar {point}; "
            "verifique se o jogo e o bot usam a mesma escala de DPI."
        )

    def press_escape_safely(self) -> None:
        """ESC do jogo não pode encerrar o bot (é o hotkey global de saída)."""
        self._suppress_exit_until = time.monotonic() + 0.4
        try:
            keyboard_lib.press("esc")
        except Exception as exc:
            print(f"Falha ao enviar ESC para o jogo: {exc}")

    def _request_exit(self) -> None:
        """Marca o encerramento do programa (tecla ESC)."""
        if time.monotonic() < self._suppress_exit_until:
            return
        self.shutdown.set()

    def _can_work(self) -> bool:
        """Indica se o bot está ativo e pode agir."""
        return self.running.is_set() and not self.shutdown.is_set()

    def _on_enemy_selected(self, position: Point) -> None:
        """Valida o clique do usuário e arma a detecção de morte."""
        print(f"Inimigo confirmado em {position}; detecção de morte armada.")
        self.death.arm()
        if self.mode_config.show_target:
            # Guarda o clique original: o marcador não pode usar posição
            # corrigida pela barra, senão aparece longe do cadáver.
            self._target_mark_position = position
            self._emit_event("enemy_selected", position)
