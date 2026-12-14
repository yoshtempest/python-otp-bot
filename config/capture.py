"""Modos Capture, Honrado e Gatuno."""

from __future__ import annotations

from config.paths import ROOT

# Modo Capture: teclado em intervalo fixo e mouse percorrendo pontos marcados.
CAPTURE_KEY = "z"
CAPTURE_KEY_INTERVAL = 5.0   # Z nÃ£o entra na pausa de 1s (pode tocar sempre)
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

# Modo "O mais honrado": igual ao Capture, mas com tempos e coordenadas irregulares.
HONRADO_KEY = "z"
HONRADO_KEY_INTERVAL = 5.0       # base entre teclas Z
HONRADO_POINT_INTERVAL = 0.2     # base entre pontos visitados
HONRADO_JITTER_SECONDS = 0.05    # Â±50ms em qualquer intervalo
HONRADO_POSITION_JITTER_PX = 10  # Â±10px em x e em y, de forma independente
HONRADO_MOVE_MIN_STEPS = 20      # mínimo de posições intermediárias
HONRADO_MOVE_MAX_STEPS = 90      # limite de posições intermediárias
HONRADO_MOVE_STEP_PIXELS = 7     # distância alvo entre posições intermediárias
HONRADO_MOVE_WANDER_PX = 140     # desvio lateral do trajeto (estilo humano)
HONRADO_MOUSE_HOLD_SECONDS = 0.05
HONRADO_AFTER_MOVE_DELAY = 0.05
HONRADO_AFTER_KEY_DELAY = 0.05
HONRADO_AFTER_CLICK_DELAY = 0.05

# Modo Gatuno: somente teclado.
# A cada 0,5-1s segura Ctrl, aperta S/A/W/D e solta Ctrl apÃ³s 1-15ms;
# logo depois (0-50ms) aperta E e repete E mais 2-5 vezes (aleatÃ³rio),
# com 0-100ms entre cada repetiÃ§Ã£o.
GATUNO_INTERVAL_MIN = 0.5        # intervalo mÃ­nimo entre combos (segundos)
GATUNO_INTERVAL_MAX = 1.0        # intervalo mÃ¡ximo entre combos (segundos)
GATUNO_CTRL_KEYS = ("ctrl+s", "ctrl+a", "ctrl+w", "ctrl+d")
GATUNO_CTRL_RELEASE_MIN = 0.001      # espera antes de soltar Ctrl (1ms)
GATUNO_CTRL_RELEASE_MAX = 0.015      # espera antes de soltar Ctrl (15ms)
GATUNO_FOLLOW_UP_KEY = "e"
GATUNO_AFTER_CTRL_DELAY_MIN = 0.0    # espera atÃ© o primeiro E
GATUNO_AFTER_CTRL_DELAY_MAX = 0.05
GATUNO_EXTRA_KEY_PRESSES_MIN = 2  # mÃ­nimo de E extras apÃ³s o primeiro
GATUNO_EXTRA_KEY_PRESSES_MAX = 5  # mÃ¡ximo de E extras apÃ³s o primeiro
GATUNO_EXTRA_KEY_DELAY_MIN = 0.0     # espera antes de cada E extra
GATUNO_EXTRA_KEY_DELAY_MAX = 0.10

# Alerta quando o BattleMenu continua com inimigo durante o Gatuno.
GATUNO_ENEMY_ALERT_WAIT_MIN = 5.0
GATUNO_ENEMY_ALERT_WAIT_MAX = 10.0
GATUNO_ALERT_MESSAGES = (
    'Calma sinho, eu vo chama meu pai',
    'pô man, to no trampo aqui, vou ter que kitar, bom up ae cara',
    'eae cara',
    'opa',
)
