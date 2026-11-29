"""Estruturas de dados usadas na detecção e coleta de loot."""

from __future__ import annotations

from dataclasses import dataclass

from modules.capture.capture import Point, Region


@dataclass(frozen=True)
class LootPanel:
    """Retângulo do painel em coordenadas globais da tela."""

    x: int
    y: int
    w: int
    h: int

    def region(self) -> Region:
        """Devolve (x, y, largura, altura) do objeto."""
        return (self.x, self.y, self.w, self.h)

    def contains(self, point: Point) -> bool:
        """Indica se o ponto está dentro do painel."""
        x, y = point
        return self.x <= x < self.x + self.w and self.y <= y < self.y + self.h


@dataclass(frozen=True)
class LootCell:
    """Uma posição da grade, numerada na ordem de reorganização."""

    index: int
    x: int
    y: int
    w: int
    h: int

    def region(self) -> Region:
        """Devolve (x, y, largura, altura) do objeto."""
        return (self.x, self.y, self.w, self.h)

    def center(self) -> Point:
        """Devolve o centro da célula."""
        return (self.x + self.w // 2, self.y + self.h // 2)


@dataclass(frozen=True)
class CollectResult:
    """Resultado de uma passada de coleta pelo painel de loot."""

    success: bool
    reason: str
    clicks: int = 0
    panel: LootPanel | None = None
