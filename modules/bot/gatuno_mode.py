"""Modo Gatuno: sequência de teclas em intervalos irregulares."""

from __future__ import annotations

import ctypes
import random
import time
from io import BytesIO

import keyboard as keyboard_lib
import pyautogui

import config as cfg
from modules.bot.base import BotBase
from modules.bot.modes import BotMode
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

    def _gatuno_sleep(self, seconds: float) -> bool:
        """Espera sem exigir que o bot continue ativo (usado no alerta)."""
        end = time.monotonic() + max(0.0, seconds)
        while time.monotonic() < end:
            if self.shutdown.is_set():
                return False
            time.sleep(max(0.0, min(0.01, end - time.monotonic())))
        return not self.shutdown.is_set()

    def _gatuno_enemy_present(self) -> bool | None:
        if not self.death.battle_menu_ready():
            return None
        return self.death.enemy_present()

    def _gatuno_reset_enemy_alert(self) -> None:
        self.gatuno_enemy_seen_at = 0.0
        self.gatuno_enemy_alert_after = 0.0

    def _gatuno_copy_screenshot_to_clipboard(self) -> bool:
        image = pyautogui.screenshot()
        output = BytesIO()
        image.convert('RGB').save(output, 'BMP')
        data = output.getvalue()[14:]  # BMP sem cabeçalho de arquivo = DIB
        output.close()
        if not data:
            return False

        CF_DIB = 8
        GMEM_MOVEABLE = 0x0002
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        kernel32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
        kernel32.GlobalAlloc.restype = ctypes.c_void_p
        kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
        kernel32.GlobalLock.restype = ctypes.c_void_p
        kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
        kernel32.GlobalUnlock.restype = ctypes.c_int
        user32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
        user32.SetClipboardData.restype = ctypes.c_void_p

        for _ in range(5):
            if user32.OpenClipboard(None):
                break
            time.sleep(0.05)
        else:
            return False
        try:
            if not user32.EmptyClipboard():
                return False
            handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
            if not handle:
                return False
            locked = kernel32.GlobalLock(handle)
            if not locked:
                return False
            try:
                ctypes.memmove(locked, data, len(data))
            finally:
                kernel32.GlobalUnlock(handle)
            return bool(user32.SetClipboardData(CF_DIB, handle))
        finally:
            user32.CloseClipboard()

    def _gatuno_handle_enemy_alert(self) -> bool:
        """Se houver inimigo por 5-10s, pausa Gatuno e envia mensagem + print.

        Retorna True quando o alerta foi disparado (fluxo especial executado).
        """
        # Só no modo Gatuno puro (BobbyFischer reaproveita _gatuno_tick).
        # Com o Fulano ligado, quem avisa é ele.
        if (
            self.mode_config.key.value != 'gatuno'
            or BotMode.FULANO in self.active_modes
        ):
            self._gatuno_reset_enemy_alert()
            return False

        present = self._gatuno_enemy_present()
        if present is not True:
            self._gatuno_reset_enemy_alert()
            return False

        now = time.monotonic()
        if self.gatuno_enemy_seen_at <= 0.0:
            self.gatuno_enemy_seen_at = now
            self.gatuno_enemy_alert_after = now + random.uniform(
                cfg.GATUNO_ENEMY_ALERT_WAIT_MIN, cfg.GATUNO_ENEMY_ALERT_WAIT_MAX)
            print(f"[Gatuno] Inimigo no BattleMenu; aguardando confirmação por {self.gatuno_enemy_alert_after - now:.1f}s.")
            return False
        if now < self.gatuno_enemy_alert_after:
            return False
        if self._gatuno_enemy_present() is not True:
            self._gatuno_reset_enemy_alert()
            return False

        messages = tuple(getattr(cfg, 'GATUNO_ALERT_MESSAGES', ()))
        if not messages:
            try:
                from msg.actions import LIST_MSG as messages  # type: ignore[assignment]
                messages = tuple(messages)
            except Exception:  # noqa: BLE001
                messages = ()
        if not messages:
            print('[Gatuno] Inimigo detectado por tempo prolongado, mas não há mensagens configuradas.')
            self._gatuno_reset_enemy_alert()
            return False

        print('[Gatuno] BattleMenu segue com inimigo; pausando Gatuno para enviar mensagem.')
        self._gatuno_reset_enemy_alert()
        message = random.choice(messages)

        # Para o modo Gatuno antes de mexer no chat/janelas.
        self._pause()
        if not self._gatuno_sleep(0.1):
            return True

        keyboard_lib.send('enter')
        if not self._gatuno_sleep(0.2):
            return True
        try:
            pyautogui.write(message, interval=0.02)
        except Exception:  # noqa: BLE001
            try:
                keyboard_lib.write(message)
            except Exception as exc:  # noqa: BLE001
                print(f'[Gatuno] Falha ao escrever mensagem: {exc}')
        if not self._gatuno_sleep(0.05):
            return True
        # tira print e copia para área de transferência
        copied = False
        try:
            copied = self._gatuno_copy_screenshot_to_clipboard()
        except Exception as exc:  # noqa: BLE001
            print(f'[Gatuno] Falha ao copiar print: {exc}')
        if not copied:
            print('[Gatuno] Não consegui copiar a screenshot para a área de transferência.')
        if not self._gatuno_sleep(0.1):
            return True
        keyboard_lib.send('alt+tab')
        if not self._gatuno_sleep(0.4):
            return True
        if copied:
            keyboard_lib.send('ctrl+v')
            if not self._gatuno_sleep(0.25):
                return True
        keyboard_lib.send('enter')
        print('[Gatuno] Mensagem/print enviados (fluxo de alerta). Bot permanece pausado.')
        return True

    def _gatuno_schedule_next(self) -> None:
        self.gatuno_next_combo_at = time.monotonic() + random.uniform(
            cfg.GATUNO_INTERVAL_MIN, cfg.GATUNO_INTERVAL_MAX)

    def _handle_gatuno(self) -> None:
        if BotMode.GATUNO not in self.active_modes:
            self.state = State.COMBAT
            return
        self._gatuno_tick()

    def _gatuno_tick(self) -> None:
        if not self._can_work():
            return
        try:
            if self._gatuno_handle_enemy_alert():
                return
        except Exception as exc:  # noqa: BLE001
            self._pause()
            print(f"\nErro no alerta do Gatuno: {exc}")
            return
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
