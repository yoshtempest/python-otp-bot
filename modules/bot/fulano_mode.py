"""Modo Fulano: vigia a tela e manda uma foto para o seu WhatsApp."""

from __future__ import annotations

import time

import keyboard as keyboard_lib

import config as cfg
from modules.bot.base import BotBase
from modules.bot.modes import BotMode, mode_config
from modules.windows_focus import (
    find_window,
    focus_window,
    foreground_window,
    window_title,
)


class FulanoModeMixin(BotBase):
    """Pausa os outros modos e cola um print na conversa aberta do WhatsApp."""

    def _fulano_reset(self) -> None:
        """Esquece as leituras anteriores ao ligar o bot."""
        self.fulano_next_check_at = 0.0
        self.fulano_player_seen_at = 0.0

    def _fulano_watches_players(self) -> bool:
        """O BattleMenu só indica jogadores se nenhum modo o usa para monstros."""
        return not any(mode_config(mode).detect_death for mode in self.modes)

    def _fulano_print_instructions(self) -> None:
        print(
            "[Fulano] Deixe o WhatsApp Web aberto na conversa que deve receber a "
            "foto, como aba ativa da janela do navegador."
        )
        if not self._fulano_watches_players():
            print(
                "[Fulano] O modo de combate usa o BattleMenu para monstros; "
                "a detecção de jogador fica desligada."
            )
        elif self.death.battle_menu_ready():
            print(
                "[Fulano] Configure o BattleMenu do jogo para mostrar só jogadores: "
                "qualquer conteúdo nele dispara o aviso."
            )
        else:
            print("AVISO: calibre as imagens do BattleMenu para detectar jogadores.")

    def _fulano_reason(self) -> str | None:
        """Motivo do aviso, ou None se não há nada para avisar."""
        now = time.monotonic()
        if self._fulano_watches_players() and self.death.enemy_present() is True:
            if self.fulano_player_seen_at <= 0.0:
                self.fulano_player_seen_at = now
            elif now - self.fulano_player_seen_at >= cfg.FULANO_CONFIRM_SECONDS:
                return "jogador no BattleMenu"
        else:
            self.fulano_player_seen_at = 0.0
        return None

    def _fulano_tick(self) -> None:
        if BotMode.FULANO not in self.active_modes or not self._can_work():
            return
        now = time.monotonic()
        if now < self.fulano_next_check_at:
            return
        self.fulano_next_check_at = now + cfg.FULANO_CHECK_INTERVAL
        reason = self._fulano_reason()
        if reason is None:
            return
        print(f"\n[Fulano] Detectado: {reason}. Pausando os modos para avisar.")
        self._fulano_reset()
        self._pause()
        if self._fulano_send_photo():
            print("[Fulano] Foto enviada. O bot fica pausado; F6 retoma.")
        else:
            print("[Fulano] Foto NÃO enviada. O bot fica pausado; F6 retoma.")

    def _fulano_on_whatsapp(self) -> bool:
        title = window_title(foreground_window()).casefold()
        return cfg.FULANO_WINDOW_TITLE.casefold() in title

    def _fulano_wait(self, seconds: float) -> bool:
        """Espera; False se o usuário encerrou ou retomou o bot."""
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if self.shutdown.is_set() or self.running.is_set():
                return False
            time.sleep(0.01)
        return not self.shutdown.is_set() and not self.running.is_set()

    def _fulano_send_photo(self) -> bool:
        """Copia o print, foca o WhatsApp, cola e envia."""
        game = foreground_window()
        if not self._gatuno_copy_screenshot_to_clipboard():
            print("[Fulano] Não consegui copiar o print.")
            return False
        window = find_window(cfg.FULANO_WINDOW_TITLE)
        if window is not None:
            focus_window(window)
            if not self._fulano_wait(cfg.FULANO_FOCUS_DELAY):
                return False
        if not self._fulano_on_whatsapp():
            # O Windows pode negar a troca de foco; alt+tab é o caminho normal.
            keyboard_lib.send("alt+tab")
            if not self._fulano_wait(cfg.FULANO_FOCUS_DELAY):
                return False
        try:
            # Sem esta checagem o print poderia ir para qualquer janela.
            if not self._fulano_on_whatsapp():
                print("[Fulano] A janela do WhatsApp não foi encontrada.")
                return False
            keyboard_lib.send("ctrl+v")
            if not self._fulano_wait(cfg.FULANO_PASTE_DELAY):
                return False
            if not self._fulano_on_whatsapp():
                print("[Fulano] O WhatsApp perdeu o foco antes do envio.")
                return False
            keyboard_lib.send("enter")
            self._fulano_wait(cfg.FULANO_FOCUS_DELAY)
            return True
        finally:
            focus_window(game)
