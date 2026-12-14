"""Entrada global: hotkeys, cliques sintéticos e ESC seguro."""

from __future__ import annotations

import time

import keyboard as keyboard_lib
import pyautogui
from pynput import mouse as pynput_mouse
from pynput.mouse import Button, Controller

import config as cfg
from modules.bot.base import BotBase
from modules.bot.modes import BotMode, mode_config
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

        if BotMode.CAPTURE in self.active_modes:
            self.capture_index = 0
            self.capture_next_key_at = 0.0
            self.capture_next_extra_keys_at = 0.0
        if BotMode.HONRADO in self.active_modes:
            self.honrado_index = 0
            self.honrado_order = []
            self.honrado_next_key_at = 0.0
            self.honrado_next_point_at = 0.0
        if self.active_modes & {
            BotMode.GATUNO,
            BotMode.BOBBY_FISCHER,
            BotMode.MEGAZORD,
        }:
            self.gatuno_next_combo_at = 0.0
            self.gatuno_enemy_seen_at = 0.0
            self.gatuno_enemy_alert_after = 0.0
        if BotMode.BOBBY_FISCHER in self.active_modes:
            self.bobby_next_detect_at = 0.0
            self.bobby_template_warned = False
        if BotMode.MIMIC in self.active_modes:
            self._mimic_started = False
        if BotMode.MEGAZORD in self.active_modes:
            self._megazord_started = False

        if self._primary_mode is not None:
            if self.state is not State.COMBAT:
                self._finish_loot()
            self.state = State.COMBAT
        else:
            self.state = State.IDLE

        if self._needs_mouse():
            self.tracker.set_enabled(True)
        self.running.set()
        self.combat.resume()
        print("\nBOT ATIVADO")

    def _needs_mouse(self) -> bool:
        """True quando algum modo selecionado usa o rastreador de cliques."""
        return any(mode_config(mode).uses_mouse for mode in self.modes)

    def _pause(self) -> None:
        """Pausa o bot e avisa o usuário no log."""
        self.running.clear()
        if self._needs_mouse():
            self.tracker.set_enabled(False)
        self._mimic_stop()
        self._megazord_stop()

    def click(self, point: Point, button: str) -> None:
        """Clique sintético; o tracker ignora o evento gerado por ele."""
        if not self.mode_config.uses_clicks:
            return
        if cfg.VERBOSE_CLICKS:
            print(
                f"[Mouse] movendo para ({point[0]}, {point[1]}) e clicando "
                f"{button} via {cfg.MOUSE_BACKEND}."
            )
        try:
            with self.tracker.ignore_synthetic_clicks(point, button):
                if cfg.MOUSE_BACKEND == "pynput":
                    self._click_pynput(point, button)
                else:
                    pyautogui.click(point[0], point[1], button=button)
        except pyautogui.FailSafeException:
            self._pause()
            print("\nClique abortado pelo fail-safe do PyAutoGUI.")
        except Exception as exc:  # noqa: BLE001 - qualquer backend pode falhar
            print(f"\nErro ao enviar clique: {exc}")
        else:
            if cfg.VERBOSE_CLICKS:
                print(
                    f"[Mouse] clique {button} enviado em ({point[0]}, {point[1]})."
                )

    def _click_pynput(self, point: Point, button: str) -> None:
        """Envia o clique usando o backend pynput."""
        target = pynput_mouse.Button.left if button == "left" else pynput_mouse.Button.right
        controller = pynput_mouse.Controller()
        self._move_pointer(controller, point)
        controller.press(target)
        time.sleep(cfg.MOUSE_HOLD_SECONDS)
        controller.release(target)

    def move_pointer(self, point: Point) -> None:
        """Move o cursor para um ponto em pixels reais, sem clicar."""
        self._move_pointer(pynput_mouse.Controller(), point)

    def _move_pointer(self, controller: Controller, point: Point) -> None:
        """Coloca o cursor na coordenada absoluta salva pela calibração.

        ``controller.move(dx, dy)`` é RELATIVO: soma um deslocamento à posição
        atual. Para ir a um ponto da tela, use ``controller.position`` (equivalente
        ao SetCursorPos do Windows), que recebe x/y absolutos em pixels reais.
        """
        target_x, target_y = int(point[0]), int(point[1])
        positions = [
            (target_x, target_y),
            (target_x, target_y),
            (target_x, target_y),
        ]

        for x, y in positions:
            # Vai até a posição marcada e clica uma vez.
            controller.position = (x, y)
            controller.click(Button.right)
            time.sleep(0.05)

            # Vai 35px à direita e 30px acima.
            controller.position = (x + 30, y - 30)
            controller.click(Button.right, count=5)
            time.sleep(0.05)

    def _pointer_reached(
        self, controller: pynput_mouse.Controller, target_x: int, target_y: int
    ) -> bool:
        """Confere se o pynput chegou perto do ponto pedido."""
        actual = controller.position
        if actual is None:
            return True
        return (
            abs(target_x - int(actual[0])) <= 2
            and abs(target_y - int(actual[1])) <= 2
        )

    def press_escape_safely(self) -> None:
        """ESC do jogo não pode encerrar o bot (é o hotkey global de saída)."""
        self._suppress_exit_until = time.monotonic() + 0.4
        try:
            keyboard_lib.send("esc")
        except Exception as exc:  # noqa: BLE001 - biblioteca de teclado pode falhar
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
