"""Modo Za warudo: pausa os outros modos, tecla G, move e clica."""

from __future__ import annotations

import math
import random
import time
from typing import TYPE_CHECKING

import keyboard as keyboard_lib
from pynput import mouse as pynput_mouse

import config as cfg
from modules.bot.base import BotBase
from modules.bot.modes import BotMode
from modules.sounds import SOUNDS


class ZaWarudoModeMixin(BotBase):
    """Executa o ciclo do Za warudo em intervalos aleatórios de 10-15s."""

    if TYPE_CHECKING:
        # Implementado por BobbyModeMixin em tempo de execução; declarado aqui
        # para o verificador de tipos enxergar a chamada entre mixins.
        def _bobby_captcha_visible_now(self) -> bool: ...

    def _za_warudo_target(self) -> tuple[int, int] | None:
        value = getattr(cfg, "ZA_WARUDO_POINT", None)
        if not isinstance(value, (list, tuple)) or len(value) < 2:
            return None
        try:
            return int(value[0]), int(value[1])
        except (TypeError, ValueError):
            return None

    def _za_warudo_jittered(self, point: tuple[int, int]) -> tuple[int, int]:
        """Sorteia um alvo dentro do raio de erro ao redor do ponto salvo."""
        radius = max(0, int(cfg.ZA_WARUDO_POSITION_JITTER_PX))
        # Sorteio no círculo: na diagonal o desvio também não passa do raio.
        while True:
            dx = random.randint(-radius, radius)
            dy = random.randint(-radius, radius)
            if math.hypot(dx, dy) <= radius:
                break
        left, top, width, height = self.capture.bounds
        return (
            min(max(point[0] + dx, left), left + width - 1),
            min(max(point[1] + dy, top), top + height - 1),
        )

    def _za_warudo_interval(self) -> tuple[float, float]:
        low = max(0.0, float(cfg.ZA_WARUDO_INTERVAL_MIN))
        high = max(0.0, float(cfg.ZA_WARUDO_INTERVAL_MAX))
        return (min(low, high), max(low, high))

    def _za_warudo_schedule_next(self) -> None:
        low, high = self._za_warudo_interval()
        self.za_warudo_next_at = time.monotonic() + random.uniform(low, high)

    def _za_warudo_print_instructions(self) -> None:
        low, high = self._za_warudo_interval()
        print(
            f"[Za warudo] A cada {low:g}-{high:g}s (aleatório): pausa os outros "
            f"modos, pressiona '{cfg.ZA_WARUDO_KEY}', move o mouse até o ponto "
            "salvo e clica com o botão esquerdo."
        )
        print(
            "[Za warudo] O captcha tem prioridade: enquanto o BobbyFischer "
            "detecta/resolve o captcha, este modo fica pausado."
        )
        if self._za_warudo_target() is None:
            print(
                "AVISO: configure 'Za warudo: ponto do clique' na aba "
                "Calibração antes de ativar."
            )

    def _za_warudo_wait(self, seconds: float) -> bool:
        end = time.monotonic() + max(0.0, float(seconds))
        while time.monotonic() < end:
            if not self._can_work():
                return False
            time.sleep(max(0.0, min(0.01, end - time.monotonic())))
        return self._can_work()

    def _za_warudo_captcha_visible(self) -> bool:
        """Verifica o captcha quando o BobbyFischer está entre os modos."""
        try:
            return self._bobby_captcha_visible_now()
        except Exception as exc:  # noqa: BLE001 - leitura de tela pode falhar
            print(f"[Za warudo] Falha ao checar o captcha: {exc}")
            return False

    def _za_warudo_move(
        self,
        controller: pynput_mouse.Controller,
        target: tuple[int, int],
    ) -> bool:
        """Move o cursor em passos suaves até o ponto absoluto salvo."""
        start = controller.position
        if start is None:
            controller.position = target
            return self._can_work()

        start_x, start_y = int(start[0]), int(start[1])
        target_x, target_y = target
        steps = max(1, int(cfg.ZA_WARUDO_MOVE_STEPS))
        for step in range(1, steps + 1):
            if not self._can_work():
                return False
            ratio = step / steps
            eased = ratio * ratio * (3 - 2 * ratio)
            x = round(start_x + (target_x - start_x) * eased)
            y = round(start_y + (target_y - start_y) * eased)
            controller.position = (x, y)
            if not self._za_warudo_wait(cfg.ZA_WARUDO_MOVE_STEP_DELAY):
                return False
        controller.position = target
        return self._can_work()

    def _za_warudo_run_cycle(self) -> bool:
        target = self._za_warudo_target()
        if target is None:
            if not self.za_warudo_missing_warned:
                self.za_warudo_missing_warned = True
                print(
                    "[Za warudo] Ponto do clique não configurado; selecione "
                    "'Za warudo: ponto do clique' na aba Calibração."
                )
            return False
        if not self._can_work():
            return False
        if self._za_warudo_captcha_visible():
            print("[Za warudo] Captcha visível; ciclo adiado para não interromper a resolução.")
            return False

        target = self._za_warudo_jittered(target)
        SOUNDS.play_za_warudo()
        print(
            f"[Za warudo] Pausando os outros modos: tecla "
            f"'{cfg.ZA_WARUDO_KEY}' e clique esquerdo em {target}."
        )
        keyboard_lib.send(cfg.ZA_WARUDO_KEY)
        print(f"[Za warudo] Tecla '{cfg.ZA_WARUDO_KEY}' enviada.")
        if not self._za_warudo_wait(cfg.ZA_WARUDO_AFTER_KEY_DELAY):
            return False
        if self._za_warudo_captcha_visible():
            print("[Za warudo] Captcha detectado; ação cancelada para o captcha ser resolvido.")
            return False

        controller = pynput_mouse.Controller()
        if not self._za_warudo_move(controller, target):
            return False
        if not self._can_work():
            return False
        if self._za_warudo_captcha_visible():
            print("[Za warudo] Captcha detectado; clique cancelado para o captcha ser resolvido.")
            return False

        with self.tracker.ignore_synthetic_clicks(target, "left"):
            controller.press(pynput_mouse.Button.left)
            try:
                time.sleep(max(0.0, float(cfg.ZA_WARUDO_MOUSE_HOLD_SECONDS)))
            finally:
                controller.release(pynput_mouse.Button.left)
        print(f"[Za warudo] Clique esquerdo em {target}; outros modos retomam.")
        return self._za_warudo_wait(cfg.ZA_WARUDO_AFTER_CLICK_DELAY)

    def _za_warudo_tick(self) -> None:
        if BotMode.ZA_WARUDO not in self.active_modes:
            return
        if not self._is_active():
            return
        if self.za_warudo_next_at <= 0.0:
            self._za_warudo_schedule_next()
            return
        if time.monotonic() < self.za_warudo_next_at:
            return
        if self._mode_gate_blocked(BotMode.ZA_WARUDO):
            return
        if self._za_warudo_target() is None:
            self._za_warudo_run_cycle()  # avisa uma vez e não bloqueia os outros
            self._za_warudo_schedule_next()
            return
        if self._za_warudo_captcha_visible():
            self.za_warudo_next_at = time.monotonic() + cfg.ZA_WARUDO_CAPTCHA_RETRY
            return
        if not self._begin_exclusive(BotMode.ZA_WARUDO):
            return
        try:
            try:
                self._za_warudo_run_cycle()
            except Exception as exc:  # noqa: BLE001 - mouse/teclado podem falhar
                self._pause()
                print(f"\nErro no modo Za warudo: {exc}")
                return
        finally:
            self._end_exclusive(BotMode.ZA_WARUDO)
        self._za_warudo_schedule_next()
