"""Ciclo de vida."""

from __future__ import annotations

from modules.bot.base.attrs import BotAttrs


class BotLifecycleBase(BotAttrs):


    def _emit_event(self, name: str, payload: object = None) -> None:

        """Avisa a interface sobre algo que aconteceu, sem depender dela."""

        if self.on_event is None:

            return

        try:

            self.on_event(name, payload)

        except Exception as exc:  # noqa: BLE001 - a interface nunca para o bot

            print(f"[interface] evento {name} falhou: {exc}")



    #montagem

    def _configure_pyautogui(self) -> None:

        """Aplica pausa e fail-safe do PyAutoGUI a partir do config."""
