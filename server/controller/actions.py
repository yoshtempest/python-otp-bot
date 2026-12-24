"""Ações do bot e escolhas da interface."""

from __future__ import annotations

import threading
from typing import Any

import config as cfg
from bot import Bot
from modules.attack_keys import normalize_keys, parse_loop_interval
from modules.bot.modes import BotMode, mode_config, normalize_modes
from modules.calibration import apply_to_config
from modules.profile import PROFILE
from server.controller.errors import ControllerError
from server.controller.host import ControllerHost


class ActionsMixin(ControllerHost):
    def set_modes(self, modes: list[str]) -> dict[str, Any]:
        try:
            values = normalize_modes(modes)
        except (TypeError, ValueError) as exc:
            raise ControllerError(str(exc)) from exc
        with self._lock:
            self._ensure_stopped("Não dá para trocar os modos com o bot em execução.")
            self.selected_modes = values
        return self.state_payload()

    def set_mode(self, mode: str) -> dict[str, Any]:
        """Compatibilidade: define um único modo."""
        return self.set_modes([mode])

    def set_attack_keys(self, keys: list[str]) -> dict[str, Any]:
        normalized = normalize_keys(keys)
        if not normalized:
            raise ControllerError("Informe pelo menos uma tecla de ataque.")
        with self._lock:
            self._ensure_stopped("Não dá para editar as teclas com o bot em execução.")
            self.attack_keys = normalized
        return self.state_payload()

    def set_loop_interval(self, seconds: float) -> dict[str, Any]:
        """Define o tempo entre loops do modo Apenas teclado."""
        try:
            value = parse_loop_interval(seconds)
        except ValueError as exc:
            raise ControllerError(str(exc)) from exc
        with self._lock:
            self._ensure_stopped("Não dá para editar o tempo entre loops com o bot em execução.")
            self.loop_interval = value
        return self.state_payload()

    def start(self) -> dict[str, Any]:
        with self._lock:
            if self.thread is not None and self.thread.is_alive():
                raise ControllerError("O bot já está em execução.")
            modes = tuple(self.selected_modes)
            configs = [mode_config(mode) for mode in modes]
            apply_to_config(cfg)  # relê calibration.json
            mimic = (
                self.mimic_payload()
                if any(mode in (BotMode.MIMIC, BotMode.MEGAZORD) for mode in modes)
                else None
            )
            if mimic is not None and mimic["action"] == "play" and not mimic["recording"]:
                raise ControllerError("Escolha uma gravação do mímico para reproduzir.")
            bot = Bot(
                modes=modes,
                attack_keys=tuple(self.attack_keys),
                loop_interval=self.loop_interval,
                capture_points=tuple(self.capture_points),
                mimic_action=mimic["action"] if mimic else self.mimic_action,
                mimic_recording=mimic["recording"] if mimic else self.mimic_recording,
                mimic_loop=mimic["loop"] if mimic else self.mimic_loop,
                crazy_rules=self.crazy_rules,
            )
            bot.on_event = self._on_bot_event
            self.bot = bot
            if any(item.show_target for item in configs):
                self.overlay.start()
            self.thread = threading.Thread(target=self._run_bot, args=(bot,), name="otp-bot", daemon=True)
            self.log("\n--- " + ", ".join(item.label for item in configs) + " ---\n")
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
        PROFILE.tick(False)
        self.publish({"type": "status", "state": self.state_payload()})
        return self.state_payload()
