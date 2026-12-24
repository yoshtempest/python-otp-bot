"""Modo Hunter x Hunter: caça andando pela hunt e usando escadas/cordas."""

from __future__ import annotations

from config.paths import ASSETS_DIR

HUNTER_MOVE_KEYS = ("w", "a", "s", "d")   # só sem inimigo no BattleMenu
HUNTER_ACTION_KEYS = ("q", "e")
HUNTER_INTERVAL_MIN = 0.0          # espera entre teclas (s)
HUNTER_INTERVAL_MAX = 1.0
HUNTER_TIMED_KEY = "3"
HUNTER_TIMED_MIN = 10.0            # espera entre cada HUNTER_TIMED_KEY (s)
HUNTER_TIMED_MAX = 20.0

# Exemplos recortados na calibração; cada um é opcional.
HUNTER_EXIT_TEMPLATES = (
    ("escada", ASSETS_DIR / "hunter_ladder.png"),
    ("corda", ASSETS_DIR / "hunter_rope.png"),
)
HUNTER_EXIT_THRESHOLD = 0.80
HUNTER_VIEW_TILES = (15, 11)       # quadrados visíveis no mapa (colunas, linhas)
HUNTER_SCAN_INTERVAL = 1.0         # pausa entre buscas de escada (s)
HUNTER_STEP_DELAY = 0.35           # tempo de um passo até reler a tela (s)
HUNTER_MAX_BLOCKED = 4             # passos sem avançar até desistir
HUNTER_EXIT_COOLDOWN = 15.0        # evita subir e descer sem parar (s)
