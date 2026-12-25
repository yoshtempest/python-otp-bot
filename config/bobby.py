"""Modo BobbyFischer."""

from __future__ import annotations

from config.paths import ROOT

# Modo BobbyFischer: usa o Gatuno enquanto procura o captcha de imagens.
# As oito posições são medidas uma única vez pela calibração (React/Tk) ou pelo
# assistente `python bobby_calibrate.py` e ficam salvas em calibration.json.
BOBBY_TOP_REGIONS: tuple[tuple[int, int, int, int], ...] = ()
BOBBY_BOTTOM_REGIONS: tuple[tuple[int, int, int, int], ...] = ()
BOBBY_CONFIRM_POINT: tuple[int, int] | None = None
BOBBY_CHALLENGE_REGION: tuple[int, int, int, int] | None = None
BOBBY_CAPTCHA_TEMPLATE = str(ROOT / "captcha" / "imgs" / "inicio_captcha.png")
BOBBY_NO_CAPTCHA_TEMPLATE = str(ROOT / "captcha" / "imgs" / "no_captcha.png")
BOBBY_WITH_CAPTCHA_TEMPLATE = str(ROOT / "captcha" / "imgs" / "with_captcha.png")
BOBBY_CAPTCHA_THRESHOLD = 0.80
BOBBY_CAPTCHA_MATCH_MARGIN = 2.0   # diferença média mínima para desempate
BOBBY_DATASET_MODEL_ENABLED = True
BOBBY_DATASET_MODEL_FILE = str(ROOT / "captcha" / "dataset" / "model.npz")
BOBBY_AUTO_CAPTURE = True          # salva um recorte no dataset a cada captcha
BOBBY_DETECT_INTERVAL = 0.40       # intervalo entre leituras da tela
BOBBY_RETRY_INTERVAL = 2.0         # espera quando o pareamento falha
BOBBY_AFTER_SOLVE_DELAY = 1.0      # espera antes de voltar a observar a tela
BOBBY_MATCH_THRESHOLD = 0.70       # similaridade mínima de cada par
BOBBY_ROTATION_STEP = 2            # graus por tentativa (0-359)
BOBBY_SEARCH_PADDING = 30          # margem ao redor de cada imagem inferior
BOBBY_CLICK_INTERVAL = 0.5         # base entre um clique e o próximo
BOBBY_CLICK_TIME_JITTER = 0.015    # ±15ms em cada clique
BOBBY_CLICK_POSITION_JITTER_PX = 5   # ±5px em X e Y no alvo
BOBBY_CONFIRM_CLICK_JITTER_PX = 2    # ±2px no botão confirmar (pequeno)
BOBBY_MOUSE_HOLD_SECONDS = 0.03
BOBBY_AFTER_MOVE_DELAY = 0.03
BOBBY_AFTER_CONFIRM_DELAY = 1.0
BOBBY_EXTRA_MOVE_MIN_PX = 15        # após o captcha: desloca à direita
BOBBY_EXTRA_MOVE_MAX_PX = 20
BOBBY_EXTRA_DRAG_MIN_PX = 170       # depois clica e arrasta à direita
BOBBY_EXTRA_DRAG_MAX_PX = 250
BOBBY_EXTRA_BEFORE_DRAG_DELAY = 0.05
BOBBY_SOLVE_START_DELAY_MIN = 5.0    # espera antes de começar a clicar
BOBBY_SOLVE_START_DELAY_MAX = 15.0
BOBBY_AFTER_CLICK_DELAY_MIN = 0.0    # espera após cada clique do captcha
BOBBY_AFTER_CLICK_DELAY_MAX = 1.0
