"""Contrato compartilhado pelos mixins de detecção de morte."""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np

from modules.capture.capture import ColorRanges, Point, Region, ScreenCapture
from modules.tracker.tracker import MouseTracker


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

    battle_check_enabled: bool
    battle_menu_region: Region | None
    battle_with_template: Path | str | None
    battle_without_template: Path | str | None
    battle_diff_threshold: int
    battle_margin: float
    battle_present_fraction: float
    battle_absent_fraction: float
    _battle_cache: tuple[float, bool | None, str] | None
    _battle_sources_key: tuple[object, ...] | None
    _battle_with: np.ndarray | None
    _battle_without: np.ndarray | None
    _battle_mask: np.ndarray | None
    _battle_reference: float
    _battle_last_state: bool | None
    _seen_with_enemy: bool

    health_check_enabled: bool
    bar_search_offset: tuple[int, int, int, int]
    bar_color_ranges: ColorRanges
    bar_min_pixels: int
    bar_template_path: Path | str | None
    bar_template_threshold: float
    bar_match_max_distance: float
    _bar_cache: tuple[float, bool | None, Point | None] | None
    _bar_template: np.ndarray | None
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
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def disarm(self) -> None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def check(self) -> bool:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    # -------------------------------------------------------------- pistas
    def loot_message_visible(self) -> bool | None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def target_bar_visible(self) -> bool | None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def battle_menu_ready(self) -> bool:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def enemy_present(self) -> bool | None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def battle_menu_state(self) -> str:
        """Nome do exemplo atual: with_enemy, no_enemy ou indeterminado."""
        raise NotImplementedError

    def battle_menu_detail(self) -> str:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    # ------------------------------------------------------ rastreamento
    def expected_bar_center(self) -> Point | None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def bar_position(self) -> Point | None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def bar_uses_image(self) -> bool:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    # ------------------------------------------------------------ interno
    def _bar_from_template(self) -> Point | None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def _observe_bar(self) -> tuple[bool | None, Point | None]:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def _reset_hits(self) -> None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError

    def _bar_region(self) -> tuple[int, int, int, int] | None:
        """Contrato implementado por um mixin concreto; não é chamado diretamente."""
        raise NotImplementedError
