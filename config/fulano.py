"""Modo Fulano: avisa no WhatsApp quando aparece um jogador."""

from __future__ import annotations

# Área do chat com jogadores, medida pela calibração (x, y, largura, altura).
FULANO_CHAT_REGION: tuple[int, int, int, int] | None = None
FULANO_CHAT_PIXEL_DIFF = 40        # diferença de cor para um pixel contar (0-255)
FULANO_CHAT_MIN_CHANGE = 0.01      # fração da área que indica mensagem nova

FULANO_WINDOW_TITLE = "whatsapp"   # trecho do título da janela do navegador
FULANO_CHECK_INTERVAL = 0.5        # pausa entre leituras da tela (s)
FULANO_CONFIRM_SECONDS = 2.0       # tempo com o jogador visível até avisar
FULANO_FOCUS_DELAY = 0.5           # espera a janela ganhar o foco (s)
FULANO_PASTE_DELAY = 1.5           # espera o WhatsApp montar a prévia da foto (s)
