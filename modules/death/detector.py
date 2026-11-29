"""Detecção da morte — composição fina das pistas.

Cada parte mora em ``modules/death/``: estado, OCR, barra de vida e decisão.
Aqui só há configuração e montagem dos mixins.
"""

from __future__ import annotations

import re

import pytesseract

from modules.capture.capture import ColorRanges, Region, ScreenCapture
from modules.death.bar import HealthBarMixin
from modules.death.battle_menu import BattleMenuMixin
from modules.death.decision import DecisionMixin
from modules.death.detector_base import DeathDetectorBase
from modules.death.ocr import LootMessageMixin
from modules.death.state import ArmingMixin
from modules.tracker.tracker import MouseTracker

__all__ = ["DeathDetector"]


class DeathDetector(
    ArmingMixin,
    DecisionMixin,
    LootMessageMixin,
    HealthBarMixin,
    BattleMenuMixin,
    DeathDetectorBase,
):
    """Usa o BattleMenu como regra principal e mantém as pistas antigas como fallback."""

    def __init__(
        self,
        capture: ScreenCapture,
        tracker: MouseTracker,
        *,
        ocr_enabled: bool = True,
        ocr_language: str = "eng",
        tesseract_cmd: str | None = None,
        log_region: Region | None = None,
        loot_patterns: tuple[str, ...] = (r"\bLoot\s+(?:of|de)\b",),
        battle_menu_enabled: bool = True,
        battle_menu_region: Region | None = None,
        battle_with_template: str | None = None,
        battle_without_template: str | None = None,
        battle_diff_threshold: int = 18,
        battle_margin: float = 0.05,
        battle_present_fraction: float = 0.25,
        battle_absent_fraction: float = 0.08,
        health_check_enabled: bool = True,
        bar_search_offset: tuple[int, int, int, int] = (-45, -65, 90, 55),
        bar_color_ranges: ColorRanges = (),
        bar_min_pixels: int = 25,
        bar_template: str | None = None,
        bar_template_threshold: float = 0.80,
        bar_match_max_distance: float = 160,
        require_armed: bool = True,
        confirmations: int = 2,
        check_interval: float = 0.15,
        require_both: bool = True,
        ocr_interval: float = 0.6,
        verbose: bool = False,
    ) -> None:
        """Guarda opções de OCR e da barra de vida."""
        self.capture = capture
        self.tracker = tracker
        self.ocr_enabled = ocr_enabled
        self.ocr_language = ocr_language
        self.log_region = log_region
        self.patterns = tuple(
            re.compile(pattern, re.IGNORECASE) for pattern in loot_patterns
        )
        self.battle_check_enabled = battle_menu_enabled
        self.battle_menu_region = battle_menu_region
        self.battle_with_template = battle_with_template
        self.battle_without_template = battle_without_template
        self.battle_diff_threshold = max(1, int(battle_diff_threshold))
        self.battle_margin = max(0.01, float(battle_margin))
        self.battle_present_fraction = max(0.01, float(battle_present_fraction))
        self.battle_absent_fraction = max(
            0.01, min(float(battle_absent_fraction), self.battle_present_fraction)
        )
        self._battle_cache = None
        self._battle_sources_key = None
        self._battle_with = None
        self._battle_without = None
        self._battle_mask = None
        self._battle_reference = 0.0
        self._battle_last_state = None
        self._seen_with_enemy = False
        self.health_check_enabled = health_check_enabled
        self.bar_search_offset = bar_search_offset
        self.bar_color_ranges = bar_color_ranges
        self.bar_min_pixels = bar_min_pixels
        self.bar_template_path = bar_template
        self.bar_template_threshold = bar_template_threshold
        self.bar_match_max_distance = bar_match_max_distance
        self._bar_cache = None
        self._bar_template = None
        self._bar_template_path = None
        self.require_armed = require_armed
        self.confirmations = max(1, confirmations)
        self.check_interval = check_interval
        self.require_both = require_both
        self.ocr_interval = ocr_interval
        self.verbose = verbose

        self._ocr_reported = False
        self.armed = not require_armed
        self._hits = 0
        self._last_check = 0.0
        self._cached_ocr: bool | None = None
        self._last_ocr = 0.0
        self._ocr_broken = False

        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
