"""Lista de campos medidos pela interface e textos das opções.

Um campo é um dicionário com ``key`` (nome no calibration.json), ``label``
(texto na janela), ``mode`` (região ou ponto) e, opcionalmente, ``template``
(nome do PNG salvo em assets/).
"""

from __future__ import annotations

from modules.bobby.positions import (
    BOTTOM_KEYS as BOBBY_BOTTOM_KEYS,
)
from modules.bobby.positions import (
    CHALLENGE_KEY as BOBBY_CHALLENGE_KEY,
)
from modules.bobby.positions import (
    CONFIRM_KEY as BOBBY_CONFIRM_KEY,
)
from modules.bobby.positions import (
    LABELS as BOBBY_LABELS,
)
from modules.bobby.positions import (
    TOP_KEYS as BOBBY_TOP_KEYS,
)

Field = dict[str, str]

# Campos do BobbyFischer usam as mesmas chaves do calibration.json. As seis
# imagens são regiões (posição + tamanho); o confirmar é um ponto.
BOBBY_FIELDS: tuple[Field, ...] = tuple(
    {"key": key, "label": BOBBY_LABELS[key], "mode": "region"}
    for key in BOBBY_TOP_KEYS + BOBBY_BOTTOM_KEYS + (BOBBY_CHALLENGE_KEY,)
) + (
    {"key": BOBBY_CONFIRM_KEY, "label": BOBBY_LABELS[BOBBY_CONFIRM_KEY], "mode": "point"},
)

# Campos do Za warudo: ponto absoluto onde o ciclo clica com o botão esquerdo.
ZA_WARUDO_FIELDS: tuple[Field, ...] = (
    {
        "key": "ZA_WARUDO_POINT",
        "label": "Za warudo: ponto do clique",
        "mode": "point",
    },
)

# Campo do Fulano: qualquer texto novo nesta área dispara o aviso.
FULANO_FIELDS: tuple[Field, ...] = (
    {
        "key": "FULANO_CHAT_REGION",
        "label": "Fulano: chat com jogadores",
        "mode": "region",
    },
)

# Campos do Hunter: exemplos de escada/corda procurados no mapa.
HUNTER_FIELDS: tuple[Field, ...] = (
    {
        "key": "HUNTER_LADDER_REGION",
        "label": "Hunter: escada",
        "mode": "region",
        "template": "hunter_ladder.png",
    },
    {
        "key": "HUNTER_ROPE_REGION",
        "label": "Hunter: corda",
        "mode": "region",
        "template": "hunter_rope.png",
    },
)

FIELDS: tuple[Field, ...] = (
    {"key": "GAME_VIEW_REGION", "label": "Área do jogo (mapa)", "mode": "region"},
    {"key": "PANEL_REGION", "label": "Painel de loot inteiro", "mode": "region"},
    {"key": "PANEL_TEMPLATE_REGION", "label": "Topo/borda do painel", "mode": "region", "template": "loot_panel_top.png"},
    {"key": "CLOSE_BUTTON_REGION", "label": "Botão X", "mode": "region", "template": "close_button.png"},
    {"key": "EMPTY_SLOT_REGION", "label": "1ª célula vazia", "mode": "region", "template": "empty_slot.png"},
    {"key": "SECOND_SLOT_REGION", "label": "2ª célula (espaçamento)", "mode": "region"},
    {"key": "ENEMY_CLICK_POINT", "label": "Ponto do clique no inimigo", "mode": "point"},
    {"key": "LOOT_CLICK_1", "label": "1º local de clique no loot", "mode": "point"},
    {"key": "LOOT_CLICK_2", "label": "2º local de clique no loot", "mode": "point"},
    {"key": "LOOT_CLICK_3", "label": "3º local de clique no loot", "mode": "point"},
    {"key": "BATTLE_MENU_REGION", "label": "BattleMenu (área fixa)", "mode": "region"},
    {"key": "BATTLE_MENU_WITH_ENEMY", "label": "BattleMenu com inimigo", "mode": "region", "template": "battle_menu_with_enemy.png", "use_region": "BATTLE_MENU_REGION"},
    {"key": "BATTLE_MENU_NO_ENEMY", "label": "BattleMenu sem inimigo", "mode": "region", "template": "battle_menu_no_enemy.png", "use_region": "BATTLE_MENU_REGION"},
    {"key": "TARGET_BAR_REGION", "label": "Barra de vida do alvo", "mode": "region", "template": "target_bar.png"},
    {"key": "LOG_REGION", "label": "Chat / log", "mode": "region"},
) + BOBBY_FIELDS + ZA_WARUDO_FIELDS + FULANO_FIELDS + HUNTER_FIELDS

# Texto explicativo de cada caixa de seleção (BOOL_KEYS em modules/calibration.py).
OPTION_LABELS: dict[str, str] = {
    "REQUIRE_BAR_CONFIRMATION": "Exigir barra para confirmar inimigo",
    "HEALTH_BAR_CHECK_ENABLED": "Usar barra de vida (reserva sem BattleMenu)",
    "DEATH_REQUIRE_BOTH": "Exigir OCR + barra (reserva sem BattleMenu)",
}

# Exemplos indispensáveis para o bot; a barra do alvo é opcional.
REQUIRED_TEMPLATES: tuple[str, ...] = (
    "PANEL_TEMPLATE_REGION",
    "CLOSE_BUTTON_REGION",
    "EMPTY_SLOT_REGION",
    "BATTLE_MENU_WITH_ENEMY",
    "BATTLE_MENU_NO_ENEMY",
)
