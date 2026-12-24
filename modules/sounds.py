"""Reprodução dos efeitos sonoros do bot no Windows.

MP3 usa o MCI do Windows (assíncrono e com baixa latência). O tema do captcha
é M4A e toca em um processo PowerShell/WPF próprio, que fica em loop até ser
encerrado quando o captcha é resolvido.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import threading
from pathlib import Path

import config as cfg


class SoundPlayer:
    """Toca efeitos curtos e controla a música do captcha."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._music_process: subprocess.Popen[bytes] | None = None
        self._warned: set[str] = set()
        self._mci = None
        if os.name == "nt":
            self._setup_mci()

    def _setup_mci(self) -> None:
        try:
            import ctypes
            from ctypes import wintypes

            winmm = ctypes.WinDLL("winmm")
            mci = winmm.mciSendStringW
            mci.argtypes = [
                wintypes.LPCWSTR,
                wintypes.LPWSTR,
                wintypes.UINT,
                wintypes.HWND,
            ]
            mci.restype = wintypes.UINT
            self._mci = mci
        except (AttributeError, OSError):
            self._mci = None

    def _enabled(self) -> bool:
        return bool(cfg.SOUNDS_ENABLED) and os.name == "nt"

    def _volume(self) -> float:
        return max(0.0, min(1.0, float(cfg.SOUNDS_VOLUME)))

    def _warn_once(self, key: str, message: str) -> None:
        with self._lock:
            if key in self._warned:
                return
            self._warned.add(key)
        print(message)

    def _play_mci(self, path_value: str, alias: str) -> None:
        """Toca um MP3 em segundo plano e substitui a reprodução anterior."""
        if not self._enabled():
            return
        path = Path(path_value)
        if not path.is_file():
            self._warn_once(f"missing:{path}", f"[Sons] Arquivo não encontrado: {path}")
            return
        mci = self._mci
        if mci is None:
            self._warn_once("mci", "[Sons] Reprodução de MP3 indisponível neste sistema.")
            return

        buffer = None
        try:
            import ctypes

            buffer = ctypes.create_unicode_buffer(256)
            with self._lock:
                mci(f"close {alias}", buffer, len(buffer), None)
                code = mci(f'open "{path}" alias {alias}', buffer, len(buffer), None)
                if code != 0:
                    self._warn_once(
                        f"open:{alias}",
                        f"[Sons] Não foi possível abrir {path.name} (MCI {code}).",
                    )
                    return
                volume = round(self._volume() * 1000)
                mci(f"setaudio {alias} volume to {volume}", buffer, len(buffer), None)
                code = mci(f"play {alias}", buffer, len(buffer), None)
                if code != 0:
                    mci(f"close {alias}", buffer, len(buffer), None)
                    self._warn_once(
                        f"play:{alias}",
                        f"[Sons] Não foi possível tocar {path.name} (MCI {code}).",
                    )
        except (OSError, ValueError) as exc:  # ctypes/MCI podem falhar
            self._warn_once(
                f"mci-error:{alias}",
                f"[Sons] Falha ao tocar {path.name}: {exc}",
            )

    def play_bot_on(self) -> None:
        self._play_mci(cfg.SOUND_BOT_ON, "otp_bot_on")

    def play_bot_off(self) -> None:
        self._play_mci(cfg.SOUND_BOT_OFF, "otp_bot_off")

    def play_za_warudo(self) -> None:
        self._play_mci(cfg.SOUND_ZA_WARUDO, "otp_za_warudo")

    def play_captcha_failed(self) -> None:
        self._play_mci(cfg.SOUND_CAPTCHA_FAILED, "otp_captcha_failed")

    def start_captcha_theme(self) -> None:
        """Inicia a música do captcha em loop (uma vez por sessão)."""
        if not self._enabled():
            return
        path = Path(cfg.SOUND_CAPTCHA_THEME)
        if not path.is_file():
            self._warn_once(f"missing:{path}", f"[Sons] Arquivo não encontrado: {path}")
            return
        with self._lock:
            process = self._music_process
            if process is not None and process.poll() is None:
                return
            self._music_process = None
            script = Path(__file__).with_name("sound_loop.ps1")
            powershell = shutil.which("powershell.exe") or shutil.which("powershell")
            if not powershell:
                powershell = shutil.which("pwsh")
            if not powershell:
                self._warn_once(
                    "powershell",
                    "[Sons] PowerShell não encontrado para tocar o tema do captcha.",
                )
                return
            command = [
                powershell,
                "-NoProfile",
                "-NonInteractive",
                "-STA",
                "-ExecutionPolicy",
                "Bypass",
                "-WindowStyle",
                "Hidden",
                "-File",
                str(script),
                str(path),
                f"{self._volume():.3f}",
            ]
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            try:
                self._music_process = subprocess.Popen(
                    command,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=flags,
                )
            except (OSError, ValueError) as exc:
                self._warn_once(
                    "theme-start",
                    f"[Sons] Falha ao iniciar o tema do captcha: {exc}",
                )
                self._music_process = None

    def stop_captcha_theme(self) -> None:
        """Interrompe a música do captcha imediatamente."""
        with self._lock:
            process = self._music_process
            self._music_process = None
        if process is None:
            return
        if process.poll() is None:
            try:
                process.terminate()
                process.wait(timeout=1.5)
            except subprocess.TimeoutExpired:
                process.kill()
            except OSError:
                pass

    def stop_all(self) -> None:
        """Encerra a música e fecha os aliases MCI ao sair do bot."""
        self.stop_captcha_theme()
        mci = self._mci
        if mci is None:
            return
        try:
            import ctypes

            buffer = ctypes.create_unicode_buffer(256)
            with self._lock:
                for alias in (
                    "otp_bot_on",
                    "otp_bot_off",
                    "otp_za_warudo",
                    "otp_captcha_failed",
                ):
                    mci(f"close {alias}", buffer, len(buffer), None)
        except (OSError, ValueError):
            pass


SOUNDS = SoundPlayer()
