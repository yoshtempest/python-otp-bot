"""Modo Gatuno: sequência de teclas em intervalos irregulares."""

from __future__ import annotations

import ctypes
import random
import time

import keyboard as keyboard_lib

import config as cfg
from modules.bot.base import BotBase
from modules.bot.states import State

_VK = {"ctrl": 0x11, "w": 0x57, "a": 0x41, "s": 0x53, "d": 0x44}
_UP = 0x0002
_user32 = ctypes.windll.user32


def _down(name: str) -> bool:
    try:
        return bool(_user32.GetAsyncKeyState(_VK[name]) & 0x8000)
    except Exception:  # noqa: BLE001
        return keyboard_lib.is_pressed(name)


def _press(name: str) -> None:
    vk = _VK[name]
    _user32.keybd_event(vk, _user32.MapVirtualKeyW(vk, 0), 0, 0)


def _release(name: str) -> None:
    vk = _VK[name]
    _user32.keybd_event(vk, _user32.MapVirtualKeyW(vk, 0), _UP, 0)


class GatunoModeMixin(BotBase):
    """Executa o ciclo do Gatuno sem mouse, combate, loot ou leitura de tela."""

    def _gatuno_wait(self, seconds: float) -> bool:
        end = time.monotonic() + max(0.0, seconds)
        while time.monotonic() < end:
            if not self._can_work():
                return False
            time.sleep(max(0.0, min(0.01, end - time.monotonic())))
        return self._can_work()

    def _gatuno_schedule_next(self) -> None:
        self.gatuno_next_combo_at = time.monotonic() + random.uniform(
            cfg.GATUNO_INTERVAL_MIN, cfg.GATUNO_INTERVAL_MAX)

    def _handle_gatuno(self) -> None:
        if self.mode_config.key.value != "gatuno":
            self.state = State.COMBAT
            return
        self._gatuno_tick()

    def _gatuno_tick(self) -> None:
        if not self._can_work():
            return
        if self.gatuno_next_combo_at <= 0.0:
            self._gatuno_schedule_next()
            return
        if time.monotonic() < self.gatuno_next_combo_at:
            return
        try:
            if not self._gatuno_run_combo():
                return
        except Exception as exc:  # noqa: BLE001
            self._pause()
            print(f"\nErro no modo Gatuno: {exc}")
            return
        self._gatuno_schedule_next()

    def _gatuno_run_combo(self) -> bool:
        """Segura Ctrl, confirma Ctrl, só então envia S/A/W/D e solta Ctrl."""
        combo = random.choice(cfg.GATUNO_CTRL_KEYS)
        _, key = combo.split("+", 1)
        key = key.lower()
        _release(key)
        _press("ctrl")
        try:
            for _ in range(30):
                if _down("ctrl"):
                    break
                _press("ctrl")
                time.sleep(0.01)
            if not _down("ctrl"):
                print("[Gatuno] Ctrl não confirmou; combo ignorado para evitar tecla solta.")
                return True
            # Regra absoluta: W/A/S/D só pode ser emitida com Ctrl segurado.
            _press(key)
            hold_until = time.monotonic() + random.uniform(
                cfg.GATUNO_CTRL_RELEASE_MIN, cfg.GATUNO_CTRL_RELEASE_MAX)
            while time.monotonic() < hold_until:
                if not _down("ctrl"):
                    _release(key)
                    print("[Gatuno] Ctrl caiu; letra solta para evitar tecla sem Ctrl.")
                    return True
                time.sleep(0.001)
            _release(key)
            time.sleep(0.01)
        finally:
            _release(key)
            _release("ctrl")
        print(f"[Gatuno] Tecla '{combo}' enviada.")
        delay = random.uniform(cfg.GATUNO_AFTER_CTRL_DELAY_MIN, cfg.GATUNO_AFTER_CTRL_DELAY_MAX)
        if not self._gatuno_wait(delay):
            return False
        keyboard_lib.send(cfg.GATUNO_FOLLOW_UP_KEY)
        print(f"[Gatuno] Tecla '{cfg.GATUNO_FOLLOW_UP_KEY}' enviada.")
        extra = random.randint(cfg.GATUNO_EXTRA_KEY_PRESSES_MIN, cfg.GATUNO_EXTRA_KEY_PRESSES_MAX)
        for _ in range(extra):
            delay = random.uniform(cfg.GATUNO_EXTRA_KEY_DELAY_MIN, cfg.GATUNO_EXTRA_KEY_DELAY_MAX)
            if not self._gatuno_wait(delay):
                return False
            keyboard_lib.send(cfg.GATUNO_FOLLOW_UP_KEY)
        print(f"[Gatuno] Tecla '{cfg.GATUNO_FOLLOW_UP_KEY}' repetida {extra} vez(es).")
        return True
