"""Contrato compartilhado pelos mixins do coletor de loot."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import numpy as np

from modules.capture.capture import Point, ScreenCapture
from modules.loot.detector import LootDetector
from modules.loot.models import CollectResult, LootCell, LootPanel


class LootCollectorBase:
    """Atributos e assinaturas usados por todas as partes do coletor."""

    capture: ScreenCapture
    detector: LootDetector
    click: Callable[[Point, str], None]

    empty_template: np.ndarray | None
    empty_threshold: float
    relative_min_gap: float
    relative_fraction: float
    edge_threshold: float
    variance_threshold: float

    refresh_delay: float
    max_clicks: int
    max_unchanged_attempts: int
    relocate_panel: bool

    close_timeout: float
    search_interval: float

    save_debug: bool
    debug_dir: Path

    # ------------------------------------------------------------- API pública
    def collect(
        self,
        panel: LootPanel,
        should_continue: Callable[[], bool],
    ) -> CollectResult:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def close_panel(
        self, panel: LootPanel, should_continue: Callable[[], bool]
    ) -> bool:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    # ------------------------------------------------------------ interno
    def _occupied_cells(
        self, screenshot: np.ndarray, cells: list[LootCell]
    ) -> list[LootCell]:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def _cell_score(self, screenshot: np.ndarray, cell: LootCell) -> float:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def _is_occupied(self, screenshot: np.ndarray, cell: LootCell) -> bool:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def _cell_image(self, screenshot: np.ndarray, cell: LootCell) -> np.ndarray:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def _save_debug(
        self,
        screenshot: np.ndarray,
        panel: LootPanel,
        cells: list[LootCell],
        occupied: list[LootCell],
        step: int,
    ) -> None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError
