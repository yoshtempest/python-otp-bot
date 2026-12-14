"""Contrato da máquina de estados."""

from __future__ import annotations

from modules.bot.base.attrs import BotAttrs


class BotStateBase(BotAttrs):
    def _step(self) -> None:

        """Executa o tratador correspondente ao estado atual."""

        raise NotImplementedError

    def _handle_combat(self) -> None:

        """Envia as teclas de ataque e verifica se o alvo morreu."""

        raise NotImplementedError

    def _handle_idle(self) -> None:

        """Não faz nada: os modos auxiliares rodam em threads próprias."""

        raise NotImplementedError

    def resolve_attack_keys(self) -> tuple[str, ...]:

        """Teclas v├ílidas agora, consultadas a cada disparo do combate."""

        raise NotImplementedError

    def _track_enemy_movement(self, bar_visible: bool | None) -> None:

        """Corrige a posi├º├úo do alvo pelo movimento da barra."""

        raise NotImplementedError

    def _handle_open_loot(self) -> None:

        """Abre o cad├íver e procura o painel de loot."""

        raise NotImplementedError

    def _handle_collect(self) -> None:

        """Coleta um item por vez enquanto o painel estiver aberto."""

        raise NotImplementedError

    def _handle_close(self) -> None:

        """Fecha o painel e avisa que a coleta terminou."""

        raise NotImplementedError
