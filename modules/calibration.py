"""Leitura, escrita e cálculo das medidas capturadas pela interface."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
CALIBRATION_FILE = ROOT / "calibration.json"

REGION_KEYS = (
    "GAME_VIEW_REGION",
    "PANEL_REGION",
    "PANEL_TEMPLATE_REGION",
    "CLOSE_BUTTON_REGION",
    "EMPTY_SLOT_REGION",
    "SECOND_SLOT_REGION",
    "LOG_REGION",
    "TARGET_BAR_REGION",
    "ENEMY_CLICK_POINT",
)

BOOL_KEYS = (
    "REQUIRE_BAR_CONFIRMATION",
    "HEALTH_BAR_CHECK_ENABLED",
    "DEATH_REQUIRE_BOTH",
)


def load_calibration(path: Path | None = None) -> dict[str, Any]:
    path = path or CALIBRATION_FILE
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError) as exc:
        print(f"calibration.json inválido ({exc}); usando padrões do config.py.")
        return {}


def save_calibration(data: dict[str, Any], path: Path | None = None) -> None:
    path = path or CALIBRATION_FILE
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def _region(data: dict[str, Any], key: str) -> tuple[int, int, int, int] | None:
    value = data.get(key)
    if not isinstance(value, (list, tuple)) or len(value) < 2:
        return None
    try:
        numbers = [int(v) for v in value[:4]]
    except (TypeError, ValueError):
        return None
    if key == "ENEMY_CLICK_POINT":
        return (numbers[0], numbers[1], 1, 1)
    if len(numbers) < 4:
        return None
    return (numbers[0], numbers[1], numbers[2], numbers[3])


def derive_overrides(data: dict[str, Any]) -> dict[str, Any]:
    """Converte as regiões capturadas em valores usados pelo config.py."""
    overrides: dict[str, Any] = {}

    for key in ("GAME_VIEW_REGION", "LOG_REGION"):
        region = _region(data, key)
        if region is not None:
            overrides[key] = region

    for key in BOOL_KEYS:
        if key in data:
            overrides[key] = bool(data[key])
    for key in ("LOOT_GRID_COLS", "LOOT_GRID_ROWS"):
        if key in data:
            try:
                overrides[key] = max(1, int(data[key]))
            except (TypeError, ValueError):
                pass

    panel = _region(data, "PANEL_REGION")
    if panel is not None:
        overrides["PANEL_SIZE_FROM_TEMPLATE"] = (panel[2], panel[3])
        overrides["PANEL_SIZE_FROM_OCR"] = (panel[2], panel[3])

        top = _region(data, "PANEL_TEMPLATE_REGION")
        if top is not None:
            # O detector soma este offset à posição encontrada do template.
            overrides["OCR_ANCHOR_OFFSET"] = (panel[0] - top[0], panel[1] - top[1])

        close = _region(data, "CLOSE_BUTTON_REGION")
        if close is not None:
            overrides["CLOSE_BUTTON_OFFSET"] = (close[0] - panel[0], close[1] - panel[1])
            overrides["CLOSE_BUTTON_SIZE"] = (close[2], close[3])

        slot = _region(data, "EMPTY_SLOT_REGION")
        if slot is not None:
            overrides["LOOT_GRID_OFFSET"] = (slot[0] - panel[0], slot[1] - panel[1])
            overrides["LOOT_CELL_SIZE"] = (slot[2], slot[3])

            slot2 = _region(data, "SECOND_SLOT_REGION")
            if slot2 is not None:
                gap_x = slot2[0] - (slot[0] + slot[2])
                gap_y = slot2[1] - (slot[1] + slot[3])
                overrides["LOOT_CELL_GAP"] = (
                    gap_x if gap_x > 0 else 2,
                    gap_y if gap_y > 0 else 2,
                )

    click_point = _region(data, "ENEMY_CLICK_POINT")
    bar = _region(data, "TARGET_BAR_REGION")
    if click_point is not None and bar is not None:
        overrides["TARGET_BAR_SEARCH_OFFSET"] = (
            bar[0] - click_point[0],
            bar[1] - click_point[1],
            bar[2],
            bar[3],
        )

    return overrides


def apply_to_config(module: Any, data: dict[str, Any] | None = None) -> None:
    """Sobrescreve as constantes do config.py com as medidas salvas."""
    data = load_calibration() if data is None else data
    for key, value in derive_overrides(data).items():
        setattr(module, key, value)
