"""Modo Za warudo: pausa os outros modos, tecla G, mouse e clique."""

from __future__ import annotations

# Posição absoluta do clique, medida pela calibração (calibration.json).
ZA_WARUDO_POINT: tuple[int, int] | None = None
ZA_WARUDO_KEY = "g"
ZA_WARUDO_INTERVAL_MIN = 10.0   # espera mínima entre ciclos
ZA_WARUDO_INTERVAL_MAX = 15.0   # espera máxima entre ciclos
ZA_WARUDO_AFTER_KEY_DELAY = 0.05
ZA_WARUDO_POSITION_JITTER_PX = 10  # distância máxima do ponto salvo, em qualquer direção
ZA_WARUDO_MOVE_STEPS = 15       # posições intermediárias até o ponto
ZA_WARUDO_MOVE_STEP_DELAY = 0.012
ZA_WARUDO_MOUSE_HOLD_SECONDS = 0.05
ZA_WARUDO_AFTER_CLICK_DELAY = 0.05
ZA_WARUDO_CAPTCHA_RETRY = 0.25   # nova checagem enquanto o captcha está visível
