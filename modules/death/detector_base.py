"""Contrato compartilhado pelos mixins de detecção de morte."""

from __future__ import annotations

import re
from pathlib import Path

from modules.tracker.tracker import MouseTracker
from modules.capture.capture import Point, Region, ScreenCapture


class DeathDetectorBase:
    """Atributos e assinaturas usados por todas as partes do detector."""

    capture: ScreenCapture
    tracker: MouseTracker

    ocr_enabled: bool
    ocr_language: str
    log_region: Region | None
    patterns: tuple[re.Pattern[str], ...]
    _ocr_broken: bool
    _ocr_reported: bool
    _cached_ocr: bool | None
    _last_ocr: float

    health_check_enabled: bool
    bar_search_offset: tuple[int, int, int, int]
    bar_color_ranges: tuple
    bar_min_pixels: int
    bar_template_path: Path | str | None
    bar_template_threshold: float
    bar_match_max_distance: float
    _bar_cache: tuple[float, bool | None, Point | None] | None
    _bar_template: object | None
    _bar_template_path: str | None

    require_armed: bool
    confirmations: int
    check_interval: float
    require_both: bool
    ocr_interval: float
    verbose: bool

    armed: bool
    _hits: int
    _last_check: float

    # ------------------------------------------------------------- API pública
    def arm(self) -> None:
        raise NotImplementedError

    def disarm(self) -> None:
        raise NotImplementedError

    def check(self) -> bool:
        raise NotImplementedError

    # -------------------------------------------------------------- pistas
    def loot_message_visible(self) -> bool | None:
        raise NotImplementedError

    def target_bar_visible(self) -> bool | None:
        raise NotImplementedError

    # ------------------------------------------------------ rastreamento
    def expected_bar_center(self) -> Point | None:
        raise NotImplementedError

    def bar_position(self) -> Point | None:
        raise NotImplementedError

    def bar_uses_image(self) -> bool:
        raise NotImplementedError

    # ------------------------------------------------------------ interno
    def _bar_from_template(self) -> Point | None:
        raise NotImplementedError

    def _observe_bar(self) -> tuple[bool | None, Point | None]:
        raise NotImplementedError

    def _reset_hits(self) -> None:
        raise NotImplementedError

    def _bar_region(self) -> tuple[int, int, int, int] | None:
        raise NotImplementedError
