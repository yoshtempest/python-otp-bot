"""Contrato dos modos."""

from __future__ import annotations

from modules.bot.base.attrs import BotAttrs


class BotModesBase(BotAttrs):


    def click(self, point: Point, button: str) -> None:

        """Envia um clique sint├®tico, se o modo permitir."""

        raise NotImplementedError



    def _click_pynput(self, point: Point, button: str) -> None:

        """Envia o clique usando o backend pynput."""

        raise NotImplementedError



    def move_pointer(self, point: Point) -> None:

        """Move o cursor para um ponto em pixels reais, sem clicar."""
