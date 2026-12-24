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



    #fluxo do loot
