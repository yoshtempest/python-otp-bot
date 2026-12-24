"""Leitura das teclas de ataque digitadas na interface.

As telas Tkinter e React compartilham esta regra para que ``u i o p``,
``u,i,o,p`` e ``u+i+o+p`` produzam a mesma lista, sem repetições.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable

import config as cfg

_SEPARADORES = re.compile(r"[\s,;+]+")


def split_keys(text: str) -> list[str]:
    """Transforma o texto digitado em uma lista de teclas, sem repetições."""
    keys: list[str] = []
    for parte in _SEPARADORES.split(text.strip()):
        if not parte:
            continue
        # Letras ficam minúsculas como no keyboard.send(); nomes como
        # "space", "enter" ou "f1" são mantidos como foram digitados.
        key = parte.lower() if len(parte) == 1 and parte.isalpha() else parte
        if key not in keys:
            keys.append(key)
    return keys


def normalize_keys(values: Iterable[str]) -> list[str]:
    """Aceita uma lista já dividida e devolve a mesma regra de normalização."""
    keys: list[str] = []
    for value in values:
        for key in split_keys(str(value)):
            if key not in keys:
                keys.append(key)
    return keys


def default_loop_interval() -> float:
    """Padrão do config, trazido para dentro dos limites do Apenas teclado."""
    return min(
        max(float(cfg.ATTACK_INTERVAL), float(cfg.KEYBOARD_ONLY_LOOP_INTERVAL_MIN)),
        float(cfg.KEYBOARD_ONLY_LOOP_INTERVAL_MAX),
    )


def parse_loop_interval(value: object) -> float:
    """Valida o tempo entre loops (segundos) do modo Apenas teclado."""
    low = float(cfg.KEYBOARD_ONLY_LOOP_INTERVAL_MIN)
    high = float(cfg.KEYBOARD_ONLY_LOOP_INTERVAL_MAX)
    try:
        seconds = float(str(value).strip().replace(",", "."))
    except ValueError:
        seconds = math.nan
    # A comparação também recusa NaN e infinito.
    if not low <= seconds <= high:
        raise ValueError(
            f"O tempo entre loops deve ser um número de {low:g} a {high:g} segundos."
        )
    return seconds
