"""Configuração central do bot.

Todas as coordenadas são em pixels reais da tela, no formato
(x, y, largura, altura), no mesmo espaço usado pela captura e pelo pynput.
Ajuste os valores depois de capturar uma imagem do seu cliente com
``python interface.py`` ou ``python calibrate.py``.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS_DIR = ROOT / "assets"
DEBUG_DIR = ROOT / "debug"

# ---------------------------------------------------------------------------
# Etapa 1 — combate e controle global
# ---------------------------------------------------------------------------

ATTACK_KEYS = ("u", "i", "o", "p")
# Quando o BattleMenu estiver igual a battle_menu_no_enemy.png, só estas teclas
# são usadas (dentro das teclas permitidas pela interface).
ATTACK_KEYS_NO_ENEMY = ("o", "u")
# Modo Capture: teclado em intervalo fixo e mouse percorrendo pontos marcados.
CAPTURE_KEY = "z"
CAPTURE_KEY_INTERVAL = 5.0   # Z não entra na pausa de 1s (pode tocar sempre)
CAPTURE_EXTRA_KEYS = ("u", "i", "o")
# Pausa depois de pressionar TODAS as teclas extras do ciclo.
CAPTURE_EXTRA_KEYS_INTERVAL = 1.0
CAPTURE_POINTS_MAX = 16
CAPTURE_POINTS_FILE = ROOT / "capture_points.json"
CAPTURE_MOUSE_CLICK_BUTTON = "left"
CAPTURE_MOUSE_HOLD_SECONDS = 0.05
CAPTURE_AFTER_MOVE_DELAY = 0.05
CAPTURE_AFTER_KEY_DELAY = 0.05
CAPTURE_AFTER_CLICK_DELAY = 0.05
# Modo "O mais honrado": igual ao Capture, mas com tempos e coordenadas
# irregulares. Todos os intervalos recebem ±50ms; cada clique pode cair até
# 10px para qualquer lado em relação ao ponto salvo.
HONRADO_KEY = "z"
HONRADO_KEY_INTERVAL = 5.0       # base entre teclas Z
HONRADO_POINT_INTERVAL = 0.2     # base entre pontos visitados
HONRADO_JITTER_SECONDS = 0.05    # ±50ms em qualquer intervalo
HONRADO_POSITION_JITTER_PX = 10  # ±10px em x e em y, de forma independente
HONRADO_MOUSE_HOLD_SECONDS = 0.05
HONRADO_AFTER_MOVE_DELAY = 0.05
HONRADO_AFTER_KEY_DELAY = 0.05
HONRADO_AFTER_CLICK_DELAY = 0.05

# Modo Gatuno: somente teclado.
# A cada 0,5-1s aperta Ctrl+S ou Ctrl+A; logo depois (0-50ms) aperta E e
# repete E mais 4 vezes, com 0-100ms entre cada repetição.
GATUNO_INTERVAL_MIN = 0.5        # intervalo mínimo entre combos (segundos)
GATUNO_INTERVAL_MAX = 1.0        # intervalo máximo entre combos (segundos)
GATUNO_CTRL_KEYS = ("ctrl+s", "ctrl+a")
GATUNO_FOLLOW_UP_KEY = "e"
GATUNO_AFTER_CTRL_DELAY_MIN = 0.0    # espera até o primeiro E
GATUNO_AFTER_CTRL_DELAY_MAX = 0.05
GATUNO_EXTRA_KEY_PRESSES = 4     # quantas vezes E é repetido depois
GATUNO_EXTRA_KEY_DELAY_MIN = 0.0     # espera antes de cada E extra
GATUNO_EXTRA_KEY_DELAY_MAX = 0.10

# Modo BobbyFischer: usa o Gatuno enquanto procura o captcha de imagens.
# As oito posições são medidas uma única vez pela calibração (React/Tk) ou pelo
# assistente `python bobby_calibrate.py` e ficam salvas em calibration.json.
BOBBY_TOP_REGIONS: tuple[tuple[int, int, int, int], ...] = ()
BOBBY_BOTTOM_REGIONS: tuple[tuple[int, int, int, int], ...] = ()
BOBBY_CONFIRM_POINT: tuple[int, int] | None = None
BOBBY_CHALLENGE_REGION: tuple[int, int, int, int] | None = None
BOBBY_CAPTCHA_TEMPLATE = str(ROOT / "captcha" / "imgs" / "inicio_captcha.png")
BOBBY_CAPTCHA_THRESHOLD = 0.80
BOBBY_DETECT_INTERVAL = 0.40       # intervalo entre leituras da tela
BOBBY_RETRY_INTERVAL = 2.0         # espera quando o pareamento falha
BOBBY_AFTER_SOLVE_DELAY = 1.0      # espera antes de voltar a observar a tela
BOBBY_MATCH_THRESHOLD = 0.70       # similaridade mínima de cada par
BOBBY_ROTATION_STEP = 2            # graus por tentativa (0-359)
BOBBY_SEARCH_PADDING = 30          # margem ao redor de cada imagem inferior
BOBBY_CLICK_INTERVAL = 0.5         # base entre um clique e o próximo
BOBBY_CLICK_TIME_JITTER = 0.015    # ±15ms em cada intervalo
BOBBY_CLICK_POSITION_JITTER_PX = 10  # ±10px em x e y, independentes
BOBBY_MOUSE_HOLD_SECONDS = 0.05
BOBBY_AFTER_MOVE_DELAY = 0.03
BOBBY_AFTER_CONFIRM_DELAY = 0.5

ATTACK_INTERVAL = 1.0        # pausa após pressionar todas as teclas do ciclo
KEY_HOLD_SECONDS = 0.05      # usado apenas no modo simultâneo
ATTACK_SEQUENTIAL = True     # keyboard.send() (aperta e solta) uma por vez
KEY_GAP_SECONDS = 0.05       # pausa entre as teclas no modo sequencial
ESCAPE_BEFORE_ATTACK = True  # fecha campo de texto/chat antes de atacar
GAME_WINDOW_TITLE = ""       # ex.: "Tibia" — foca a janela antes das teclas
TOGGLE_HOTKEY = "<f6>"       # sintaxe de GlobalHotKeys do pynput
EXIT_HOTKEY = "<esc>"
LOOP_TICK = 0.05             # granularidade do loop principal

PYAUTOGUI_PAUSE = 0.02       # pausa padrão do PyAutoGUI
PYAUTOGUI_FAILSAFE = True    # mouse no canto superior esquerdo aborta/pausa

VERBOSE_COMBAT = True        # mostra no console quando U/I/O/P são enviados
VERBOSE_DEATH = False        # mostra detalhes das checagens de morte
VERBOSE_CLICKS = True        # mostra cada clique sintético enviado

# Injeção do mouse: "pynput" costuma ser aceita por clientes que ignoram
# pyautogui (foi o que aconteceu com as teclas). Troque para "pyautogui" se quiser.
MOUSE_BACKEND = "pynput"     # "pynput" ou "pyautogui"
MOUSE_HOLD_SECONDS = 0.08    # tempo entre press/release do botão
LOOT_OPEN_DELAY = 0.35       # espera após a morte antes do clique direito

# ---------------------------------------------------------------------------
# Etapa 2 — rastreamento do inimigo e morte
# ---------------------------------------------------------------------------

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

# A posição só é promovida a "última posição conhecida" quando o alvo aparece:
# primeiro no BattleMenu (imagem com inimigo); se ele não estiver calibrado,
# usa a barra de vida perto do clique. Desative para aceitar o clique sem espera.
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

# Nova regra de morte: o BattleMenu mostra uma informação extra quando há um
# inimigo vivo. A interface salva duas imagens do MESMO retângulo: uma com essa
# informação e outra sem ela. O bot confirma a morte quando a primeira aparece
# e depois some. Se não estiver calibrado, usa OCR + barra como antes.
BATTLE_MENU_CHECK_ENABLED = True
BATTLE_MENU_REGION: tuple[int, int, int, int] | None = None
BATTLE_MENU_WITH_ENEMY_TEMPLATE = str(ASSETS_DIR / "battle_menu_with_enemy.png")
BATTLE_MENU_NO_ENEMY_TEMPLATE = str(ASSETS_DIR / "battle_menu_no_enemy.png")
BATTLE_MENU_DIFF_THRESHOLD = 18  # diferença mínima entre as duas imagens
# Folga mínima para considerar a faixa "ocupada". Qualquer inimigo conta, não
# precisa ser idêntico ao exemplo salvo; o limite sobe com a força do exemplo.
BATTLE_MENU_MARGIN = 0.05
# Frações da diferença calibrada (com vs sem inimigo) usadas como limites:
# "presente" liga quando a tela difere da imagem vazia; "vazio" desliga quando
# volta a ficar parecida com ela. Valores menores detectam inimigos mais discretos.
BATTLE_MENU_PRESENT_FRACTION = 0.25
BATTLE_MENU_ABSENT_FRACTION = 0.08

# OCR da mensagem de morte ("Loot of ..."). None usa o caminho do sistema.
TESSERACT_CMD = None
OCR_LANGUAGE = "eng"
OCR_ENABLED = True
OCR_INTERVAL = 0.6          # segundos entre execuções do OCR (evita travar o loop)
LOG_REGION = None  # area do chat/log; None = tela inteira (mais lento)
LOOT_TEXT_PATTERNS = (
    r"\bLoot\s+(?:of|de)\b",
    r"\bloot\s+of\b",
)

# Um único "Loot of" antigo no chat não pode disparar a coleta duas vezes:
# a detecção só fica armada depois que um novo inimigo é selecionado.
DEATH_REQUIRE_ARMED = True
DEATH_CONFIRMATIONS = 2       # checagens consecutivas necessárias
DEATH_CHECK_INTERVAL = 0.15
DEATH_REQUIRE_BOTH = True     # OCR + ausência da barra

# ---------------------------------------------------------------------------
# Etapa 3 — painel de loot e coleta
# ---------------------------------------------------------------------------

# Modo padrão: o bot procura as imagens na tela inteira. As posições mudam,
# então nada é ancorado em X/Y fixo: o topo do painel, o X e uma célula vazia
# são exemplos salvos em assets/ e casados por similaridade. As cores, os nomes
# e o fundo podem mudar à vontade.
LOOT_PANEL_TEMPLATES = (str(ASSETS_DIR / "loot_panel_top.png"),)
CLOSE_BUTTON_TEMPLATE = str(ASSETS_DIR / "close_button.png")
EMPTY_SLOT_TEMPLATE = str(ASSETS_DIR / "empty_slot.png")
# Exemplo da barra de vida do alvo. Capture na interface (campo específico) ou
# com `python calibrate.py target_bar`. Se o arquivo não existir, o bot usa a
# última posição confirmada pelo seu clique.
TARGET_BAR_TEMPLATE = str(ASSETS_DIR / "target_bar.png")
BAR_TEMPLATE_THRESHOLD = 0.80
# Só aceita a barra encontrada perto do alvo; distâncias maiores provavelmente
# são a barra de outro monstro ou um objeto da interface.
BAR_MATCH_MAX_DISTANCE = 160
TEMPLATE_THRESHOLD = 0.82
PANEL_SIZE_TOLERANCE = 0.25   # margem em cima do tamanho calibrado
GENERIC_RELATIVE_MIN_GAP = 0.05
GENERIC_RELATIVE_FRACTION = 0.35

# Fallback por OCR (desligado por padrão): a mensagem "Loot of ..." do chat
# também pode ser confundida com o título do painel. Ative só depois de definir
# LOG_REGION e validar a borda da janela.
USE_OCR_PANEL_ANCHOR = False
PANEL_REQUIRE_FRAME = True
OCR_ANCHOR_OFFSET = (-14, -30)   # deslocamento da palavra até o canto do painel
PANEL_SIZE_FROM_OCR = (360, 280)
PANEL_SIZE_FROM_TEMPLATE = (360, 280)
PANEL_MIN_SIZE = (60, 40)
PANEL_MAX_SIZE = (900, 700)
# Um painel de loot é largo e baixo. Sem isto, uma janela alta (chat, mapa,
# lista de habilidades) é aceita como painel só porque tem quatro bordas.
PANEL_MAX_HEIGHT = 400
PANEL_MAX_ASPECT = 2.0           # altura nunca passa de 2x a largura
PANEL_MIN_FRAME_SCORE = 4        # exige as 4 bordas, não só 3
# O X é usado para clicar, não para reconstruir o painel. Um X genérico na
# interface já gerou painéis falsos. Só ligue se mediu o offset novamente.
USE_CLOSE_TEMPLATE_AS_PANEL_ANCHOR = False
USE_CONTOUR_FALLBACK = False     # fallback evidente; ligue só se o template falhar

# Fechar pelo "X": deslocamento do canto superior esquerdo do painel.
CLOSE_BUTTON_OFFSET = (330, 12)
CLOSE_BUTTON_SIZE = (18, 18)
PANEL_OPEN_TIMEOUT = 6.0
PANEL_CLOSE_TIMEOUT = 3.0
PANEL_SEARCH_INTERVAL = 0.15

# Tentativas extras ao redor do cadáver. Desligadas por padrão: elas clicavam
# em monstros/chat vizinhos e só atrapalhavam. Se o cadáver costuma aparecer
# deslocado, coloque aqui no máximo um ou dois deslocamentos pequenos.
LOOT_OPEN_RETRY_INTERVAL = 0.6
LOOT_OPEN_SEARCH_OFFSETS = ()
# Locais fixos onde o bot deve clicar com o botão direito para abrir o loot,
# na ordem do primeiro ao terceiro. Cada item é (x, y) e vem da interface
# (campos "Local de clique 1/2/3" em python interface.py). Assim o bot não
# precisa acertar o cadáver: para no primeiro local que abrir o painel.
# Vazio = comportamento antigo, clicar na última posição conhecida do inimigo.
LOOT_CLICK_POINTS: tuple[tuple[int, int], ...] = ()
# Tempo máximo esperando o painel depois de cada clique nos locais salvos.
# É menor que PANEL_OPEN_TIMEOUT para não demorar 3x segundos por abate.
LOOT_CLICK_POINT_TIMEOUT = 1.5

# Grade de itens dentro do painel (medidas a partir do canto do painel).
LOOT_GRID_COLS = 5
LOOT_GRID_ROWS = 4
LOOT_CELL_SIZE = (32, 32)
LOOT_CELL_GAP = (2, 2)
LOOT_GRID_OFFSET = (12, 42)

# Detecção de espaço ocupado no modo genérico: comparação relativa entre as
# células da mesma grade. O template fixo só é usado se você configurar um.
EMPTY_SLOT_THRESHOLD = 0.90      # usado apenas no modo template
OCCUPIED_EDGE_THRESHOLD = 0.06   # fração de pixels de borda
OCCUPIED_VARIANCE_THRESHOLD = 90.0
LOOT_REFRESH_DELAY = 0.30       # espera após cada clique direito
MAX_LOOT_CLICKS = 80
MAX_UNCHANGED_ATTEMPTS = 2      # trava um slot que não responde ao clique
RELOCATE_PANEL_EACH_CLICK = True
SAVE_DEBUG_IMAGES = False

# ---------------------------------------------------------------------------
# Etapa 4 — integração
# ---------------------------------------------------------------------------

RESTORE_MOUSE_AFTER_LOOT = True
RESET_AFTER_LOOT = True
RETRY_OPEN_LOOT = False

# ---------------------------------------------------------------------------
# Calibração visual: interface.py grava calibration.json e os recortes em assets/.
# Posições absolutas antigas NÃO são aplicadas (a janela pode mudar de lugar);
# só contagem da grade, tamanhos e preferências entram automaticamente.
# Edite este arquivo só se quiser ajustes manuais.
# ---------------------------------------------------------------------------

import platform
import sys

from modules.calibration import apply_to_config

apply_to_config(sys.modules[__name__])

# Procura o Tesseract nos locais padrão do Windows quando não está no PATH.
if not TESSERACT_CMD and platform.system() == "Windows":
    for candidate in (
        Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
    ):
        if candidate.is_file():
            TESSERACT_CMD = str(candidate)
            break
