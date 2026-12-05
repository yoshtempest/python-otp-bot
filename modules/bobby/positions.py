"""Posições do BobbyFischer: três pares de imagens, confirmar e desafio.

As medidas ficam em ``calibration.json`` (as mesmas chaves usadas pela
calibração Tk/React). O bot só lê os valores já aplicados no ``config.py``;
este módulo também é usado pelo assistente de terminal.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

Region = tuple[int, int, int, int]
Point = tuple[int, int]

TOP_KEYS = ("BOBBY_TOP_1", "BOBBY_TOP_2", "BOBBY_TOP_3")
BOTTOM_KEYS = ("BOBBY_BOTTOM_1", "BOBBY_BOTTOM_2", "BOBBY_BOTTOM_3")
CHALLENGE_KEY = "BOBBY_CHALLENGE_REGION"
CONFIRM_KEY = "BOBBY_CONFIRM_POINT"

REGION_KEYS = TOP_KEYS + BOTTOM_KEYS + (CHALLENGE_KEY,)
ALL_KEYS = REGION_KEYS + (CONFIRM_KEY,)

LABELS: dict[str, str] = {
    "BOBBY_TOP_1": "Bobby: imagem superior 1",
    "BOBBY_TOP_2": "Bobby: imagem superior 2",
    "BOBBY_TOP_3": "Bobby: imagem superior 3",
    "BOBBY_BOTTOM_1": "Bobby: imagem inferior 1",
    "BOBBY_BOTTOM_2": "Bobby: imagem inferior 2",
    "BOBBY_BOTTOM_3": "Bobby: imagem inferior 3",
    "BOBBY_CHALLENGE_REGION": "Bobby: área do desafio",
    "BOBBY_CONFIRM_POINT": "Bobby: botão confirmar",
}


def as_region(value: object) -> Region | None:
    """Converte uma medida salva em região; None se estiver incompleta."""
    if not isinstance(value, (list, tuple)) or len(value) < 4:
        return None
    try:
        x, y, width, height = (int(part) for part in value[:4])
    except (TypeError, ValueError):
        return None
    if width <= 0 or height <= 0:
        return None
    return (x, y, width, height)


def as_point(value: object) -> Point | None:
    """Converte uma medida salva em ponto absoluto (x, y)."""
    if not isinstance(value, (list, tuple)) or len(value) < 2:
        return None
    try:
        return (int(value[0]), int(value[1]))
    except (TypeError, ValueError):
        return None


@dataclass(frozen=True)
class BobbyPositions:
    """Medidas necessárias para resolver o captcha."""

    tops: tuple[Region, ...]
    bottoms: tuple[Region, ...]
    confirm: Point | None
    challenge: Region | None

    @property
    def ready(self) -> bool:
        """Todas as oito medidas existem e são válidas."""
        return (
            len(self.tops) == 3
            and len(self.bottoms) == 3
            and self.confirm is not None
            and self.challenge is not None
        )

    @property
    def missing(self) -> tuple[str, ...]:
        """Rótulos das medidas que ainda faltam."""
        missing: list[str] = []
        if len(self.tops) != 3:
            missing.append("3 imagens superiores")
        if len(self.bottoms) != 3:
            missing.append("3 imagens inferiores")
        if self.challenge is None:
            missing.append("área do desafio")
        if self.confirm is None:
            missing.append("botão confirmar")
        return tuple(missing)


def _regions(data: Mapping[str, Any], keys: tuple[str, ...]) -> tuple[Region, ...]:
    """Devolve só as regiões válidas, mantendo a ordem das chaves."""
    regions: list[Region] = []
    for key in keys:
        region = as_region(data.get(key))
        if region is not None:
            regions.append(region)
    return tuple(regions)


def from_calibration(data: Mapping[str, Any]) -> BobbyPositions:
    """Monta as posições a partir do dicionário do calibration.json."""
    return BobbyPositions(
        tops=_regions(data, TOP_KEYS),
        bottoms=_regions(data, BOTTOM_KEYS),
        confirm=as_point(data.get(CONFIRM_KEY)),
        challenge=as_region(data.get(CHALLENGE_KEY)),
    )


def from_config(module: Any) -> BobbyPositions:
    """Monta as posições a partir das constantes já aplicadas no config.py."""
    tops = tuple(
        region
        for region in (as_region(item) for item in getattr(module, "BOBBY_TOP_REGIONS", ()))
        if region is not None
    )
    bottoms = tuple(
        region
        for region in (
            as_region(item) for item in getattr(module, "BOBBY_BOTTOM_REGIONS", ())
        )
        if region is not None
    )
    return BobbyPositions(
        tops=tops,
        bottoms=bottoms,
        confirm=as_point(getattr(module, "BOBBY_CONFIRM_POINT", None)),
        challenge=as_region(getattr(module, "BOBBY_CHALLENGE_REGION", None)),
    )
