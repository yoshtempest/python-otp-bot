"""Textos do modo Mímico no console/interface."""

from __future__ import annotations

from modules.bot.base import BotBase
from modules.mimic.storage import recording_path


class MimicInstructionsMixin(BotBase):
    """Resumo do modo exibido ao iniciar o bot."""

    def _mimic_print_instructions(self) -> None:
        action = "reproduzir" if str(self.mimic_action) == "play" else "gravar"
        print(f"Ação escolhida: {action}.")
        if str(self.mimic_action) == "play":
            name = self.mimic_recording or "(nenhuma)"
            print(f"Gravação: {name}")
            if self.mimic_recording:
                print(f"Arquivo: {recording_path(self.mimic_recording)}")
        else:
            print("Os eventos são salvos ao pausar com F6.")
        print("F6: iniciar/pausar | ESC: encerrar")
