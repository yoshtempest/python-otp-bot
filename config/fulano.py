"""Modo Fulano: avisa no WhatsApp quando aparece um jogador."""

from __future__ import annotations

FULANO_WINDOW_TITLE = "whatsapp"   # trecho do título da janela do navegador
FULANO_CHECK_INTERVAL = 0.5        # pausa entre leituras da tela (s)
FULANO_CONFIRM_SECONDS = 2.0       # tempo com o jogador visível até avisar
FULANO_FOCUS_DELAY = 0.5           # espera a janela ganhar o foco (s)
FULANO_PASTE_DELAY = 1.5           # espera o WhatsApp montar a prévia da foto (s)
