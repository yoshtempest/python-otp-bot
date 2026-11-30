"""Modo Capture: teclas periódicas e ciclo de pontos do mouse."""

from __future__ import annotations

import time

import keyboard as keyboard_lib
import pyautogui
from pynput import mouse as pynput_mouse

import config as cfg
from modules.bot.base import BotBase


class CaptureModeMixin(BotBase):
    """Executa o loop do modo Capture sem interferir no loot/combat."""

    def _handle_capture(self) -> None:
        """Pressiona teclas periódicas e percorre os pontos do mouse."""
        if self.mode_config.key.value != "capture":
            self.state = self.state.COMBAT
            return

        self._capture_press_extra_keys_if_due()
        self._capture_press_key_if_due()

        if not self.capture_points:
            return

        if self.capture_index >= len(self.capture_points):
            self.capture_index = 0

        point = self.capture_points[self.capture_index]
        try:
            self._capture_visit_point(point)
        except pyautogui.FailSafeException:
            self._pause()
            print("\nModo Capture interrompido pelo fail-safe do PyAutoGUI.")
            return
        except Exception as exc:  # noqa: BLE001 - mouse/teclado podem falhar
            self._pause()
            print(f"\nErro no modo Capture: {exc}")
            return

        self.capture_index = (self.capture_index + 1) % len(self.capture_points)

    def _capture_press_key_if_due(self) -> None:
        """Pressiona a tecla configurada a cada intervalo fixo (Z)."""
        now = time.monotonic()
        if now < self.capture_next_key_at:
            return
        keyboard_lib.send(cfg.CAPTURE_KEY)
        print(f"[Capture] Tecla '{cfg.CAPTURE_KEY}' enviada.")
        if cfg.CAPTURE_AFTER_KEY_DELAY > 0:
            time.sleep(cfg.CAPTURE_AFTER_KEY_DELAY)
        self.capture_next_key_at = time.monotonic() + cfg.CAPTURE_KEY_INTERVAL

    def _capture_press_extra_keys_if_due(self) -> None:
        """Pressiona todas as teclas extras e aguarda 1s antes de repetir."""
        now = time.monotonic()
        next_at = getattr(self, "capture_next_extra_keys_at", 0.0)
        if now < next_at:
            return
        for key in cfg.CAPTURE_EXTRA_KEYS:
            keyboard_lib.send(key)
            if cfg.KEY_GAP_SECONDS > 0:
                time.sleep(cfg.KEY_GAP_SECONDS)
        print(f"[Capture] Teclas {', '.join(cfg.CAPTURE_EXTRA_KEYS)} enviadas.")
        # A pausa conta a partir do fim do lote, não do início.
        self.capture_next_extra_keys_at = (
            time.monotonic() + cfg.CAPTURE_EXTRA_KEYS_INTERVAL
        )

    def _capture_visit_point(self, point: tuple[int, int]) -> None:
        """Move até o ponto, pressiona Z (contexto da ação) e clica esquerdo."""
        controller = pynput_mouse.Controller()
        controller.position = (int(point[0]), int(point[1]))
        if cfg.CAPTURE_AFTER_MOVE_DELAY > 0:
            time.sleep(cfg.CAPTURE_AFTER_MOVE_DELAY)

        keyboard_lib.send(cfg.CAPTURE_KEY)
        if cfg.CAPTURE_AFTER_KEY_DELAY > 0:
            time.sleep(cfg.CAPTURE_AFTER_KEY_DELAY)

        target = pynput_mouse.Button.left
        if cfg.CAPTURE_MOUSE_CLICK_BUTTON == "right":
            target = pynput_mouse.Button.right
        controller.press(target)
        time.sleep(cfg.CAPTURE_MOUSE_HOLD_SECONDS)
        controller.release(target)
        print(
            f"[Capture] Ponto {point}: moveu, tecla '{cfg.CAPTURE_KEY}', "
            f"clique {cfg.CAPTURE_MOUSE_CLICK_BUTTON}."
        )
        if cfg.CAPTURE_AFTER_CLICK_DELAY > 0:
            time.sleep(cfg.CAPTURE_AFTER_CLICK_DELAY)
