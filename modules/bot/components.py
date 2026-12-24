"""Construção dos componentes usados pelo bot."""

from __future__ import annotations

import pyautogui

import config as cfg
from modules.bot.base import BotBase
from modules.bot.modes import BotMode
from modules.capture.capture import ScreenCapture
from modules.combat import CombatController
from modules.death.detector import DeathDetector
from modules.loot.collector import LootCollector
from modules.loot.detector import LootDetector
from modules.tracker.tracker import MouseTracker


class ComponentBuilderMixin(BotBase):
    """Monta captura, rastreador, detectores, combate e coletor."""

    def _configure_pyautogui(self) -> None:
        """Aplica pausa e fail-safe do PyAutoGUI a partir do config."""
        pyautogui.PAUSE = cfg.PYAUTOGUI_PAUSE
        pyautogui.FAILSAFE = cfg.PYAUTOGUI_FAILSAFE

    def _build_all(self) -> None:
        """Cria todos os componentes usados pelo bot."""
        self._configure_pyautogui()
        self.capture = ScreenCapture()
        self.tracker = self._build_tracker()
        self.tracker.on_enemy_selected = self._on_enemy_selected
        self.death = self._build_death_detector()
        self.detector = self._build_loot_detector()
        self.combat = self._build_combat_controller()
        self.collector = self._build_collector()

    def _build_tracker(self) -> MouseTracker:
        """Cria o rastreador de cliques do inimigo."""
        return MouseTracker(
            select_button=cfg.ENEMY_SELECT_BUTTON,
            game_region=cfg.GAME_VIEW_REGION,
            ignored_regions=tuple(cfg.IGNORED_CLICK_REGIONS),
            require_confirmation=cfg.REQUIRE_BAR_CONFIRMATION,
            confirm_timeout=cfg.SELECTION_CONFIRM_TIMEOUT,
            suppression_seconds=cfg.SELF_CLICK_SUPPRESSION,
        )

    def _build_death_detector(self) -> DeathDetector:
        """Cria o detector de morte (mensagem e barra)."""
        return DeathDetector(
            self.capture,
            self.tracker,
            ocr_enabled=cfg.OCR_ENABLED,
            ocr_language=cfg.OCR_LANGUAGE,
            tesseract_cmd=cfg.TESSERACT_CMD,
            log_region=cfg.LOG_REGION,
            loot_patterns=cfg.LOOT_TEXT_PATTERNS,
            battle_menu_enabled=cfg.BATTLE_MENU_CHECK_ENABLED,
            battle_menu_region=cfg.BATTLE_MENU_REGION,
            battle_with_template=cfg.BATTLE_MENU_WITH_ENEMY_TEMPLATE,
            battle_without_template=cfg.BATTLE_MENU_NO_ENEMY_TEMPLATE,
            battle_diff_threshold=cfg.BATTLE_MENU_DIFF_THRESHOLD,
            battle_margin=cfg.BATTLE_MENU_MARGIN,
            battle_present_fraction=cfg.BATTLE_MENU_PRESENT_FRACTION,
            battle_absent_fraction=cfg.BATTLE_MENU_ABSENT_FRACTION,
            health_check_enabled=cfg.HEALTH_BAR_CHECK_ENABLED,
            bar_search_offset=cfg.TARGET_BAR_SEARCH_OFFSET,
            bar_color_ranges=cfg.TARGET_BAR_COLOR_RANGES,
            bar_min_pixels=cfg.TARGET_BAR_MIN_PIXELS,
            bar_template=cfg.TARGET_BAR_TEMPLATE,
            bar_template_threshold=cfg.BAR_TEMPLATE_THRESHOLD,
            bar_match_max_distance=cfg.BAR_MATCH_MAX_DISTANCE,
            require_armed=cfg.DEATH_REQUIRE_ARMED,
            confirmations=cfg.DEATH_CONFIRMATIONS,
            check_interval=cfg.DEATH_CHECK_INTERVAL,
            require_both=cfg.DEATH_REQUIRE_BOTH,
            ocr_interval=cfg.OCR_INTERVAL,
            verbose=cfg.VERBOSE_DEATH,
        )

    def _build_loot_detector(self) -> LootDetector:
        """Cria o detector do painel de loot."""
        return LootDetector(
            self.capture,
            panel_templates=cfg.LOOT_PANEL_TEMPLATES,
            close_template=cfg.CLOSE_BUTTON_TEMPLATE,
            empty_template=cfg.EMPTY_SLOT_TEMPLATE,
            template_threshold=cfg.TEMPLATE_THRESHOLD,
            ocr_language=cfg.OCR_LANGUAGE,
            ocr_anchor_offset=cfg.OCR_ANCHOR_OFFSET,
            panel_size_from_ocr=cfg.PANEL_SIZE_FROM_OCR,
            panel_size_from_template=cfg.PANEL_SIZE_FROM_TEMPLATE,
            panel_size_tolerance=cfg.PANEL_SIZE_TOLERANCE,
            panel_min_size=cfg.PANEL_MIN_SIZE,
            panel_max_size=cfg.PANEL_MAX_SIZE,
            panel_max_height=cfg.PANEL_MAX_HEIGHT,
            panel_max_aspect=cfg.PANEL_MAX_ASPECT,
            panel_min_frame_score=cfg.PANEL_MIN_FRAME_SCORE,
            use_close_panel_anchor=cfg.USE_CLOSE_TEMPLATE_AS_PANEL_ANCHOR,
            close_offset=cfg.CLOSE_BUTTON_OFFSET,
            close_size=cfg.CLOSE_BUTTON_SIZE,
            grid_cols=cfg.LOOT_GRID_COLS,
            grid_rows=cfg.LOOT_GRID_ROWS,
            cell_size=cfg.LOOT_CELL_SIZE,
            cell_gap=cfg.LOOT_CELL_GAP,
            grid_offset=cfg.LOOT_GRID_OFFSET,
            use_contour_fallback=cfg.USE_CONTOUR_FALLBACK,
            tesseract_cmd=cfg.TESSERACT_CMD,
            log_region=cfg.LOG_REGION,
            use_ocr_anchor=cfg.USE_OCR_PANEL_ANCHOR,
            panel_require_frame=cfg.PANEL_REQUIRE_FRAME,
        )

    def _build_combat_controller(self) -> CombatController:
        """Cria o agendador com as teclas escolhidas na GUI (ou no config)."""
        keys = tuple(self.attack_keys) or tuple(cfg.ATTACK_KEYS)
        # ``press_once`` já bloqueia até enviar todas as teclas; aqui o intervalo
        # é só a pausa depois do lote (padrão: 1s em ATTACK_INTERVAL).
        interval = cfg.ATTACK_INTERVAL
        gap_range = None
        if self.mode_config.key is BotMode.KEYBOARD_ONLY:
            interval = self.loop_interval
            gap_range = (cfg.KEYBOARD_ONLY_KEY_GAP_MIN, cfg.KEYBOARD_ONLY_KEY_GAP_MAX)
        return CombatController(
            keys,
            interval,
            cfg.KEY_HOLD_SECONDS,
            verbose=cfg.VERBOSE_COMBAT,
            sequential=cfg.ATTACK_SEQUENTIAL,
            gap_seconds=cfg.KEY_GAP_SECONDS,
            window_title=cfg.GAME_WINDOW_TITLE,
            escape_before_attack=cfg.ESCAPE_BEFORE_ATTACK,
            escape_callback=self.press_escape_safely,
            keys_callback=self.resolve_attack_keys,
            gap_range=gap_range,
            is_active=self._is_active,
            is_blocked=lambda: self._mode_gate_blocked(self._get_thread_mode()),
        )

    def _build_collector(self) -> LootCollector:
        """Cria o coletor de itens do painel."""
        return LootCollector(
            self.capture,
            self.detector,
            click=self.click,
            empty_template_path=cfg.EMPTY_SLOT_TEMPLATE,
            empty_threshold=cfg.EMPTY_SLOT_THRESHOLD,
            relative_min_gap=cfg.GENERIC_RELATIVE_MIN_GAP,
            relative_fraction=cfg.GENERIC_RELATIVE_FRACTION,
            edge_threshold=cfg.OCCUPIED_EDGE_THRESHOLD,
            variance_threshold=cfg.OCCUPIED_VARIANCE_THRESHOLD,
            refresh_delay=cfg.LOOT_REFRESH_DELAY,
            max_clicks=cfg.MAX_LOOT_CLICKS,
            max_unchanged_attempts=cfg.MAX_UNCHANGED_ATTEMPTS,
            relocate_panel=cfg.RELOCATE_PANEL_EACH_CLICK,
            close_timeout=cfg.PANEL_CLOSE_TIMEOUT,
            search_interval=cfg.PANEL_SEARCH_INTERVAL,
            save_debug=cfg.SAVE_DEBUG_IMAGES,
            debug_dir=cfg.DEBUG_DIR,
        )
