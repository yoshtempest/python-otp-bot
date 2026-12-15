"""Execução da thread do bot e eventos."""

from __future__ import annotations

from bot import Bot
from server.controller.host import ControllerHost


class RuntimeMixin(ControllerHost):
    def shutdown(self) -> None:
        """Encerra a thread do bot e o marcador quando o servidor fecha."""
        self.stop()
        thread = self.thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=2.0)
        self.overlay.close()

    def _run_bot(self, bot: Bot) -> None:
        """Executa o loop do bot e mantém a interface informada."""
        try:
            bot.run()
        except Exception as exc:  # noqa: BLE001 - erro do bot não derruba a API
            print(f"\nErro no bot: {exc}\n")
        finally:
            self.overlay.hide()
            self.publish({"type": "status", "state": self.state_payload()})

    def _on_bot_event(self, name: str, payload: object) -> None:
        """Recebe eventos do bot e repassa ao marcador e ao navegador."""
        if isinstance(payload, tuple) and len(payload) == 2:
            killed = name == "enemy_killed"
            self.overlay.show((int(payload[0]), int(payload[1])), killed=killed)
            self.publish(
                {
                    "type": "target",
                    "killed": killed,
                    "position": [int(payload[0]), int(payload[1])],
                }
            )
