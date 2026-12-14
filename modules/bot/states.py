"""Estados da máquina de loop do bot."""

from __future__ import annotations

from enum import Enum


class State(str, Enum):
    IDLE = "ocioso"
    COMBAT = "combate"
    OPEN_LOOT = "abrir loot"
    COLLECT = "coletar"
    CLOSE = "fechar painel"
    CAPTURE = "capture"
    HONRADO = "o mais honrado"
    GATUNO = "gatuno"
    BOBBY_FISCHER = "bobby fischer"
    MIMIC = "mímico"
    MEGAZORD = "megazord"
