"""Mímico: gravação e reprodução de mouse/teclado."""

from __future__ import annotations

from config.paths import ROOT

MIMIC_RECORDINGS_DIR = ROOT / "mimic" / "recordings"
MIMIC_DEFAULT_ACTION = "record"   # "record" ou "play"
MIMIC_LOOP = False               # repete a gravação até F6 parar
MIMIC_KEY_JITTER_MIN = 0.010      # variação aleatória extra entre teclas (s)
MIMIC_KEY_JITTER_MAX = 0.050      # variação aleatória extra entre teclas (s)
MIMIC_WAIT_SLICE = 0.005          # granularidade ao aguardar o próximo evento
MIMIC_PLAYER_JOIN_TIMEOUT = 2.0   # espera máxima ao encerrar a reprodução

# Reações: imagens que mudam a abordagem durante a reprodução.
MIMIC_REACTIONS_DIR = ROOT / "mimic" / "reactions"
MIMIC_REACTIONS_MAX = 5
MIMIC_REACTION_THRESHOLD = 0.85   # semelhança mínima com a imagem
MIMIC_REACTION_INTERVAL = 0.5     # pausa entre buscas na tela (s)
MIMIC_REACTION_SETTLE = 0.05      # espera o player soltar as teclas (s)
MIMIC_REACTION_GONE_CHECKS = 2    # leituras seguidas sem a imagem
MIMIC_REACTION_KEY_MIN = 0.1      # intervalo aleatório entre as teclas (s)
MIMIC_REACTION_KEY_MAX = 1.0
