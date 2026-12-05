"""Constantes e chaves da calibração."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CALIBRATION_FILE = ROOT / "calibration.json"

# Ordem importa: clique 1 marca a borda do loot e clique 3 marca o primeiro item.
LOOT_CLICK_KEYS = ("LOOT_CLICK_TOP_LEFT", "LOOT_CLICK_TOP_RIGHT", "LOOT_CLICK_FIRST_ITEM")
BOBBY_TOP_KEYS = ("BOBBY_TOP_1", "BOBBY_TOP_2", "BOBBY_TOP_3")
BOBBY_BOTTOM_KEYS = ("BOBBY_BOTTOM_1", "BOBBY_BOTTOM_2", "BOBBY_BOTTOM_3")
# Nunca dependa de templates em assets/ como padrão: isso vaza imagem antiga e
# faz a seleção parecer "torta"/desalinhada em outra máquina.
REQUIRED_TEMPLATES = {
    "LOOT_PANEL_TOP",
    "CLOSE_BUTTON",
    "EMPTY_SLOT",
    "BATTLE_MENU_WITH_ENEMY",
    "BATTLE_MENU_NO_ENEMY",
}
BOOL_KEYS = (
    "PANEL_REQUIRE_FRAME",
    "USE_CLOSE_TEMPLATE_AS_PANEL_ANCHOR",
    "USE_CONTOUR_FALLBACK",
    "REQUIRE_BAR_CONFIRMATION",
    "HEALTH_BAR_CHECK_ENABLED",
    "TRACK_BAR_MOVEMENT",
    "BATTLE_MENU_CHECK_ENABLED",
    "OCR_ENABLED",
    "DEATH_REQUIRE_BOTH",
    "PYAUTOGUI_FAILSAFE",
    "SAVE_DEBUG_IMAGES",
    "RESET_AFTER_LOOT",
    "RETRY_OPEN_LOOT",
    "RELOCATE_PANEL_EACH_CLICK",
    "USE_OCR_PANEL_ANCHOR",
)
