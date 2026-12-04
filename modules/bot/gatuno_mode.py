"""Modo Gatuno: combos de teclado e movimentos irregulares do mouse."""

from __future__ import annotations

import random
import time

import keyboard as keyboard_lib
import pyautogui
from pynput import mouse as pynput_mouse

import config as cfg
from modules.bot.base import BotBase
from modules.bot.states import State

Point = tuple[int, int]


def gatuno_offsets(start: Point, anchor: Point) -> tuple[int, int]:
    """Calcula os deslocamentos para cima e para a direita.

    O desvio da posição inicial (até ``GATUNO_RETURN_JITTER_PX``) é
    compensado deslocando a faixa sorteada. Exemplo: se o cursor voltou 5px
    à esquerda da âncora, o próximo movimento para a direita sorteia entre
    85 e 120px em vez de 80-120px.
    """
    dx = int(start[0]) - int(anchor[0])
    dy = int(start[1]) - int(anchor[1])

    up_low = cfg.GATUNO_UP_MIN + max(0, dy)
    up_high = cfg.GATUNO_UP_MAX - max(0, -dy)
    right_low = cfg.GATUNO_RIGHT_MIN + max(0, -dx)
    right_high = cfg.GATUNO_RIGHT_MAX - max(0, dx)
    up_low, up_high = sorted((up_low, up_high))
    right_low, right_high = sorted((right_low, right_high))

    return random.randint(up_low, up_high), random.randint(right_low, right_high)


class GatunoModeMixin(BotBase):
    """Executa o ciclo do Gatuno sem combate, loot ou leitura de tela."""

    def _gatuno_pointer_position(self) -> Point:
        """Lê a posição atual do cursor em pixels reais."""
        position = pynput_mouse.Controller().position
        if position is None:
            return (0, 0)
        return (int(position[0]), int(position[1]))

    def _gatuno_prepare(self) -> None:
        """Marca a posição inicial e libera o primeiro combo."""
        anchor = self._gatuno_pointer_position()
        self.gatuno_anchor = anchor
        self.gatuno_current_start = anchor
        self.gatuno_next_combo_at = 0.0

    def _gatuno_wait(self, seconds: float) -> bool:
        """Espera em passos curtos e devolve False se o bot foi pausado."""
        end = time.monotonic() + max(0.0, seconds)
        while time.monotonic() < end:
            if not self._can_work():
                return False
            time.sleep(max(0.0, min(0.01, end - time.monotonic())))
        return self._can_work()

    def _handle_gatuno(self) -> None:
        """Dispara um combo completo quando o intervalo sorteado vence."""
        if self.mode_config.key.value != "gatuno":
            self.state = State.COMBAT
            return

        if not self._can_work():
            return

        if self.gatuno_anchor is None or self.gatuno_current_start is None:
            self._gatuno_prepare()

        if time.monotonic() < self.gatuno_next_combo_at:
            return

        try:
            if not self._gatuno_run_combo():
                return
        except pyautogui.FailSafeException:
            self._pause()
            print("\nModo Gatuno interrompido pelo fail-safe do PyAutoGUI.")
            return
        except Exception as exc:  # noqa: BLE001 - mouse/teclado podem falhar
            self._pause()
            print(f"\nErro no modo Gatuno: {exc}")
            return

        self.gatuno_next_combo_at = (
            time.monotonic()
            + random.uniform(cfg.GATUNO_INTERVAL_MIN, cfg.GATUNO_INTERVAL_MAX)
        )

    def _gatuno_run_combo(self) -> bool:
        """Executa teclas, deslocamentos e os quatro cliques direitos."""
        anchor = self.gatuno_anchor
        start = self.gatuno_current_start
        if anchor is None or start is None:
            return False

        controller = pynput_mouse.Controller()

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
        if not self._can_work():
            return False

        up, right = gatuno_offsets(start, anchor)
        up_target = (start[0], start[1] - up)
        right_target = (up_target[0] + right, up_target[1])
        controller.position = up_target
        controller.position = right_target
        print(
            f"[Gatuno] Subiu {up}px e andou {right}px para a direita "
            f"até {right_target}."
        )

        for index in range(cfg.GATUNO_RIGHT_CLICKS):
            controller.click(pynput_mouse.Button.right)
            if index + 1 < cfg.GATUNO_RIGHT_CLICKS:
                if not self._gatuno_wait(
                    random.uniform(
                        cfg.GATUNO_CLICK_INTERVAL_MIN,
                        cfg.GATUNO_CLICK_INTERVAL_MAX,
                    )
                ):
                    return False
        print(
            f"[Gatuno] {cfg.GATUNO_RIGHT_CLICKS} cliques direitos "
            f"em {right_target}."
        )

        jitter = cfg.GATUNO_RETURN_JITTER_PX
        return_target = (
            anchor[0] + random.randint(-jitter, jitter),
            anchor[1] + random.randint(-jitter, jitter),
        )
        controller.position = return_target
        self.gatuno_current_start = return_target
        print(f"[Gatuno] Voltou para {return_target}.")
        return True
