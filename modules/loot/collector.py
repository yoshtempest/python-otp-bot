"""Coleta automática — composição fina das responsabilidades.

Cada parte mora em ``modules/loot/``: ocupação das células, repetição dos
cliques, fechamento do painel e imagens de diagnóstico. Aqui só há
configuração e montagem dos mixins.

Ícones de itens podem vir de diferentes lugares; por isso não tentamos
reconhecer cada item. Após cada clique direito a grade é reanalisada.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from modules.loot.closing import ClosingMixin
from modules.loot.collection import CollectionMixin
from modules.loot.collector_base import LootCollectorBase
from modules.loot.debug import DebugMixin
from modules.loot.detector import LootDetector
from modules.loot.models import CollectResult, LootPanel
from modules.loot.occupancy import OccupancyMixin
from modules.capture.capture import Point, ScreenCapture

__all__ = ["CollectResult", "LootCollector"]


class LootCollector(
    CollectionMixin,
    ClosingMixin,
    OccupancyMixin,
    DebugMixin,
    LootCollectorBase,
):
    """Esvazia o painel clicando na primeira célula ocupada."""

    def __init__(
        self,
        capture: ScreenCapture,
        detector: LootDetector,
        click: Callable[[Point, str], None],
        *,
        empty_template_path: Path | str | None = None,
        empty_threshold: float = 0.90,
        relative_min_gap: float = 0.05,
        relative_fraction: float = 0.35,
        edge_threshold: float = 0.06,
        variance_threshold: float = 90.0,
        refresh_delay: float = 0.30,
        max_clicks: int = 80,
        max_unchanged_attempts: int = 2,
        relocate_panel: bool = True,
        close_timeout: float = 3.0,
        search_interval: float = 0.15,
        save_debug: bool = False,
        debug_dir: Path | None = None,
    ) -> None:
        """Guarda detector e limites de clique da coleta."""
        self.capture = capture
        self.detector = detector
        self.click = click
        self.empty_template = (
            capture.load_template(empty_template_path) if empty_template_path else None
        )
        self.empty_threshold = empty_threshold
        self.relative_min_gap = relative_min_gap
        self.relative_fraction = relative_fraction
        self.edge_threshold = edge_threshold
        self.variance_threshold = variance_threshold
        self.refresh_delay = refresh_delay
        self.max_clicks = max_clicks
        self.max_unchanged_attempts = max_unchanged_attempts
        self.relocate_panel = relocate_panel
        self.close_timeout = close_timeout
        self.search_interval = search_interval
        self.save_debug = save_debug
        self.debug_dir = debug_dir or Path("debug")
