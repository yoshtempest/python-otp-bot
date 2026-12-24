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
from modules.bot.modes import BotMode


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
        if BotMode.HONRADO not in self.active_modes and BotMode.MEGAZORD not in self.active_modes:
            return
        if not self._can_work():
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
        if not self._can_work():
            return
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
        """Arrasta o cursor com trajeto irregular, estilo humano."""
        start = controller.position
        if start is None:
            controller.position = target
            return True

        start_x, start_y = int(start[0]), int(start[1])
        target_x, target_y = int(target[0]), int(target[1])
        delta_x = target_x - start_x
        delta_y = target_y - start_y
        distance = math.hypot(delta_x, delta_y)
        if distance <= 0:
            controller.position = target
            return True

        min_steps = max(1, int(cfg.HONRADO_MOVE_MIN_STEPS))
        max_steps = max(min_steps, int(cfg.HONRADO_MOVE_MAX_STEPS))
        step_pixels = max(1, int(cfg.HONRADO_MOVE_STEP_PIXELS))
        steps = max(min_steps, min(max_steps, int(distance / step_pixels)))

        wander = max(0, int(cfg.HONRADO_MOVE_WANDER_PX))
        offset_x = random.uniform(-wander, wander)
        offset_y = random.uniform(-wander, wander)
        offset_x2 = random.uniform(-wander * 0.64, wander * 0.64)
        offset_y2 = random.uniform(-wander * 0.64, wander * 0.64)

        left, top, width, height = self.capture.bounds

        for step in range(1, steps + 1):
            if not self._can_work():
                return False
            ratio = step / steps
            eased = ratio * ratio * (3 - 2 * ratio)
            eased = min(1.0, max(0.0, eased + random.uniform(-0.02, 0.02)))

            wobble = (1 - eased) * math.sin(
                ratio * math.pi * random.uniform(1.2, 3.2)
            )
            x = (
                start_x
                + delta_x * eased
                + offset_x * wobble * 0.30
                + offset_x2 * (1 - eased) * 0.12 * math.sin(ratio * 4.2)
            )
            y = (
                start_y
                + delta_y * eased
                + offset_y * wobble * 0.30
                + offset_y2 * (1 - eased) * 0.12 * math.cos(ratio * 3.6)
            )

            if ratio > 0.82:
                blend = (ratio - 0.82) / 0.18
                x = x * (1 - blend) + target_x * blend
                y = y * (1 - blend) + target_y * blend

            cursor_x = min(max(int(x), left), left + width - 1)
            cursor_y = min(max(int(y), top), top + height - 1)
            controller.position = (cursor_x, cursor_y)

            base = 0.004 + 0.02 * (1 - abs(ratio - 0.5) * 1.3)
            time.sleep(max(0.002, base + random.uniform(-0.003, 0.007)))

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
        if not self._can_work():
            return

        keyboard_lib.send(cfg.HONRADO_KEY)
        delay = self._honrado_delay(cfg.HONRADO_AFTER_KEY_DELAY)
        if delay > 0:
            time.sleep(delay)
        if not self._can_work():
            return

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
