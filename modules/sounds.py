"""Reprodução dos efeitos sonoros do bot no Windows.

MP3 usa o MCI do Windows (assíncrono e com baixa latência; ``play ... repeat``
para a música de fundo). Arquivos M4A e o tema do captcha usam um processo
PowerShell/WPF próprio em loop, que fica ativo até ser encerrado pelo bot.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import threading
from pathlib import Path

import config as cfg


class SoundPlayer:
    """Toca efeitos curtos, música de fundo e o tema do captcha."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._music_process: subprocess.Popen[bytes] | None = None
        self._background_process: subprocess.Popen[bytes] | None = None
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

    def _music_volume(self) -> float:
        return max(0.0, min(1.0, float(cfg.SOUNDS_MUSIC_VOLUME)))

    def _warn_once(self, key: str, message: str) -> None:
        with self._lock:
            if key in self._warned:
                return
            self._warned.add(key)
        print(message)

    def _close_mci(self, alias: str) -> None:
        mci = self._mci
        if mci is None:
            return
        try:
            import ctypes

            buffer = ctypes.create_unicode_buffer(256)
            with self._lock:
                mci(f"close {alias}", buffer, len(buffer), None)
        except (OSError, ValueError):
            pass

    def _play_mci(
        self,
        path_value: str,
        alias: str,
        *,
        repeat: bool = False,
        volume: float | None = None,
    ) -> None:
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
            level = self._volume() if volume is None else max(0.0, min(1.0, float(volume)))
            with self._lock:
                mci(f"close {alias}", buffer, len(buffer), None)
                code = mci(f'open "{path}" alias {alias}', buffer, len(buffer), None)
                if code != 0:
                    self._warn_once(
                        f"open:{alias}",
                        f"[Sons] Não foi possível abrir {path.name} (MCI {code}).",
                    )
                    return
                volume_value = round(level * 1000)
                mci(f"setaudio {alias} volume to {volume_value}", buffer, len(buffer), None)
                command = f"play {alias} repeat" if repeat else f"play {alias}"
                code = mci(command, buffer, len(buffer), None)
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

    def _launch_wpf_loop(
        self,
        path: Path,
        volume: float,
        warning_key: str,
    ) -> subprocess.Popen[bytes] | None:
        """Inicia o reprodutor WPF em loop e devolve o processo criado."""
        script = Path(__file__).with_name("sound_loop.ps1")
        powershell = shutil.which("powershell.exe") or shutil.which("powershell")
        if not powershell:
            powershell = shutil.which("pwsh")
        if not powershell:
            self._warn_once(
                "powershell",
                "[Sons] PowerShell não encontrado para reproduzir áudio em loop.",
            )
            return None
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
            f"{max(0.0, min(1.0, float(volume))):.3f}",
        ]
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            return subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
            )
        except (OSError, ValueError) as exc:
            self._warn_once(
                warning_key,
                f"[Sons] Falha ao iniciar a reprodução de {path.name}: {exc}",
            )
            return None

    @staticmethod
    def _stop_process(process: subprocess.Popen[bytes] | None) -> None:
        if process is None or process.poll() is not None:
            return
        try:
            process.terminate()
            process.wait(timeout=1.5)
        except subprocess.TimeoutExpired:
            try:
                process.kill()
                process.wait(timeout=1.0)
            except (OSError, subprocess.TimeoutExpired):
                pass
        except OSError:
            pass

    def play_bot_on(self) -> None:
        self._play_mci(cfg.SOUND_BOT_ON, "otp_bot_on")

    def play_bot_off(self) -> None:
        self._play_mci(cfg.SOUND_BOT_OFF, "otp_bot_off")

    def play_za_warudo(self) -> None:
        self._play_mci(cfg.SOUND_ZA_WARUDO, "otp_za_warudo")

    def play_captcha_failed(self) -> None:
        self._play_mci(cfg.SOUND_CAPTCHA_FAILED, "otp_captcha_failed")

    def start_background_music(self, path_value: str) -> None:
        """Toca a música escolhida em loop até ser parada."""
        if not self._enabled():
            return
        path = Path(path_value)
        suffix = path.suffix.lower()
        if not path.is_file():
            self.stop_background_music()
            self._warn_once(
                f"music-missing:{path}",
                f"[Sons] Arquivo de música não encontrado: {path}",
            )
            return
        if suffix not in (".mp3", ".m4a"):
            self.stop_background_music()
            self._warn_once(
                f"music-format:{suffix}",
                "[Sons] Formato de música não suportado; use .mp3 ou .m4a.",
            )
            return
        with self._lock:
            self.stop_background_music()
            if suffix == ".m4a":
                self._background_process = self._launch_wpf_loop(
                    path,
                    self._music_volume(),
                    f"music-start:{path}",
                )
            else:
                self._play_mci(
                    str(path),
                    "otp_music",
                    repeat=True,
                    volume=self._music_volume(),
                )

    def stop_background_music(self) -> None:
        """Interrompe a música de fundo (MP3 ou M4A)."""
        with self._lock:
            process = self._background_process
            self._background_process = None
            self._close_mci("otp_music")
        self._stop_process(process)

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
            self._music_process = self._launch_wpf_loop(
                path,
                self._volume(),
                "theme-start",
            )

    def stop_captcha_theme(self) -> None:
        """Interrompe a música do captcha imediatamente."""
        with self._lock:
            process = self._music_process
            self._music_process = None
        self._stop_process(process)

    def stop_all(self) -> None:
        """Encerra as músicas em loop e fecha os aliases MCI ao sair do bot."""
        self.stop_captcha_theme()
        self.stop_background_music()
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
                    "otp_music",
                ):
                    mci(f"close {alias}", buffer, len(buffer), None)
        except (OSError, ValueError):
            pass


SOUNDS = SoundPlayer()
