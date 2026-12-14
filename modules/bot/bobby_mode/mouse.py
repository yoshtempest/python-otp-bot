"""Movimento humano do mouse para o captcha BobbyFischer."""

from __future__ import annotations

import math
import random
import time

from pynput import mouse as pynput_mouse

import config as cfg
from modules.bot.bobby_mode.detect import _BobbyDetectMixin


class _BobbyMouseMixin(_BobbyDetectMixin):
    def _bobby_wait(self, seconds: float) -> bool:
        end = time.monotonic() + max(0.0, seconds)
        while time.monotonic() < end:
            if not self._can_work():
                return False
            time.sleep(max(0.0, min(0.01, end - time.monotonic())))
        return self._can_work()

    def _bobby_move_mouse(self, target: tuple[int, int]) -> bool:
        controller = pynput_mouse.Controller()
        sx, sy = controller.position
        tx, ty = target
        dx, dy = tx - sx, ty - sy
        dist = math.hypot(dx, dy)
        steps = max(20, min(90, int(dist / 7)))
        ox, oy = random.uniform(-140, 140), random.uniform(-140, 140)
        ox2, oy2 = random.uniform(-90, 90), random.uniform(-90, 90)
        for i in range(1, steps + 1):
            if not self._can_work():
                return False
            t = i / steps
            p = t * t * (3 - 2 * t)
            p = min(1.0, max(0.0, p + random.uniform(-0.02, 0.02)))
            wander = (1 - p) * math.sin(t * math.pi * random.uniform(1.2, 3.2))
            x = sx + dx * p + ox * wander * 0.30 + ox2 * (1 - p) * 0.12 * math.sin(t * 4.2)
            y = sy + dy * p + oy * wander * 0.30 + oy2 * (1 - p) * 0.12 * math.cos(t * 3.6)
            if t > 0.82:
                blend = (t - 0.82) / 0.18
                x = x * (1 - blend) + tx * blend
                y = y * (1 - blend) + ty * blend
            left, top, width, height = self.capture.bounds
            cx = min(max(int(x), left), left + width - 1)
            cy = min(max(int(y), top), top + height - 1)
            controller.position = (cx, cy)
            base = 0.004 + 0.02 * (1 - abs(t - 0.5) * 1.3)
            time.sleep(max(0.002, base + random.uniform(-0.003, 0.007)))
        controller.position = (int(tx), int(ty))
        return True

    def _bobby_post_captcha_extra(self) -> bool:
        """Depois do captcha: desloca à direita, clica e arrasta à direita."""
        controller = pynput_mouse.Controller()
        start = controller.position
        if start is None:
            return False

        left, top, width, height = self.capture.bounds
        offset = random.randint(cfg.BOBBY_EXTRA_MOVE_MIN_PX, cfg.BOBBY_EXTRA_MOVE_MAX_PX)
        click_target = (
            min(max(int(start[0]) + offset, left), left + width - 1),
            min(max(int(start[1]), top), top + height - 1),
        )
        if not self._bobby_move_mouse(click_target):
            return False
        if cfg.BOBBY_AFTER_MOVE_DELAY > 0:
            time.sleep(cfg.BOBBY_AFTER_MOVE_DELAY)

        controller.press(pynput_mouse.Button.left)
        time.sleep(cfg.BOBBY_MOUSE_HOLD_SECONDS)
        controller.release(pynput_mouse.Button.left)

        if not self._bobby_wait(cfg.BOBBY_EXTRA_BEFORE_DRAG_DELAY):
            return False

        drag_start = controller.position
        if drag_start is None:
            return False
        distance = random.randint(cfg.BOBBY_EXTRA_DRAG_MIN_PX, cfg.BOBBY_EXTRA_DRAG_MAX_PX)
        drag_target = (
            min(int(drag_start[0]) + distance, left + width - 1),
            int(drag_start[1]),
        )
        if drag_target[0] <= int(drag_start[0]):
            return True

        controller.press(pynput_mouse.Button.left)
        try:
            return self._bobby_move_mouse(drag_target)
        finally:
            controller.release(pynput_mouse.Button.left)

    def _bobby_click(self, point: tuple[int, int], *, wait: bool, jitter_px: int | None = None) -> bool:
        if wait:
            interval = cfg.BOBBY_CLICK_INTERVAL + random.uniform(
                -cfg.BOBBY_CLICK_TIME_JITTER, cfg.BOBBY_CLICK_TIME_JITTER)
            if not self._bobby_wait(max(0.0, interval)):
                return False
        if not self._can_work():
            return False
        left, top, width, height = self.capture.bounds
        move = int(cfg.BOBBY_CLICK_POSITION_JITTER_PX if jitter_px is None else jitter_px)
        target = (
            min(max(int(point[0]) + random.randint(-move, move), left), left + width - 1),
            min(max(int(point[1]) + random.randint(-move, move), top), top + height - 1),
        )
        if not self._bobby_move_mouse(target):
            return False
        if cfg.BOBBY_AFTER_MOVE_DELAY > 0:
            time.sleep(cfg.BOBBY_AFTER_MOVE_DELAY)
        controller = pynput_mouse.Controller()
        controller.press(pynput_mouse.Button.left)
        time.sleep(cfg.BOBBY_MOUSE_HOLD_SECONDS)
        controller.release(pynput_mouse.Button.left)
        if cfg.VERBOSE_CLICKS:
            print(f"[BobbyFischer] clique em ({target[0]}, {target[1]}) para o ponto {point}.")
        delay = random.uniform(cfg.BOBBY_AFTER_CLICK_DELAY_MIN, cfg.BOBBY_AFTER_CLICK_DELAY_MAX)
        return self._bobby_wait(delay)
