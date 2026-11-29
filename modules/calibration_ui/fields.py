"""Lista de campos medidos pela interface e textos das opções.

Um campo é um dicionário com ``key`` (nome no calibration.json), ``label``
(texto na janela), ``mode`` (região ou ponto) e, opcionalmente, ``template``
(nome do PNG salvo em assets/).
"""

from __future__ import annotations

Field = dict[str, str]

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
    {"key": "TARGET_BAR_REGION", "label": "Barra de vida do alvo", "mode": "region", "template": "target_bar.png"},
    {"key": "LOG_REGION", "label": "Chat / log", "mode": "region"},
)

# Texto explicativo de cada caixa de seleção (BOOL_KEYS em modules/calibration.py).
OPTION_LABELS: dict[str, str] = {
    "REQUIRE_BAR_CONFIRMATION": "Exigir barra para confirmar inimigo",
    "HEALTH_BAR_CHECK_ENABLED": "Usar barra de vida na detecção de morte",
    "DEATH_REQUIRE_BOTH": "Exigir OCR + barra para detectar morte",
}

# Exemplos indispensáveis para o bot; a barra do alvo é opcional.
REQUIRED_TEMPLATES: tuple[str, ...] = (
    "PANEL_TEMPLATE_REGION",
    "CLOSE_BUTTON_REGION",
    "EMPTY_SLOT_REGION",
)
