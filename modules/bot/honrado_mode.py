"""Modo "O mais honrado": Capture com tempos e coordenadas irregulares."""

from __future__ import annotations

import math
import random
import time

import keyboard as keyboard_lib
import pyautogui
from pynput import mouse as pynput_mouse

import config as cfg
from modules.bot.base import BotBase


class HonradoModeMixin(BotBase):
    """Percorre os pontos em ordem sorteada, sem repetir tempos nem posições."""

    def _honrado_delay(self, base: float) -> float:
        """Aplica um jitter de até ±50ms ao intervalo pedido."""
        jitter = cfg.HONRADO_JITTER_SECONDS
        return max(0.0, base + random.uniform(-jitter, jitter))

    def _honrado_new_order(self) -> list[int]:
        """Sorteia uma permutação nova, sem repetir as já usadas."""
        total = len(self.capture_points)
        if total <= 1:
            return list(range(total))

        used = self.honrado_used_orders
        # Esgotar as permutações só é viável com poucos pontos (ex.: 2 ou 3).
        if len(used) >= math.factorial(total):
            used.clear()

        previous = self.honrado_last_order
        order = list(range(total))
        for _ in range(200):
            random.shuffle(order)
            candidate = tuple(order)
            if candidate != previous and candidate not in used:
                break

        self.honrado_last_order = tuple(order)
        used.add(tuple(order))
        return order

    def _honrado_position(self, point: tuple[int, int]) -> tuple[int, int]:
        """Desloca x e y de forma independente em até 10px para qualquer lado."""
        move = int(cfg.HONRADO_POSITION_JITTER_PX)
        return (
            int(point[0]) + random.randint(-move, move),
            int(point[1]) + random.randint(-move, move),
        )

    def _handle_honrado(self) -> None:
        """Pressiona só Z e visita todos os pontos em ordem sorteada por rodada."""
        if self.mode_config.key.value not in ("honrado", "megazord"):
            self.state = self.state.COMBAT
            return

        self._honrado_press_key_if_due()

        if not self.capture_points:
            return

        if time.monotonic() < self.honrado_next_point_at:
            return
        if len(self.honrado_order) != len(self.capture_points):
            # Lista de pontos mudou: histórico de permutações não serve mais.
            self.honrado_used_orders.clear()
            self.honrado_last_order = None
            self.honrado_order = []
            self.honrado_index = 0

        if self.honrado_index >= len(self.honrado_order):
            # Começa uma nova rodada: todos os pontos, em ordem sorteada.
            self.honrado_order = self._honrado_new_order()
            self.honrado_index = 0

        point_index = self.honrado_order[self.honrado_index]
        point = self.capture_points[point_index]
        try:
            self._honrado_visit_point(point)
        except pyautogui.FailSafeException:
            self._pause()
            print("\nModo 'O mais honrado' interrompido pelo fail-safe do PyAutoGUI.")
            return
        except Exception as exc:  # noqa: BLE001 - mouse/teclado podem falhar
            self._pause()
            print(f"\nErro no modo 'O mais honrado': {exc}")
            return

        self.honrado_index += 1
        self.honrado_next_point_at = time.monotonic() + self._honrado_delay(
            cfg.HONRADO_POINT_INTERVAL
        )

    def _honrado_press_key_if_due(self) -> None:
        """Pressiona apenas Z, em intervalos irregulares."""
        if time.monotonic() < self.honrado_next_key_at:
            return
        keyboard_lib.send(cfg.HONRADO_KEY)
        print(f"[Honrado] Tecla '{cfg.HONRADO_KEY}' enviada.")
        if cfg.HONRADO_AFTER_KEY_DELAY > 0:
            time.sleep(self._honrado_delay(cfg.HONRADO_AFTER_KEY_DELAY))
        self.honrado_next_key_at = time.monotonic() + self._honrado_delay(
            cfg.HONRADO_KEY_INTERVAL
        )

    def _honrado_move_pointer(
        self,
        controller: pynput_mouse.Controller,
        target: tuple[int, int],
    ) -> bool:
        """Desliza o cursor até o alvo em vez de teletransportá-lo."""
        start = controller.position
        if start is None:
            controller.position = target
            return True

        start_x, start_y = int(start[0]), int(start[1])
        target_x, target_y = int(target[0]), int(target[1])
        delta_x = target_x - start_x
        delta_y = target_y - start_y
        distance = max(abs(delta_x), abs(delta_y))
        if distance <= 0:
            controller.position = target
            return True

        step_pixels = max(1, int(cfg.HONRADO_MOVE_STEP_PIXELS))
        steps = max(1, (distance + step_pixels - 1) // step_pixels)
        steps = min(steps, max(1, int(cfg.HONRADO_MOVE_MAX_STEPS)))
        duration = self._honrado_delay(cfg.HONRADO_MOVE_DURATION)
        step_delay = duration / steps

        for step in range(1, steps + 1):
            if not self._can_work():
                return False
            ratio = step / steps
            # Suaviza o início e o fim do deslocamento.
            eased = ratio * ratio * (3 - 2 * ratio)
            controller.position = (
                round(start_x + delta_x * eased),
                round(start_y + delta_y * eased),
            )
            if step_delay > 0:
                time.sleep(step_delay)

        controller.position = target
        return True

    def _honrado_visit_point(self, point: tuple[int, int]) -> None:
        """Arrasta o cursor até o ponto, tecla Z e clica com atrasos variáveis."""
        target = self._honrado_position(point)
        controller = pynput_mouse.Controller()
        if not self._honrado_move_pointer(controller, target):
            return

        delay = self._honrado_delay(cfg.HONRADO_AFTER_MOVE_DELAY)
        if delay > 0:
            time.sleep(delay)

        keyboard_lib.send(cfg.HONRADO_KEY)
        delay = self._honrado_delay(cfg.HONRADO_AFTER_KEY_DELAY)
        if delay > 0:
            time.sleep(delay)

        button = pynput_mouse.Button.left
        if cfg.CAPTURE_MOUSE_CLICK_BUTTON == "right":
            button = pynput_mouse.Button.right
        controller.press(button)
        time.sleep(self._honrado_delay(cfg.HONRADO_MOUSE_HOLD_SECONDS))
        controller.release(button)

        delay = self._honrado_delay(cfg.HONRADO_AFTER_CLICK_DELAY)
        if delay > 0:
            time.sleep(delay)

        print(f"[Honrado] Ponto {point} -> {target}: Z + clique.")
