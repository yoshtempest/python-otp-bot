"""Combate e controle global."""

from __future__ import annotations

ATTACK_KEYS = ("u", "i", "o", "p")
# Quando o BattleMenu estiver igual a battle_menu_no_enemy.png, só estas teclas
# são usadas (dentro das teclas permitidas pela interface).
ATTACK_KEYS_NO_ENEMY = ("o", "u")

ATTACK_INTERVAL = 1.0        # pausa após pressionar todas as teclas do ciclo
# Modo Apenas teclado: pausa sorteada entre uma tecla e outra e limites do tempo
# entre loops escolhido na interface (o padrão é ATTACK_INTERVAL).
KEYBOARD_ONLY_KEY_GAP_MIN = 1.0
KEYBOARD_ONLY_KEY_GAP_MAX = 2.0
KEYBOARD_ONLY_LOOP_INTERVAL_MIN = 1.0
KEYBOARD_ONLY_LOOP_INTERVAL_MAX = 3600.0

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

# Injeção do mouse: "pynput" costuma ser aceita por clientes que ignoram pyautogui.
MOUSE_BACKEND = "pynput"     # "pynput" ou "pyautogui"
MOUSE_HOLD_SECONDS = 0.08    # tempo entre press/release do botão
LOOT_OPEN_DELAY = 0.35       # espera após a morte antes do clique direito
