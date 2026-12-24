"""Contrato dos modos."""

from __future__ import annotations

from modules.bot.base.attrs import BotAttrs


class BotModesBase(BotAttrs):
    def _handle_honrado(self) -> None:

        """Executa um passo do modo O mais honrado."""

        raise NotImplementedError

    def _handle_gatuno(self) -> None:

        """Executa um passo do modo Gatuno."""

        raise NotImplementedError

    def _gatuno_tick(self) -> None:

        """Executa um passo do Gatuno (tamb├®m usado pelo BobbyFischer)."""

        raise NotImplementedError

    def _handle_bobby(self) -> None:

        """Executa um passo do modo BobbyFischer."""

        raise NotImplementedError

    def _handle_mimic(self) -> None:

        """Executa um passo do modo Mímico."""

        raise NotImplementedError

    def _handle_crazy(self) -> None:

        """Executa um passo do modo Crazy."""

        raise NotImplementedError

    def _handle_megazord(self) -> None:

        """Executa um passo do modo Megazord."""

        raise NotImplementedError

    def _za_warudo_tick(self) -> None:

        """Executa um passo do modo Za warudo."""

        raise NotImplementedError

    def _za_warudo_schedule_next(self) -> None:

        """Agenda o próximo ciclo aleatório do Za warudo."""

        raise NotImplementedError

    def _za_warudo_print_instructions(self) -> None:

        """Mostra as instruções do Za warudo no console."""

        raise NotImplementedError



    def _gatuno_copy_screenshot_to_clipboard(self) -> bool:
        """Copia um print da tela para a área de transferência."""
        raise NotImplementedError

    def _fulano_reset(self) -> None:
        """Esquece as leituras anteriores do Fulano."""
        raise NotImplementedError

    def _fulano_tick(self) -> None:
        """Executa um passo do modo Fulano."""
        raise NotImplementedError

    def _fulano_print_instructions(self) -> None:
        """Mostra as instruções do Fulano no console."""
        raise NotImplementedError

    def _hunter_reset(self) -> None:
        """Recomeça os relógios do Hunter."""
        raise NotImplementedError

    def _hunter_tick(self) -> None:
        """Executa um passo do modo Hunter x Hunter."""
        raise NotImplementedError

    def _hunter_print_instructions(self) -> None:
        """Mostra as instruções do Hunter no console."""
        raise NotImplementedError

    def _bobby_captcha_visible_now(self) -> bool:
        """Informa se o captcha do BobbyFischer está visível neste instante."""
        raise NotImplementedError

    def _mimic_print_instructions(self) -> None:
        """Mostra as instruções do modo Mímico no console."""
        raise NotImplementedError

    def _mimic_stop(self) -> None:
        """Encerra gravação/reprodução e libera recursos do modo Mímico."""
        raise NotImplementedError

    def _crazy_stop(self) -> None:
        """Encerra a reprodução e libera recursos do modo Crazy."""
        raise NotImplementedError

    def _megazord_print_instructions(self) -> None:
        """Mostra as instruções do modo Megazord no console."""
        raise NotImplementedError

    def _megazord_start_workers(self) -> None:
        """Sobe as threads auxiliares do Megazord."""
        raise NotImplementedError

    def _megazord_stop_workers(self) -> None:
        """Encerra as threads auxiliares do Megazord."""
        raise NotImplementedError

    def _megazord_on_event(self, event: dict[str, object]) -> None:
        """Recebe eventos da reprodução do Mímico no Megazord."""
        raise NotImplementedError

    def _megazord_stop(self) -> None:
        """Encerra o Mímico e todas as threads auxiliares do Megazord."""
        raise NotImplementedError

    #fluxo do loot
