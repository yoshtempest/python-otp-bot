from __future__ import annotations

import time

import config as cfg
from modules.bobby.positions import from_config
from modules.bot.bobby_mode.solve import _BobbySolveMixin
from modules.bot.modes import BotMode
from modules.bot.states import State


class BobbyModeMixin(_BobbySolveMixin):
    def _bobby_captcha_visible_now(self) -> bool:
        """True se o captcha estiver visível agora (checagem usada pelo Za warudo)."""
        if BotMode.BOBBY_FISCHER not in self.active_modes:
            return False
        positions = from_config(cfg)
        region = positions.challenge
        if region is None:
            return False
        return self._bobby_captcha_visible(region)

    def _handle_bobby(self) -> None:
        if BotMode.BOBBY_FISCHER not in self.active_modes:
            self.state = State.COMBAT
            return
        # A detecção roda mesmo durante uma ação exclusiva (ex.: Za warudo)
        # para o captcha interromper e assumir a prioridade.
        if not self._is_active():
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
                print("\n[BobbyFischer] Captcha detectado (região do desafio); pausando os outros modos.")
                if not self._begin_captcha():
                    print(
                        "[BobbyFischer] Não foi possível assumir a prioridade agora; "
                        f"tentando de novo em {cfg.BOBBY_RETRY_INTERVAL:g}s."
                    )
                    self.bobby_next_detect_at = time.monotonic() + cfg.BOBBY_RETRY_INTERVAL
                    return
                self._start_captcha_audio()
                try:
                    solved = self._bobby_solve(positions)
                finally:
                    self._end_captcha()
                if solved:
                    self._stop_captcha_audio()
                    print("[BobbyFischer] Captcha resolvido; retomando os outros modos.")
                    self.gatuno_next_combo_at = time.monotonic()
                    self.bobby_next_detect_at = time.monotonic() + cfg.BOBBY_AFTER_SOLVE_DELAY
                else:
                    self._note_captcha_failure()
                    print(f"[BobbyFischer] Não consegui parear as imagens; tentando de novo em {cfg.BOBBY_RETRY_INTERVAL:g}s.")
                    self.bobby_next_detect_at = time.monotonic() + cfg.BOBBY_RETRY_INTERVAL
                return
            if self._bobby_captcha_music:
                self._stop_captcha_audio()
        # O Gatuno do BobbyFischer respeita a pausa pedida por outro modo.
        if not self._can_work():
            return
        self._gatuno_tick()
