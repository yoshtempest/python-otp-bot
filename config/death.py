"""Rastreamento do inimigo, BattleMenu e morte."""

from __future__ import annotations

from config.paths import ASSETS_DIR

# Botão usado por você para selecionar/atacar o inimigo ("left" ou "right").
ENEMY_SELECT_BUTTON = "left"
# Botão usado para abrir o cadáver.
LOOT_OPEN_BUTTON = "right"

# Restrinja a seleção à área do jogo, por exemplo (300, 100, 1024, 768).
# None aceita cliques em qualquer lugar da tela.
GAME_VIEW_REGION = None

# Regiões da interface que nunca devem ser interpretadas como inimigo.
# Exemplo: [(0, 700, 400, 200), (1100, 0, 220, 1080)]
IGNORED_CLICK_REGIONS: list[tuple[int, int, int, int]] = []

# Cliques sintéticos são descartados apenas se ocorrerem nestas coordenadas.
SELF_CLICK_SUPPRESSION = 0.25

# A posição só é promovida a "última posição conhecida" quando o alvo aparece.
REQUIRE_BAR_CONFIRMATION = True
SELECTION_CONFIRM_TIMEOUT = 2.0

# Detecção da barra de vida: faixa HSV (OpenCV, H 0-179) e área mínima.
HEALTH_BAR_CHECK_ENABLED = True
TARGET_BAR_SEARCH_OFFSET = (-45, -65, 90, 55)  # (dx, dy, largura, altura)
TARGET_BAR_COLOR_RANGES = (
    ((0, 110, 90), (10, 255, 255)),     # vermelho
    ((35, 110, 90), (85, 255, 255)),    # verde
)
TARGET_BAR_MIN_PIXELS = 25

# A barra se move com o inimigo: usamos ela para corrigir a última posição.
TRACK_BAR_MOVEMENT = True    # funciona mesmo com HEALTH_BAR_CHECK_ENABLED = False
BAR_MOVE_MIN_DELTA = 3       # ignora ruído menor que isso (px)
BAR_MOVE_MAX_DELTA = 120     # ignora saltos grandes (provavelmente outra barra)

# BattleMenu: duas imagens do MESMO retângulo (com e sem inimigo).
BATTLE_MENU_CHECK_ENABLED = True
BATTLE_MENU_REGION: tuple[int, int, int, int] | None = None
BATTLE_MENU_WITH_ENEMY_TEMPLATE = str(ASSETS_DIR / "battle_menu_with_enemy.png")
BATTLE_MENU_NO_ENEMY_TEMPLATE = str(ASSETS_DIR / "battle_menu_no_enemy.png")
BATTLE_MENU_DIFF_THRESHOLD = 18  # diferença mínima entre as duas imagens
BATTLE_MENU_MARGIN = 0.05
BATTLE_MENU_PRESENT_FRACTION = 0.25
BATTLE_MENU_ABSENT_FRACTION = 0.08

# OCR da mensagem de morte ("Loot of ..."). None usa o caminho do sistema.
TESSERACT_CMD = None
OCR_LANGUAGE = "eng"
OCR_ENABLED = True
OCR_INTERVAL = 0.6          # segundos entre execuções do OCR
LOG_REGION = None  # area do chat/log; None = tela inteira (mais lento)
LOOT_TEXT_PATTERNS = (
    r"\bLoot\s+(?:of|de)\b",
    r"\bloot\s+of\b",
)

# Um único "Loot of" antigo no chat não pode disparar a coleta duas vezes.
DEATH_REQUIRE_ARMED = True
DEATH_CONFIRMATIONS = 2       # checagens consecutivas necessárias
DEATH_CHECK_INTERVAL = 0.15
DEATH_REQUIRE_BOTH = True     # OCR + ausência da barra
