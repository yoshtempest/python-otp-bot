"""Modo Gatuno: sequência de teclas em intervalos irregulares."""

from __future__ import annotations

import random
import time

import keyboard as keyboard_lib

import config as cfg
from modules.bot.base import BotBase
from modules.bot.states import State


class GatunoModeMixin(BotBase):
    """Executa o ciclo do Gatuno sem mouse, combate, loot ou leitura de tela."""

    def _gatuno_wait(self, seconds: float) -> bool:
        """Espera em passos curtos e devolve False se o bot foi pausado."""
        end = time.monotonic() + max(0.0, seconds)
        while time.monotonic() < end:
            if not self._can_work():
                return False
            time.sleep(max(0.0, min(0.01, end - time.monotonic())))
        return self._can_work()

    def _gatuno_schedule_next(self) -> None:
        """Sorteia o intervalo até o próximo combo."""
        self.gatuno_next_combo_at = time.monotonic() + random.uniform(
            cfg.GATUNO_INTERVAL_MIN, cfg.GATUNO_INTERVAL_MAX
        )

    def _handle_gatuno(self) -> None:
        """Dispara um combo completo quando o intervalo sorteado vence."""
        if self.mode_config.key.value != "gatuno":
            self.state = State.COMBAT
            return
        self._gatuno_tick()

    def _gatuno_tick(self) -> None:
        """Executa o Gatuno; o BobbyFischer reaproveita este mesmo passo."""
        if not self._can_work():
            return

        # Primeiro combo também respeita o intervalo de 0,5-1s.
        if self.gatuno_next_combo_at <= 0.0:
            self._gatuno_schedule_next()
            return

        if time.monotonic() < self.gatuno_next_combo_at:
            return

        try:
            if not self._gatuno_run_combo():
                return
        except Exception as exc:  # noqa: BLE001 - biblioteca de teclado pode falhar
            self._pause()
            print(f"\nErro no modo Gatuno: {exc}")
            return

        self._gatuno_schedule_next()

    def _gatuno_run_combo(self) -> bool:
        """Envia Ctrl+S/Ctrl+A, o primeiro E e mais quatro E espaçados."""
        combo = random.choice(cfg.GATUNO_CTRL_KEYS)
        keyboard_lib.send(combo)
        print(f"[Gatuno] Tecla '{combo}' enviada.")

        if not self._gatuno_wait(
            random.uniform(
                cfg.GATUNO_AFTER_CTRL_DELAY_MIN,
                cfg.GATUNO_AFTER_CTRL_DELAY_MAX,
            )
        ):
            return False

        keyboard_lib.send(cfg.GATUNO_FOLLOW_UP_KEY)
        print(f"[Gatuno] Tecla '{cfg.GATUNO_FOLLOW_UP_KEY}' enviada.")

        for _ in range(cfg.GATUNO_EXTRA_KEY_PRESSES):
            if not self._gatuno_wait(
                random.uniform(
                    cfg.GATUNO_EXTRA_KEY_DELAY_MIN,
                    cfg.GATUNO_EXTRA_KEY_DELAY_MAX,
                )
            ):
                return False
            keyboard_lib.send(cfg.GATUNO_FOLLOW_UP_KEY)

        print(
            f"[Gatuno] Tecla '{cfg.GATUNO_FOLLOW_UP_KEY}' repetida "
            f"{cfg.GATUNO_EXTRA_KEY_PRESSES} vez(es)."
        )
        return True
