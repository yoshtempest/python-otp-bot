"""Abertura do cadáver, localização do painel e retorno ao combate."""

from __future__ import annotations

import time

from pynput import mouse as pynput_mouse

import config as cfg
from modules.bot.base import BotBase
from modules.bot.states import State
from modules.capture.capture import Point
from modules.loot.detector import LootPanel


class LootFlowMixin(BotBase):
    """Isola tudo que acontece entre a morte e a retomada do combate."""

    def _open_loot(self) -> None:
        """Abre o loot nos locais salvos (ou no cadáver) e vai para a coleta."""
        points = tuple(cfg.LOOT_CLICK_POINTS)
        position: Point | None = None

        if not points:
            # Sem locais calibrados, mantém o comportamento antigo.
            position = self.tracker.last_enemy_position
            if position is None:
                print("Sem posição de inimigo; voltando ao combate.")
                self._return_to_combat()
                return
            if not self._clickable(position):
                print(
                    f"Posição {position} está fora da área do jogo; "
                    "clique de loot cancelado."
                )
                self._return_to_combat()
                return

        self._prepare_loot()
        if cfg.LOOT_OPEN_DELAY > 0:
            time.sleep(cfg.LOOT_OPEN_DELAY)

        if points:
            print(
                f"[Loot] {len(points)} local(is) salvos em interface.py: "
                f"{list(points)}. Um clique direito por local, "
                "parando no primeiro que abrir o painel."
            )
            panel = self._open_panel_from_points(points)
        else:
            assert position is not None
            print(f"Abrindo loot em {position}.")
            panel = self._open_panel(position)

        if panel is None:
            print("Painel de loot não apareceu; voltando ao combate.")
            self._return_to_combat()
            return

        self._panel = panel
        self.tracker.block_regions((panel.region(),))
        print(f"[Loot] painel localizado: {panel}")
        print(
            "[Loot] coletando itens: 1 clique direito na primeira célula ocupada "
            "por vez, até o painel esvaziar."
        )
        self.state = State.COLLECT

    def _prepare_loot(self) -> None:
        """Prepara o mouse e bloqueia novos cliques do usuário."""
        # Cliques do usuário não podem virar "inimigo" durante o loot.
        self.tracker.set_enabled(False)
        if cfg.RESTORE_MOUSE_AFTER_LOOT:
            # Usa o mesmo backend dos cliques: pyautogui pode reportar outra
            # escala de DPI e devolver o cursor para o lugar errado.
            current = pynput_mouse.Controller().position
            if current is not None:
                self._mouse_before_loot = (int(current[0]), int(current[1]))

    def _open_panel(self, position: Point) -> LootPanel | None:
        """Clica no cadáver e procura o painel, tentando pontos ao redor."""
        self.click(position, cfg.LOOT_OPEN_BUTTON)

        offsets = tuple(cfg.LOOT_OPEN_SEARCH_OFFSETS)
        next_offset = 0
        last_click = time.monotonic()
        deadline = time.monotonic() + cfg.PANEL_OPEN_TIMEOUT

        while time.monotonic() < deadline and self._can_work():
            now = time.monotonic()
            if (
                next_offset < len(offsets)
                and cfg.LOOT_OPEN_RETRY_INTERVAL > 0
                and now - last_click >= cfg.LOOT_OPEN_RETRY_INTERVAL
            ):
                retry = self._retry_point(position, offsets[next_offset])
                if self._clickable(retry):
                    self.click(retry, cfg.LOOT_OPEN_BUTTON)
                next_offset += 1
                last_click = now

            panel = self._wait_next_panel()
            if panel is not None:
                return panel
        return None

    def _open_panel_from_points(self, points: tuple[Point, ...]) -> LootPanel | None:
        """Clica direito em cada local salvo até o painel de loot aparecer."""
        for index, point in enumerate(points, start=1):
            if not self._clickable(point):
                print(
                    f"Local {index}/{len(points)} {point} fora da área do jogo; "
                    "ignorado."
                )
                continue

            print(
                f"[Loot] local {index}/{len(points)}: movendo mouse para {point} "
                "e enviando 1 clique direito."
            )
            self.click(point, cfg.LOOT_OPEN_BUTTON)
            deadline = time.monotonic() + cfg.LOOT_CLICK_POINT_TIMEOUT
            while time.monotonic() < deadline and self._can_work():
                panel = self._wait_next_panel()
                if panel is not None:
                    print(
                        f"[Loot] painel aberto no local {index}/{len(points)} "
                        f"({point}); próximos locais serão ignorados."
                    )
                    return panel
            if not self._can_work():
                print("[Loot] bot pausado/encerrado durante a abertura do loot.")
                return None
            print(
                f"[Loot] local {index}/{len(points)} não abriu o painel; "
                "avançando para o próximo."
            )
        return None

    def _wait_next_panel(self) -> LootPanel | None:
        """Espera um intervalo curto e procura o painel uma vez."""
        time.sleep(cfg.PANEL_SEARCH_INTERVAL)
        return self.detector.find()

    def _retry_point(self, position: Point, offset: tuple[int, int]) -> Point:
        """Calcula um ponto próximo ao cadáver para nova tentativa."""
        left, top, width, height = self.capture.bounds
        return (
            min(max(position[0] + offset[0], left), left + width - 1),
            min(max(position[1] + offset[1], top), top + height - 1),
        )

    def _clickable(self, point: Point) -> bool:
        """Última barreira antes de enviar um clique ao sistema."""
        x, y = point
        region = cfg.GAME_VIEW_REGION
        if region is not None:
            rx, ry, w, h = region
            if not (rx <= x < rx + w and ry <= y < ry + h):
                return False
        for rx, ry, w, h in cfg.IGNORED_CLICK_REGIONS:
            if rx <= x < rx + w and ry <= y < ry + h:
                return False
        return True

    def _finish_loot(self) -> None:
        """Encerra a coleta e volta ao combate."""
        self._return_to_combat(
            "Coleta finalizada — combate retomado.",
            clear_position=cfg.RESET_AFTER_LOOT,
        )

    def _return_to_combat(
        self, message: str | None = None, *, clear_position: bool = True
    ) -> None:
        """Restaura o mouse e volta ao estado de combate."""
        self._restore_mouse()
        self.tracker.block_regions(())
        if clear_position:
            self.tracker.clear_position()
        self.death.disarm()
        self._panel = None
        self.state = State.COMBAT
        if self.running.is_set():
            self.tracker.set_enabled(True)
        self.combat.resume()
        if message is not None:
            print(message)

    def _restore_mouse(self) -> None:
        """Devolve o cursor à posição anterior ao loot."""
        if not (cfg.RESTORE_MOUSE_AFTER_LOOT and self._mouse_before_loot is not None):
            return
        try:
            self.move_pointer(self._mouse_before_loot)
        except Exception as exc:  # noqa: BLE001 - restauração é best-effort
            print(f"Não foi possível restaurar o mouse: {exc}")
        finally:
            self._mouse_before_loot = None
