from __future__ import annotations

import random
import time

from pynput import mouse as pynput_mouse

import config as cfg
from modules.bobby.solver import find_pairing
from modules.bot.bobby_mode.detect import _BobbyDetectMixin


class _BobbySolveMixin(_BobbyDetectMixin):
    def _bobby_wait(self, seconds: float) -> bool:
        end = time.monotonic() + max(0.0, seconds)
        while time.monotonic() < end:
            if not self._can_work():
                return False
            time.sleep(max(0.0, min(0.01, end - time.monotonic())))
        return self._can_work()

    def _bobby_solve(self, positions) -> bool:
        screenshot = self.capture.grab()
        matches = find_pairing(screenshot, self.capture.bounds, positions,
            threshold=cfg.BOBBY_MATCH_THRESHOLD, rotation_step=cfg.BOBBY_ROTATION_STEP,
            search_padding=cfg.BOBBY_SEARCH_PADDING)
        if matches is None:
            return False
        first = True
        for match in matches:
            print(f"[BobbyFischer] superior {match.top_index + 1} -> inferior {match.bottom_index + 1} (giro {match.angle}°, nota {match.score:.2f}).")
            if not self._bobby_click(match.source, wait=not first):
                return False
            first = False
            if not self._bobby_click(match.target, wait=True):
                return False
        if positions.confirm is None or not self._bobby_click(positions.confirm, wait=True):
            return False
        return self._bobby_wait(cfg.BOBBY_AFTER_CONFIRM_DELAY)

    def _bobby_click(self, point: tuple[int, int], *, wait: bool) -> bool:
        if wait:
            interval = cfg.BOBBY_CLICK_INTERVAL + random.uniform(-cfg.BOBBY_CLICK_TIME_JITTER, cfg.BOBBY_CLICK_TIME_JITTER)
            if not self._bobby_wait(max(0.0, interval)):
                return False
        if not self._can_work():
            return False
        left, top, width, height = self.capture.bounds
        move = int(cfg.BOBBY_CLICK_POSITION_JITTER_PX)
        target = (
            min(max(int(point[0]) + random.randint(-move, move), left), left + width - 1),
            min(max(int(point[1]) + random.randint(-move, move), top), top + height - 1),
        )
        controller = pynput_mouse.Controller()
        controller.position = target
        if cfg.BOBBY_AFTER_MOVE_DELAY > 0:
            time.sleep(cfg.BOBBY_AFTER_MOVE_DELAY)
        controller.press(pynput_mouse.Button.left)
        time.sleep(cfg.BOBBY_MOUSE_HOLD_SECONDS)
        controller.release(pynput_mouse.Button.left)
        if cfg.VERBOSE_CLICKS:
            print(f"[BobbyFischer] clique em ({target[0]}, {target[1]}) para o ponto {point}.")
        return True
