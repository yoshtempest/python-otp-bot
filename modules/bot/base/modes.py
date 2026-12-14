"""Contrato dos modos."""

from __future__ import annotations

from modules.bot.base.attrs import BotAttrs


class BotModesBase(BotAttrs):
    def _handle_capture(self) -> None:

        """Executa um passo do modo Capture."""

        raise NotImplementedError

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

    def _handle_megazord(self) -> None:

        """Executa um passo do modo Megazord."""

        raise NotImplementedError



    #fluxo do loot
