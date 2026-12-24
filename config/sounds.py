"""Efeitos sonoros do bot."""

from __future__ import annotations

from config.paths import ROOT

SOUNDS_ENABLED = True
SOUNDS_VOLUME = 1.0  # 0.0 (mudo) a 1.0
SOUNDS_MUSIC_VOLUME = 1.0  # volume da música de fundo escolhida pelo usuário

SOUNDS_DIR = ROOT / "assets" / "sounds"
SOUND_BOT_ON = str(SOUNDS_DIR / "botOn.mp3")
SOUND_BOT_OFF = str(SOUNDS_DIR / "botOff.mp3")
SOUND_ZA_WARUDO = str(SOUNDS_DIR / "zaWarudo.mp3")
SOUND_CAPTCHA_THEME = str(SOUNDS_DIR / "L-Theme.m4a")
SOUND_CAPTCHA_FAILED = str(SOUNDS_DIR / "gomenAmanai.mp3")

# Tempo tentando resolver o captcha sem sucesso até tocar "Gomen Yamanai".
SOUND_CAPTCHA_FAILURE_SECONDS = 20.0
