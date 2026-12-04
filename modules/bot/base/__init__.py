"""Contrato compartilhado pelos mixins do Bot."""

from modules.bot.base.events import BotEventsBase
from modules.bot.base.input import BotInputBase
from modules.bot.base.lifecycle import BotLifecycleBase
from modules.bot.base.state import BotStateBase
from modules.bot.base.modes import BotModesBase
from modules.bot.base.loot import BotLootBase


class BotBase(
    BotEventsBase, BotInputBase, BotLifecycleBase, BotStateBase, BotModesBase, BotLootBase
):
    """Contrato de atributos e métodos usado por todos os mixins."""


__all__ = ["BotBase"]
