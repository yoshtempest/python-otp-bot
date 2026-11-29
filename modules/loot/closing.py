"""Fechamento do painel com botão esquerdo no X (nunca com ESC)."""

from __future__ import annotations

import time
from collections.abc import Callable

from modules.loot.collector_base import LootCollectorBase
from modules.loot.models import LootPanel


class ClosingMixin(LootCollectorBase):
    """Clica no X e confirma que o painel desapareceu."""

    def close_panel(
        self, panel: LootPanel, should_continue: Callable[[], bool]
    ) -> bool:
        """Clica no X para fechar o painel."""
        if self.detector.find() is None:
            # O painel pode ter fechado sozinho ao coletar o último item.
            print("Painel já estava fechado.")
            return True

        for attempt in range(3):
            if not should_continue():
                return False
            button = self.detector.find_close_button(panel)
            self.click(button, "left")

            deadline = time.monotonic() + self.close_timeout
            while time.monotonic() < deadline:
                time.sleep(self.search_interval)
                if self.detector.find() is None:
                    print("Painel de loot fechado.")
                    return True
                if not should_continue():
                    return False

            if attempt < 2:
                print("X não fechou o painel; tentando novamente.")

        # Não usar ESC: ele é o hotkey global de encerramento do bot.
        print("Não foi possível fechar o painel com o X; verifique a calibração.")
        return False
