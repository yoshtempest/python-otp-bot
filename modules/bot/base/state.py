"""Contrato da máquina de estados."""

from __future__ import annotations

from modules.bot.base.attrs import BotAttrs


class BotStateBase(BotAttrs):
        raise NotImplementedError



    def _build_all(self) -> None:

        """Cria todos os componentes usados pelo bot."""

        raise NotImplementedError



    #controle de entrada

    def toggle(self) -> None:

        """Liga ou pausa o bot (tecla F6)."""

        raise NotImplementedError



    def _pause(self) -> None:

        """Pausa o bot e avisa o usu├írio no log."""

        raise NotImplementedError
