"""Modo BobbyFischer: Gatuno enquanto procura e resolução do captcha."""

from __future__ import annotations

import random
import time

import numpy as np
from pynput import mouse as pynput_mouse

import config as cfg
from modules.bobby.positions import from_config
from modules.bobby.solver import find_pairing
from modules.bot.base import BotBase
from modules.bot.states import State


class BobbyModeMixin(BotBase):
    """Alterna entre o Gatuno e o captcha de três pares de imagens."""

    def _bobby_wait(self, seconds: float) -> bool:
        """Espera em passos curtos; False se o bot foi pausado/encerrado."""
        end = time.monotonic() + max(0.0, seconds)
        while time.monotonic() < end:
            if not self._can_work():
                return False
            time.sleep(max(0.0, min(0.01, end - time.monotonic())))
        return self._can_work()

    def _bobby_template(self) -> np.ndarray | None:
        """Carrega o exemplo de inicio_captcha uma vez, se existir."""
        if self.bobby_template is not None or self.bobby_template_warned:
            return self.bobby_template
        template = self.capture.load_template(cfg.BOBBY_CAPTCHA_TEMPLATE)
        if template is None:
            self.bobby_template_warned = True
            print(
                f"[BobbyFischer] Template não encontrado: "
                f"{cfg.BOBBY_CAPTCHA_TEMPLATE}"
            )
        else:
            self.bobby_template = template
        return self.bobby_template

    def _bobby_captcha_visible(self, region: tuple[int, int, int, int]) -> bool:
        """Procura o template de inicio_captcha apenas na região do desafio."""
        template = self._bobby_template()
        if template is None:
            return False
        image = self.capture.grab(region)
        return (
            self.capture.find_template(
                image, template, cfg.BOBBY_CAPTCHA_THRESHOLD
            )
            is not None
        )

    def _handle_bobby(self) -> None:
        """Observa a tela; se o captcha aparecer, resolve antes do Gatuno."""
        if self.mode_config.key.value != "bobby_fischer":
            self.state = State.COMBAT
            return
        if not self._can_work():
            return

        positions = from_config(cfg)
        if not positions.ready:
            self._pause()
            print(
                "[BobbyFischer] Faltam medidas: "
                + ", ".join(positions.missing)
                + ". Rode `python bobby_calibrate.py` ou use a aba Calibração."
            )
            return

        now = time.monotonic()
        if now >= self.bobby_next_detect_at:
            self.bobby_next_detect_at = now + cfg.BOBBY_DETECT_INTERVAL
            if positions.challenge is not None and self._bobby_captcha_visible(
                positions.challenge
            ):
                print("\n[BobbyFischer] inicio_captcha detectado; pausando o Gatuno.")
                if self._bobby_solve(positions):
                    print("[BobbyFischer] Captcha resolvido; voltando ao Gatuno.")
                    self.gatuno_next_combo_at = time.monotonic()
                    self.bobby_next_detect_at = (
                        time.monotonic() + cfg.BOBBY_AFTER_SOLVE_DELAY
                    )
                else:
                    print(
                        "[BobbyFischer] Não consegui parear as imagens; "
                        f"tentando de novo em {cfg.BOBBY_RETRY_INTERVAL:g}s."
                    )
                    self.bobby_next_detect_at = (
                        time.monotonic() + cfg.BOBBY_RETRY_INTERVAL
                    )
                return

        # Nenhum captcha na tela: mantém o Gatuno normal.
        self._gatuno_tick()

    def _bobby_solve(self, positions) -> bool:
        """Encontra os pares, clica em cada um e confirma o captcha."""
        screenshot = self.capture.grab()
        matches = find_pairing(
            screenshot,
            self.capture.bounds,
            positions,
            threshold=cfg.BOBBY_MATCH_THRESHOLD,
            rotation_step=cfg.BOBBY_ROTATION_STEP,
            search_padding=cfg.BOBBY_SEARCH_PADDING,
        )
        if matches is None:
            return False

        first = True
        for match in matches:
            print(
                f"[BobbyFischer] superior {match.top_index + 1} -> "
                f"inferior {match.bottom_index + 1} "
                f"(giro {match.angle}°, nota {match.score:.2f})."
            )
            if not self._bobby_click(match.source, wait=not first):
                return False
            first = False
            if not self._bobby_click(match.target, wait=True):
                return False

        if positions.confirm is None:
            return False
        if not self._bobby_click(positions.confirm, wait=True):
            return False
        return self._bobby_wait(cfg.BOBBY_AFTER_CONFIRM_DELAY)

    def _bobby_click(self, point: tuple[int, int], *, wait: bool) -> bool:
        """Clica com jitter de posição e de tempo (até 10px e 15ms)."""
        if wait:
            interval = cfg.BOBBY_CLICK_INTERVAL + random.uniform(
                -cfg.BOBBY_CLICK_TIME_JITTER, cfg.BOBBY_CLICK_TIME_JITTER
            )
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
            print(
                f"[BobbyFischer] clique em ({target[0]}, {target[1]}) "
                f"para o ponto {point}."
            )
        return True
