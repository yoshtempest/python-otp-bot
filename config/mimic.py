"""Mímico: gravação e reprodução de mouse/teclado."""

from __future__ import annotations

from config.paths import ROOT

MIMIC_RECORDINGS_DIR = ROOT / "mimic" / "recordings"
MIMIC_DEFAULT_ACTION = "record"   # "record" ou "play"
MIMIC_LOOP = False               # repete a gravação até F6 parar
MIMIC_WAIT_SLICE = 0.005          # granularidade ao aguardar o próximo evento
MIMIC_PLAYER_JOIN_TIMEOUT = 2.0   # espera máxima ao encerrar a reprodução
