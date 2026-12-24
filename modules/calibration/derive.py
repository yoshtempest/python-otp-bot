"""Deriva valores de config a partir das medidas salvas."""

from __future__ import annotations

from typing import Any

from modules.calibration.constants import (
    BOBBY_BOTTOM_KEYS,
    BOBBY_TOP_KEYS,
    BOOL_KEYS,
    LOOT_CLICK_KEYS,
)


def _point(value: object) -> tuple[int, int] | None:
    if not isinstance(value, (list, tuple)) or len(value) < 2:
        return None
    try:
        return int(value[0]), int(value[1])
    except (TypeError, ValueError):
        return None


def _region(data: dict[str, Any], key: str) -> tuple[int, int, int, int] | None:
    """Converte a tupla salva em regi├úo (x, y, largura, altura)."""
    value = data.get(key)
    if not isinstance(value, (list, tuple)) or len(value) < 2:
        return None
    try:
        numbers = [int(v) for v in value[:4]]
    except (TypeError, ValueError):
        return None
    # Pontos s├úo salvos como [x, y, 1, 1], mas s├│ o x e o y interessam.
    if key == "ENEMY_CLICK_POINT" or key in LOOT_CLICK_KEYS:
        return (numbers[0], numbers[1], 1, 1)
    if len(numbers) < 4:
        return None
    return (numbers[0], numbers[1], numbers[2], numbers[3])


def derive_overrides(data: dict[str, Any]) -> dict[str, Any]:
    """Converte as regi├Áes capturadas em valores usados pelo config.py."""
    overrides: dict[str, Any] = {}

    # Posi├º├Áes de elementos n├úo s├úo mais usadas como ├óncora: o painel, o X e
    # a grade s├úo encontrados por imagem. Duas regi├Áes continuam ├║teis como
    # *limite de clique*: a ├írea do mapa e o chat. Elas impedem que um clique
    # perdido v├í para a interface. Se a janela mudar de lugar, recalibre.
    game = _region(data, "GAME_VIEW_REGION")
    if game is not None:
        overrides["GAME_VIEW_REGION"] = game

    log = _region(data, "LOG_REGION")
    if log is not None:
        overrides["IGNORED_CLICK_REGIONS"] = [log]

    # BattleMenu: as duas imagens precisam ser do mesmo ret├óngulo. A ├írea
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

    # BobbyFischer: as tr├¬s superiores e as tr├¬s inferiores s├úo posi├º├Áes
    # absolutas medidas uma vez; o desafio e o bot├úo confirmar completam o set.
    def _region_value(value: object) -> tuple[int, int, int, int] | None:
        if not isinstance(value, (list, tuple)):
            return None
        if len(value) >= 4:
            x, y, w, h = value[:4]
            return int(x), int(y), int(w), int(h)
        if len(value) == 2:
            x, y = value
            return int(x), int(y), 1, 1
        return None

    bobby_tops = tuple(
        region for region in (_region_value(data.get(key)) for key in BOBBY_TOP_KEYS)
        if region is not None
    )
    if len(bobby_tops) == 3:
        overrides["BOBBY_TOP_REGIONS"] = bobby_tops
    bobby_bottoms = tuple(
        region for region in (_region_value(data.get(key)) for key in BOBBY_BOTTOM_KEYS)
        if region is not None
    )
    if len(bobby_bottoms) == 3:
        overrides["BOBBY_BOTTOM_REGIONS"] = bobby_bottoms
    bobby_challenge = _region_value(data.get("BOBBY_CHALLENGE_REGION"))
    if bobby_challenge is not None:
        overrides["BOBBY_CHALLENGE_REGION"] = bobby_challenge
    bobby_confirm = _point(data.get("BOBBY_CONFIRM_POINT"))
    if bobby_confirm is not None:
        overrides["BOBBY_CONFIRM_POINT"] = bobby_confirm

    za_warudo_point = _point(data.get("ZA_WARUDO_POINT"))
    if za_warudo_point is not None:
        overrides["ZA_WARUDO_POINT"] = za_warudo_point

    fulano_chat = _region(data, "FULANO_CHAT_REGION")
    if fulano_chat is not None:
        overrides["FULANO_CHAT_REGION"] = fulano_chat

    panel = _region(data, "PANEL_REGION")
    if panel is not None:
        overrides["PANEL_SIZE_FROM_TEMPLATE"] = (panel[2], panel[3])
        overrides["PANEL_SIZE_FROM_OCR"] = (panel[2], panel[3])

        top = _region(data, "PANEL_TEMPLATE_REGION")
        if top is not None:
            # O detector soma este offset ├á posi├º├úo encontrada do template.
            overrides["OCR_ANCHOR_OFFSET"] = (panel[0] - top[0], panel[1] - top[1])

        close = _region(data, "CLOSE_BUTTON_REGION")
        if close is not None:
            # S├│ o tamanho ├® est├ível; a posi├º├úo do X ├® achada pelo template.
            overrides["CLOSE_BUTTON_SIZE"] = (close[2], close[3])

        slot = _region(data, "EMPTY_SLOT_REGION")
        if slot is not None:
            # S├│ o tamanho ├® est├ível; a origem da grade ├® medida pelo template.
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


