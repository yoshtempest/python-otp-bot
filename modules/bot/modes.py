"""Modos de operação do bot.

Um modo só descreve *capacidades* (usa mouse? faz loot?). A interface e o
próprio Bot consultam esta tabela, então adicionar um terceiro tipo no futuro
não exige mexer na lógica de cada estado.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class BotMode(str, Enum):
    """Tipos de bot disponíveis."""

    KEYBOARD_MOUSE = "keyboard_mouse"
    KEYBOARD_ONLY = "keyboard_only"


@dataclass(frozen=True)
class ModeConfig:
    """Capacidades e texto exibido na interface."""

    key: BotMode
    label: str
    description: str
    uses_mouse: bool
    uses_loot: bool


MODES: dict[BotMode, ModeConfig] = {
    BotMode.KEYBOARD_MOUSE: ModeConfig(
        key=BotMode.KEYBOARD_MOUSE,
        label="Teclado + mouse (atual)",
        description="U, I, O, P e coleta automática de loot com cliques.",
        uses_mouse=True,
        uses_loot=True,
    ),
    BotMode.KEYBOARD_ONLY: ModeConfig(
        key=BotMode.KEYBOARD_ONLY,
        label="Apenas teclado",
        description="Só U, I, O, P. Sem cliques, sem loot e sem leitura de tela.",
        uses_mouse=False,
        uses_loot=False,
    ),
}

DEFAULT_MODE = BotMode.KEYBOARD_MOUSE


def mode_config(mode: BotMode | str = DEFAULT_MODE) -> ModeConfig:
    """Resolve um modo, aceitando tanto o enum quanto o nome em texto."""
    if isinstance(mode, str):
        mode = BotMode(mode)
    return MODES[mode]


def available_modes() -> list[ModeConfig]:
    """Ordem de exibição na interface."""
    return list(MODES.values())
