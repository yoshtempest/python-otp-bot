"""Leitura, escrita e cálculo das medidas capturadas pela interface."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from modules.bobby.positions import (
    BOTTOM_KEYS as BOBBY_BOTTOM_KEYS,
    CHALLENGE_KEY as BOBBY_CHALLENGE_KEY,
    CONFIRM_KEY as BOBBY_CONFIRM_KEY,
    TOP_KEYS as BOBBY_TOP_KEYS,
    as_point,
    as_region,
)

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
    "LOOT_CLICK_1",
    "LOOT_CLICK_2",
    "LOOT_CLICK_3",
    "BATTLE_MENU_REGION",
    "BATTLE_MENU_WITH_ENEMY",
    "BATTLE_MENU_NO_ENEMY",
) + BOBBY_TOP_KEYS + BOBBY_BOTTOM_KEYS + (BOBBY_CHALLENGE_KEY,)

# Pontos fixos de clique no loot, na ordem em que o bot deve tentá-los.
LOOT_CLICK_KEYS = ("LOOT_CLICK_1", "LOOT_CLICK_2", "LOOT_CLICK_3")

BOOL_KEYS = (
    "REQUIRE_BAR_CONFIRMATION",
    "HEALTH_BAR_CHECK_ENABLED",
    "DEATH_REQUIRE_BOTH",
)


def load_calibration(path: Path | None = None) -> dict[str, Any]:
    """Lê calibration.json; devolve um dicionário vazio se não existir."""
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
    """Grava calibration.json com os valores da interface."""
    path = path or CALIBRATION_FILE
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def usable_crop(crop: Any) -> bool:
    """Recusa recortes vazios, uniformes ou quase brancos.

    Uma imagem assim casa com qualquer lugar da tela e normalmente é a
    própria janela da interface, não o painel do jogo.
    """
    import numpy as np

    if not getattr(crop, "size", 0):
        return False
    colors = len(np.unique(crop.reshape(-1, 3), axis=0))
    light_and_plain = colors < 12 and float(crop.mean()) > 180
    return float(crop.std()) >= 1.0 and not light_and_plain


def _region(data: dict[str, Any], key: str) -> tuple[int, int, int, int] | None:
    """Converte a tupla salva em região (x, y, largura, altura)."""
    value = data.get(key)
    if not isinstance(value, (list, tuple)) or len(value) < 2:
        return None
    try:
        numbers = [int(v) for v in value[:4]]
    except (TypeError, ValueError):
        return None
    # Pontos são salvos como [x, y, 1, 1], mas só o x e o y interessam.
    if key == "ENEMY_CLICK_POINT" or key in LOOT_CLICK_KEYS:
        return (numbers[0], numbers[1], 1, 1)
    if len(numbers) < 4:
        return None
    return (numbers[0], numbers[1], numbers[2], numbers[3])


def derive_overrides(data: dict[str, Any]) -> dict[str, Any]:
    """Converte as regiões capturadas em valores usados pelo config.py."""
    overrides: dict[str, Any] = {}

    # Posições de elementos não são mais usadas como âncora: o painel, o X e
    # a grade são encontrados por imagem. Duas regiões continuam úteis como
    # *limite de clique*: a área do mapa e o chat. Elas impedem que um clique
    # perdido vá para a interface. Se a janela mudar de lugar, recalibre.
    game = _region(data, "GAME_VIEW_REGION")
    if game is not None:
        overrides["GAME_VIEW_REGION"] = game

    log = _region(data, "LOG_REGION")
    if log is not None:
        overrides["IGNORED_CLICK_REGIONS"] = [log]

    # BattleMenu: as duas imagens precisam ser do mesmo retângulo. A área
    # escolhida no primeiro campo vale para as duas capturas.
    battle = _region(data, "BATTLE_MENU_REGION")
    if battle is None:
        battle = _region(data, "BATTLE_MENU_WITH_ENEMY")
    if battle is None:
        battle = _region(data, "BATTLE_MENU_NO_ENEMY")
    if battle is not None:
        overrides["BATTLE_MENU_REGION"] = battle

    # Locais de clique do loot: o bot tenta na ordem em que foram calibrados
    # e para no primeiro que abrir o painel.
    loot_points: list[tuple[int, int]] = []
    for key in LOOT_CLICK_KEYS:
        point = _region(data, key)
        if point is not None:
            loot_points.append((point[0], point[1]))
    if loot_points:
        overrides["LOOT_CLICK_POINTS"] = tuple(loot_points)

    for key in BOOL_KEYS:
        if key in data:
            overrides[key] = bool(data[key])
    for key in ("LOOT_GRID_COLS", "LOOT_GRID_ROWS"):
        if key in data:
            try:
                overrides[key] = max(1, int(data[key]))
            except (TypeError, ValueError):
                pass

    # BobbyFischer: as três superiores e as três inferiores são posições
    # absolutas medidas uma vez; o desafio e o botão confirmar completam o set.
    bobby_tops = tuple(
        region for region in (as_region(data.get(key)) for key in BOBBY_TOP_KEYS)
        if region is not None
    )
    if len(bobby_tops) == 3:
        overrides["BOBBY_TOP_REGIONS"] = bobby_tops
    bobby_bottoms = tuple(
        region for region in (as_region(data.get(key)) for key in BOBBY_BOTTOM_KEYS)
        if region is not None
    )
    if len(bobby_bottoms) == 3:
        overrides["BOBBY_BOTTOM_REGIONS"] = bobby_bottoms
    bobby_challenge = as_region(data.get(BOBBY_CHALLENGE_KEY))
    if bobby_challenge is not None:
        overrides["BOBBY_CHALLENGE_REGION"] = bobby_challenge
    bobby_confirm = as_point(data.get(BOBBY_CONFIRM_KEY))
    if bobby_confirm is not None:
        overrides["BOBBY_CONFIRM_POINT"] = bobby_confirm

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
            # Só o tamanho é estável; a posição do X é achada pelo template.
            overrides["CLOSE_BUTTON_SIZE"] = (close[2], close[3])

        slot = _region(data, "EMPTY_SLOT_REGION")
        if slot is not None:
            # Só o tamanho é estável; a origem da grade é medida pelo template.
            overrides["LOOT_CELL_SIZE"] = (slot[2], slot[3])

            slot2 = _region(data, "SECOND_SLOT_REGION")
            if slot2 is not None:
                gap_x = slot2[0] - (slot[0] + slot[2])
                gap_y = slot2[1] - (slot[1] + slot[3])
                overrides["LOOT_CELL_GAP"] = (
                    gap_x if gap_x > 0 else 2,
                    gap_y if gap_y > 0 else 2,
                )

    return overrides


def apply_to_config(module: Any, data: dict[str, Any] | None = None) -> None:
    """Sobrescreve as constantes do config.py com as medidas salvas."""
    data = load_calibration() if data is None else data
    for key, value in derive_overrides(data).items():
        setattr(module, key, value)
