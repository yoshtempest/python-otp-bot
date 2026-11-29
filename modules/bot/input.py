"""Entrada global: hotkeys, cliques sintéticos e ESC seguro."""

from __future__ import annotations

import math
import time

import keyboard as keyboard_lib
import pyautogui
from pynput import mouse as pynput_mouse

import config as cfg
from modules.bot.base import BotBase
from modules.bot.states import State
from modules.capture.capture import Point

# (scale_x, offset_x, scale_y, offset_y) de: posição_reportada = escala * pedido + offset
PointerMap = tuple[float, float, float, float]
_IDENTITY_MAP: PointerMap = (1.0, 0.0, 1.0, 0.0)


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

    def _move_pointer(self, controller: pynput_mouse.Controller, point: Point) -> None:
        """Converte pixels reais em pedidos aceitos pelo pynput e move o cursor."""
        target_x, target_y = int(point[0]), int(point[1])
        pointer_map = self._pointer_map(controller)

        x = round((target_x - pointer_map[1]) / pointer_map[0])
        y = round((target_y - pointer_map[3]) / pointer_map[2])
        controller.move(x, y)
        time.sleep(0.03)
        if self._pointer_reached(controller, target_x, target_y):
            return

        # A primeira medição pode ter sido feita com o cursor em transição.
        # Refaz uma vez; nunca corrige em loop, porque isso pode jogar o cursor
        # para as bordas da tela.
        self._pointer_map_cache = None
        pointer_map = self._pointer_map(controller)
        x = round((target_x - pointer_map[1]) / pointer_map[0])
        y = round((target_y - pointer_map[3]) / pointer_map[2])
        controller.position = (x, y)
        time.sleep(0.03)
        if self._pointer_reached(controller, target_x, target_y):
            return

        actual = controller.position
        print(
            f"AVISO: cursor em {actual} ao tentar {point}; "
            "verifique se o jogo e o bot usam a mesma escala de DPI."
        )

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

    def _pointer_map(self, controller: pynput_mouse.Controller) -> PointerMap:
        """Mede uma vez como ``move`` e ``position`` do pynput se relacionam."""
        cached = getattr(self, "_pointer_map_cache", None)
        if cached is not None:
            return cached

        pointer_map = self._measure_pointer_map(controller)
        self._pointer_map_cache = pointer_map
        return pointer_map

    def _measure_pointer_map(self, controller: pynput_mouse.Controller) -> PointerMap:
        """Descobre a escala entre as coordenadas salvas e o cursor do pynput."""
        original = controller.position
        capture = getattr(self, "capture", None)
        if capture is None:
            left, top, width, height = 0, 0, 1366, 768
        else:
            left, top, width, height = capture.bounds

        step_x = max(60, min(200, int(width) // 8))
        step_y = max(60, min(200, int(height) // 8))
        first = (int(left) + step_x, int(top) + step_y)
        second = (int(left) + step_x * 2, int(top) + step_y * 2)

        controller.move(*first)
        time.sleep(0.03)
        first_actual = controller.position
        controller.move(*second)
        time.sleep(0.03)
        second_actual = controller.position
        if first_actual is None or second_actual is None:
            return _IDENTITY_MAP

        scale_x = (second_actual[0] - first_actual[0]) / (second[0] - first[0])
        scale_y = (second_actual[1] - first_actual[1]) / (second[1] - first[1])
        valid = (
            math.isfinite(scale_x)
            and math.isfinite(scale_y)
            and 0.25 <= scale_x <= 4.0
            and 0.25 <= scale_y <= 4.0
        )
        if not valid:
            return _IDENTITY_MAP

        offset_x = first_actual[0] - scale_x * first[0]
        offset_y = first_actual[1] - scale_y * first[1]
        pointer_map = (scale_x, offset_x, scale_y, offset_y)

        if original is not None:
            controller.move(
                round((original[0] - offset_x) / scale_x),
                round((original[1] - offset_y) / scale_y),
            )
            time.sleep(0.02)
        if cfg.VERBOSE_CLICKS:
            print(
                f"[DPI] pynput: x={scale_x:.2f}, y={scale_y:.2f} "
                f"(offset={offset_x:.0f}, {offset_y:.0f})."
            )
        return pointer_map

    def press_escape_safely(self) -> None:
        """ESC do jogo não pode encerrar o bot (é o hotkey global de saída)."""
        self._suppress_exit_until = time.monotonic() + 0.4
        try:
            keyboard_lib.press("esc")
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
