from __future__ import annotations

import random

import config as cfg
from modules.bobby.solver import find_pairing
from modules.bot.bobby_mode.mouse import _BobbyMouseMixin


class _BobbySolveMixin(_BobbyMouseMixin):
    def _bobby_solve(self, positions) -> bool:
        screenshot = self.capture.grab()
        matches = find_pairing(screenshot, self.capture.bounds, positions,
            threshold=cfg.BOBBY_MATCH_THRESHOLD, rotation_step=cfg.BOBBY_ROTATION_STEP,
            search_padding=cfg.BOBBY_SEARCH_PADDING)
        if matches is None:
            return False
        delay = random.uniform(cfg.BOBBY_SOLVE_START_DELAY_MIN, cfg.BOBBY_SOLVE_START_DELAY_MAX)
        print(f"[BobbyFischer] Solução encontrada; aguardando {delay:.1f}s para começar os cliques.")
        if not self._bobby_wait(delay):
            return False
        first = True
        for match in matches:
            print(f"[BobbyFischer] superior {match.top_index + 1} -> inferior {match.bottom_index + 1} "
                  f"(giro {match.angle}°, nota {match.score:.2f}).")
            if not self._bobby_click(match.source, wait=not first):
                return False
            first = False
            if not self._bobby_click(match.target, wait=True):
                return False
        if positions.confirm is None or not self._bobby_click(
            positions.confirm, wait=True, jitter_px=cfg.BOBBY_CONFIRM_CLICK_JITTER_PX
        ):
            return False
        if not self._bobby_wait(cfg.BOBBY_AFTER_CONFIRM_DELAY):
            return False
        return self._bobby_post_captcha_extra()
