"""Ações do bot e escolhas da interface."""

from __future__ import annotations

import threading
from typing import Any

import config as cfg
from bot import Bot
from modules.attack_keys import normalize_keys
from modules.bot.modes import BotMode, mode_config
from modules.calibration import apply_to_config
from server.controller.errors import ControllerError


class ActionsMixin:
    def set_mode(self, mode: str) -> dict[str, Any]:
        try:
            value = BotMode(mode)
        except ValueError as exc:
            raise ControllerError("Escolha um tipo de bot válido.") from exc
        with self._lock:
            self._ensure_stopped("Não dá para trocar o modo com o bot em execução.")
            self.selected_mode = value
        return self.state_payload()

    def set_attack_keys(self, keys: list[str]) -> dict[str, Any]:
        normalized = normalize_keys(keys)
        if not normalized:
            raise ControllerError("Informe pelo menos uma tecla de ataque.")
        with self._lock:
            self._ensure_stopped("Não dá para editar as teclas com o bot em execução.")
            self.attack_keys = normalized
        return self.state_payload()


    def start(self) -> dict[str, Any]:
        with self._lock:
            if self.thread is not None and self.thread.is_alive():
                raise ControllerError("O bot já está em execução.")
            mode = self.selected_mode
            config = mode_config(mode)
            apply_to_config(cfg)  # relê calibration.json
            mimic = self.mimic_payload() if mode is BotMode.MIMIC else None
            if mimic is not None and mimic["action"] == "play" and not mimic["recording"]:
                raise ControllerError("Escolha uma gravação do mímico para reproduzir.")
            bot = Bot(
                mode=mode,
                attack_keys=tuple(self.attack_keys),
                capture_points=tuple(self.capture_points),
                mimic_action=mimic["action"] if mimic else self.mimic_action,
                mimic_recording=mimic["recording"] if mimic else self.mimic_recording,
                mimic_loop=mimic["loop"] if mimic else self.mimic_loop,
            )
            bot.on_event = self._on_bot_event
            self.bot = bot
            if config.show_target:
                self.overlay.start()
            self.thread = threading.Thread(target=self._run_bot, args=(bot,), name="otp-bot", daemon=True)
            self.log(f"\n--- {config.label} ---\n")
        self.thread.start()
        self.publish({"type": "status", "state": self.state_payload()})
        return self.state_payload()

    def toggle(self) -> dict[str, Any]:
        with self._lock:
            bot = self.bot
            alive = self.thread is not None and self.thread.is_alive()
        if bot is None or not alive:
            raise ControllerError("Inicie o bot antes de ativar/pausar.")
        bot.toggle()
        self.publish({"type": "status", "state": self.state_payload()})
        return self.state_payload()

    def stop(self) -> dict[str, Any]:
        self.overlay.hide()
        with self._lock:
            bot = self.bot
            if bot is not None:
                bot.running.clear()
                bot.shutdown.set()
        self.publish({"type": "status", "state": self.state_payload()})
        return self.state_payload()
