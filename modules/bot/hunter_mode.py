"""Modo Hunter x Hunter: anda pela hunt, ataca e usa escadas/cordas."""

from __future__ import annotations

import random
import time

import keyboard as keyboard_lib
import numpy as np
from pynput import mouse as pynput_mouse

import config as cfg
from modules.bot.base import BotBase
from modules.bot.modes import BotMode
from modules.capture.capture import ScreenCapture


def tile_offset(
    center: tuple[float, float],
    view_size: tuple[int, int],
    tiles: tuple[int, int],
) -> tuple[int, int]:
    """Distância, em quadrados, do jogador (centro do mapa) até um ponto do mapa."""
    width, height = view_size
    return (
        round((center[0] - width / 2) / (width / tiles[0])),
        round((center[1] - height / 2) / (height / tiles[1])),
    )


def step_keys(offset: tuple[int, int]) -> list[str]:
    """Teclas que aproximam do alvo, começando pelo eixo mais distante."""
    dx, dy = offset
    options: list[tuple[int, str]] = []
    if dx:
        options.append((abs(dx), "d" if dx > 0 else "a"))
    if dy:
        options.append((abs(dy), "s" if dy > 0 else "w"))
    return [key for _, key in sorted(options, key=lambda item: -item[0])]


class HunterModeMixin(BotBase):
    """Movimento, teclas de ação e busca de escadas em uma única thread."""

    def _hunter_reset(self) -> None:
        """Recomeça os relógios e a navegação ao ligar o bot."""
        self.hunter_next_move_at = 0.0
        self.hunter_next_action_at = 0.0
        self.hunter_next_timed_at = 0.0
        self.hunter_next_scan_at = 0.0
        self.hunter_last_offset = None
        self.hunter_blocked = 0
        self._hunter_templates = None

    def _hunter_print_instructions(self) -> None:
        print(
            f"[Hunter] W/A/S/D sem inimigo, {'/'.join(cfg.HUNTER_ACTION_KEYS).upper()} "
            f"sempre e '{cfg.HUNTER_TIMED_KEY}' a cada "
            f"{cfg.HUNTER_TIMED_MIN:g}-{cfg.HUNTER_TIMED_MAX:g}s."
        )
        if not self.death.battle_menu_ready():
            print(
                "AVISO: calibre as imagens do BattleMenu; sem elas o Hunter anda "
                "mesmo com inimigo por perto."
            )
        if not any(path.is_file() for _, path in cfg.HUNTER_EXIT_TEMPLATES):
            print("AVISO: capture 'Hunter: escada' ou 'Hunter: corda' para usá-las.")
        elif cfg.GAME_VIEW_REGION is None:
            print("AVISO: meça a 'Área do jogo (mapa)' para o Hunter achar escadas.")

    def _hunter_wait(self, seconds: float) -> bool:
        end = time.monotonic() + max(0.0, seconds)
        while time.monotonic() < end:
            if not self._can_work():
                return False
            time.sleep(0.01)
        return self._can_work()

    def _hunter_tick(self) -> None:
        if BotMode.HUNTER not in self.active_modes or not self._can_work():
            return
        now = time.monotonic()
        if self.hunter_next_timed_at <= 0.0:
            self.hunter_next_timed_at = now + random.uniform(
                cfg.HUNTER_TIMED_MIN, cfg.HUNTER_TIMED_MAX
            )
        elif now >= self.hunter_next_timed_at:
            keyboard_lib.send(cfg.HUNTER_TIMED_KEY)
            self.hunter_next_timed_at = now + random.uniform(
                cfg.HUNTER_TIMED_MIN, cfg.HUNTER_TIMED_MAX
            )
        if now >= self.hunter_next_action_at:
            keyboard_lib.send(random.choice(cfg.HUNTER_ACTION_KEYS))
            self.hunter_next_action_at = now + self._hunter_interval()

        # Regra da caça: com inimigo no BattleMenu o personagem não anda.
        if self.death.enemy_present() is True:
            self.hunter_last_offset = None
            return
        if now >= self.hunter_next_scan_at and self._hunter_follow_exit():
            return
        if now >= self.hunter_next_move_at and self._can_work():
            keyboard_lib.send(random.choice(cfg.HUNTER_MOVE_KEYS))
            self.hunter_next_move_at = time.monotonic() + self._hunter_interval()

    @staticmethod
    def _hunter_interval() -> float:
        return random.uniform(cfg.HUNTER_INTERVAL_MIN, cfg.HUNTER_INTERVAL_MAX)

    def _hunter_load_templates(self) -> list[tuple[str, np.ndarray]]:
        if self._hunter_templates is None:
            loaded = [
                (name, ScreenCapture.load_template(path))
                for name, path in cfg.HUNTER_EXIT_TEMPLATES
            ]
            self._hunter_templates = [
                (name, image) for name, image in loaded if image is not None
            ]
        return self._hunter_templates

    def _hunter_find_exit(self) -> tuple[str, tuple[int, int]] | None:
        """Escada/corda mais próxima: nome e distância em quadrados."""
        templates = self._hunter_load_templates()
        if not templates or cfg.GAME_VIEW_REGION is None:
            return None
        if self._hunter_capture is None:
            # O mss pertence à thread que o cria; este é usado só pelo Hunter.
            self._hunter_capture = ScreenCapture()
        view = self._hunter_capture.grab(cfg.GAME_VIEW_REGION)
        size = (view.shape[1], view.shape[0])
        found: list[tuple[str, tuple[int, int]]] = []
        for name, image in templates:
            for center, _score in ScreenCapture.find_templates(
                view, image, cfg.HUNTER_EXIT_THRESHOLD, max_matches=5
            ):
                found.append((name, tile_offset(center, size, cfg.HUNTER_VIEW_TILES)))
        return min(
            found, key=lambda item: abs(item[1][0]) + abs(item[1][1]), default=None
        )

    def _hunter_follow_exit(self) -> bool:
        """Dá um passo até a escada; False quando não há nenhuma para seguir."""
        target = self._hunter_find_exit()
        if target is None:
            self.hunter_last_offset = None
            self.hunter_blocked = 0
            self.hunter_next_scan_at = time.monotonic() + cfg.HUNTER_SCAN_INTERVAL
            return False
        name, offset = target
        distance = abs(offset[0]) + abs(offset[1])
        self.hunter_blocked = (
            self.hunter_blocked + 1 if offset == self.hunter_last_offset else 0
        )
        self.hunter_last_offset = offset
        if self.hunter_blocked >= cfg.HUNTER_MAX_BLOCKED:
            print(f"[Hunter] Caminho até a {name} bloqueado; seguindo a caça.")
            self._hunter_leave_exit()
            return False
        keys = step_keys(offset)
        if keys:
            # Parede no eixo principal: tenta o outro nas tentativas ímpares.
            keyboard_lib.send(keys[self.hunter_blocked % len(keys)])
            if not self._hunter_wait(cfg.HUNTER_STEP_DELAY):
                return True
        if distance <= 1:
            self._hunter_use_exit(name)
        return True

    def _hunter_use_exit(self, name: str) -> None:
        """Já sobre o quadrado da escada: usa com o botão direito."""
        assert cfg.GAME_VIEW_REGION is not None
        x, y, width, height = cfg.GAME_VIEW_REGION
        point = (x + width // 2, y + height // 2)
        controller = pynput_mouse.Controller()
        with self.tracker.ignore_synthetic_clicks(point, "right"):
            controller.position = point
            controller.press(pynput_mouse.Button.right)
            try:
                time.sleep(cfg.MOUSE_HOLD_SECONDS)
            finally:
                controller.release(pynput_mouse.Button.right)
        print(f"[Hunter] Usei a {name}.")
        self._hunter_leave_exit()

    def _hunter_leave_exit(self) -> None:
        self.hunter_last_offset = None
        self.hunter_blocked = 0
        self.hunter_next_scan_at = time.monotonic() + cfg.HUNTER_EXIT_COOLDOWN
