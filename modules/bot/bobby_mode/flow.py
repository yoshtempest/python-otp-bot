from __future__ import annotations

import time

import config as cfg
from modules.bobby.positions import from_config
from modules.bot.bobby_mode.solve import _BobbySolveMixin
from modules.bot.modes import BotMode
from modules.bot.states import State


class BobbyModeMixin(_BobbySolveMixin):
    def _handle_bobby(self) -> None:
        if BotMode.BOBBY_FISCHER not in self.active_modes:
            self.state = State.COMBAT
            return
        if not self._can_work():
            return
        positions = from_config(cfg)
        if not positions.ready:
            self._pause()
            print("[BobbyFischer] Faltam medidas: " + ", ".join(positions.missing) + ". Rode `python bobby_calibrate.py` ou use a aba Calibração.")
            return
        now = time.monotonic()
        if now >= self.bobby_next_detect_at:
            self.bobby_next_detect_at = now + cfg.BOBBY_DETECT_INTERVAL
            if positions.challenge is not None and self._bobby_captcha_visible(positions.challenge):
                print("\n[BobbyFischer] Captcha detectado (região do desafio); pausando o Gatuno.")
                if self._bobby_solve(positions):
                    print("[BobbyFischer] Captcha resolvido; voltando ao Gatuno.")
                    self.gatuno_next_combo_at = time.monotonic()
                    self.bobby_next_detect_at = time.monotonic() + cfg.BOBBY_AFTER_SOLVE_DELAY
                else:
                    print(f"[BobbyFischer] Não consegui parear as imagens; tentando de novo em {cfg.BOBBY_RETRY_INTERVAL:g}s.")
                    self.bobby_next_detect_at = time.monotonic() + cfg.BOBBY_RETRY_INTERVAL
                return
        self._gatuno_tick()
