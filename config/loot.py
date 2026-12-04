"""Painel de loot, coleta e integração."""

from __future__ import annotations

from config.paths import ASSETS_DIR

# O bot procura as imagens na tela inteira (sem âncora fixa).
LOOT_PANEL_TEMPLATES = (str(ASSETS_DIR / "loot_panel_top.png"),)
CLOSE_BUTTON_TEMPLATE = str(ASSETS_DIR / "close_button.png")
EMPTY_SLOT_TEMPLATE = str(ASSETS_DIR / "empty_slot.png")
# Exemplo da barra de vida do alvo. Se não existir, usa o clique.
TARGET_BAR_TEMPLATE = str(ASSETS_DIR / "target_bar.png")
BAR_TEMPLATE_THRESHOLD = 0.80
BAR_MATCH_MAX_DISTANCE = 160
TEMPLATE_THRESHOLD = 0.82
PANEL_SIZE_TOLERANCE = 0.25   # margem em cima do tamanho calibrado
GENERIC_RELATIVE_MIN_GAP = 0.05
GENERIC_RELATIVE_FRACTION = 0.35

# Fallback por OCR (desligado por padrão).
USE_OCR_PANEL_ANCHOR = False
PANEL_REQUIRE_FRAME = True
OCR_ANCHOR_OFFSET = (-14, -30)   # deslocamento da palavra até o canto do painel
PANEL_SIZE_FROM_OCR = (360, 280)
PANEL_SIZE_FROM_TEMPLATE = (360, 280)
PANEL_MIN_SIZE = (60, 40)
PANEL_MAX_SIZE = (900, 700)
PANEL_MAX_HEIGHT = 400
PANEL_MAX_ASPECT = 2.0           # altura nunca passa de 2x a largura
PANEL_MIN_FRAME_SCORE = 4        # exige as 4 bordas, não só 3
# O X é usado para clicar, não para reconstruir o painel.
USE_CLOSE_TEMPLATE_AS_PANEL_ANCHOR = False
USE_CONTOUR_FALLBACK = False     # fallback evidente; ligue só se o template falhar

# Fechar pelo "X": deslocamento do canto superior esquerdo do painel.
CLOSE_BUTTON_OFFSET = (330, 12)
CLOSE_BUTTON_SIZE = (18, 18)
PANEL_OPEN_TIMEOUT = 6.0
PANEL_CLOSE_TIMEOUT = 3.0
PANEL_SEARCH_INTERVAL = 0.15

# Tentativas extras ao redor do cadáver.
LOOT_OPEN_RETRY_INTERVAL = 0.6
LOOT_OPEN_SEARCH_OFFSETS = ()
# Locais fixos onde o bot deve clicar com o botão direito para abrir o loot.
LOOT_CLICK_POINTS: tuple[tuple[int, int], ...] = ()
LOOT_CLICK_POINT_TIMEOUT = 1.5

# Grade de itens dentro do painel.
LOOT_GRID_COLS = 5
LOOT_GRID_ROWS = 4
LOOT_CELL_SIZE = (32, 32)
LOOT_CELL_GAP = (2, 2)
LOOT_GRID_OFFSET = (12, 42)

# Detecção de espaço ocupado no modo genérico.
EMPTY_SLOT_THRESHOLD = 0.90      # usado apenas no modo template
OCCUPIED_EDGE_THRESHOLD = 0.06   # fração de pixels de borda
OCCUPIED_VARIANCE_THRESHOLD = 90.0
LOOT_REFRESH_DELAY = 0.30       # espera após cada clique direito
MAX_LOOT_CLICKS = 80
MAX_UNCHANGED_ATTEMPTS = 2      # trava um slot que não responde ao clique
RELOCATE_PANEL_EACH_CLICK = True
SAVE_DEBUG_IMAGES = False

# Integração
RESTORE_MOUSE_AFTER_LOOT = True
RESET_AFTER_LOOT = True
RETRY_OPEN_LOOT = False
