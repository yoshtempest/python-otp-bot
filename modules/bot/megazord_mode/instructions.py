"""Textos do modo Megazord no console/interface."""

from __future__ import annotations

import config as cfg
from modules.bot.base import BotBase


class MegazordInstructionsMixin(BotBase):
    """Resumo do modo exibido ao iniciar o bot."""

    def _megazord_print_instructions(self) -> None:
        print("Mímico + O mais honrado + Gatuno.")
        print(
            f"O Gatuno roda {cfg.MEGAZORD_GATUNO_BURST_SECONDS:g}s quando a "
            f"gravação ficar {cfg.MEGAZORD_GATUNO_GAP_SECONDS:g}s sem "
            f"{'/'.join(key.upper() for key in cfg.MEGAZORD_WASD_KEYS)}."
        )
        print(f"Gravação: {self.mimic_recording or '(nenhuma)'}")
        print(f"Loop do Mímico: {'ligado' if self.mimic_loop else 'desligado'}")
        print("F6: iniciar/pausar | ESC: encerrar")
