"""Coleta automática: sempre clica na primeira célula ocupada.

Ícones de itens podem vir de diferentes lugares; por isso não tentamos
reconhecer cada item. Após cada clique direito a grade é reanalisada.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import cv2
import numpy as np

from modules.loot_detector import LootCell, LootDetector, LootPanel
from modules.screen_capture import Point, ScreenCapture


@dataclass(frozen=True)
class CollectResult:
    success: bool
    reason: str
    clicks: int = 0
    panel: LootPanel | None = None


class LootCollector:
    def __init__(
        self,
        capture: ScreenCapture,
        detector: LootDetector,
        click: Callable[[Point, str], None],
        *,
        empty_template_path: Path | str | None = None,
        empty_threshold: float = 0.90,
        edge_threshold: float = 0.06,
        variance_threshold: float = 90.0,
        refresh_delay: float = 0.30,
        max_clicks: int = 80,
        max_unchanged_attempts: int = 2,
        relocate_panel: bool = True,
        close_timeout: float = 3.0,
        search_interval: float = 0.15,
        save_debug: bool = False,
        debug_dir: Path | None = None,
    ) -> None:
        self.capture = capture
        self.detector = detector
        self.click = click
        self.empty_template = capture.load_template(empty_template_path) if empty_template_path else None
        self.empty_threshold = empty_threshold
        self.edge_threshold = edge_threshold
        self.variance_threshold = variance_threshold
        self.refresh_delay = refresh_delay
        self.max_clicks = max_clicks
        self.max_unchanged_attempts = max_unchanged_attempts
        self.relocate_panel = relocate_panel
        self.close_timeout = close_timeout
        self.search_interval = search_interval
        self.save_debug = save_debug
        self.debug_dir = debug_dir or Path("debug")

    # ------------------------------------------------------------------ API
    def collect(
        self,
        panel: LootPanel,
        should_continue: Callable[[], bool],
    ) -> CollectResult:
        """Esvazia o painel; ``should_continue`` permite pausa/ESC imediata."""
        blocked: set[int] = set()
        unchanged: dict[int, int] = {}
        clicks = 0

        for step in range(self.max_clicks):
            if not should_continue():
                return CollectResult(False, "pausado", clicks, panel)

            if self.relocate_panel:
                current = self.detector.find()
                if current is not None:
                    panel = current

            screenshot = self.capture.grab()
            cells = self.detector.cell_rects(panel)
            occupied = [
                cell for cell in cells
                if cell.index not in blocked and self._is_occupied(screenshot, cell)
            ]

            self._save_debug(screenshot, panel, cells, occupied, step)

            if not occupied:
                reason = "vazio" if not blocked else "sem itens coletáveis"
                print(f"Coleta concluída ({reason}) após {clicks} clique(s).")
                return CollectResult(True, reason, clicks, panel)

            target = occupied[0]
            before = self._cell_image(screenshot, target)
            self.click(target.center(), "right")
            clicks += 1
            time.sleep(self.refresh_delay)

            if not should_continue():
                return CollectResult(False, "pausado", clicks, panel)

            after_shot = self.capture.grab()
            after = self._cell_image(after_shot, target)
            if self.capture.similarity(before, after) >= 0.98:
                unchanged[target.index] = unchanged.get(target.index, 0) + 1
                if unchanged[target.index] >= self.max_unchanged_attempts:
                    blocked.add(target.index)
                    print(f"Célula {target.index} não respondeu; ignorando-a.")
            else:
                unchanged.pop(target.index, None)

        print(f"Limite de {self.max_clicks} cliques atingido.")
        return CollectResult(False, "limite de cliques", clicks, panel)

    def close_panel(self, panel: LootPanel, should_continue: Callable[[], bool]) -> bool:
        """Clica no X com botão esquerdo e confirma que o painel fechou."""
        if self.detector.find() is None:
            # O painel pode ter fechado sozinho ao coletar o último item.
            print("Painel já estava fechado.")
            return True

        for attempt in range(3):
            if not should_continue():
                return False
            button = self.detector.find_close_button(panel)
            self.click(button, "left")

            deadline = time.monotonic() + self.close_timeout
            while time.monotonic() < deadline:
                time.sleep(self.search_interval)
                if self.detector.find() is None:
                    print("Painel de loot fechado.")
                    return True
                if not should_continue():
                    return False

            if attempt < 2:
                print("X não fechou o painel; tentando novamente.")

        # Não usar ESC: ele é o hotkey global de encerramento do bot.
        print("Não foi possível fechar o painel com o X; verifique a calibração.")
        return False

    # -------------------------------------------------------------- internos
    def _is_occupied(self, screenshot: np.ndarray, cell: LootCell) -> bool:
        image = self._cell_image(screenshot, cell)

        if self.empty_template is not None:
            template = cv2.resize(
                self.empty_template,
                (image.shape[1], image.shape[0]),
                interpolation=cv2.INTER_AREA,
            )
            return self.capture.similarity(image, template) < self.empty_threshold

        # Sem template: bordas + variação de cor dentro da célula.
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        margin = 2
        inner = gray[margin : gray.shape[0] - margin, margin : gray.shape[1] - margin]
        if inner.size == 0:
            return False
        edges = self.capture.edge_fraction(inner)
        variance = float(np.var(inner))
        return edges >= self.edge_threshold or variance >= self.variance_threshold

    @staticmethod
    def _cell_image(screenshot: np.ndarray, cell: LootCell) -> np.ndarray:
        x = max(0, cell.x)
        y = max(0, cell.y)
        return screenshot[y : y + cell.h, x : x + cell.w]

    def _save_debug(
        self,
        screenshot: np.ndarray,
        panel: LootPanel,
        cells: list[LootCell],
        occupied: list[LootCell],
        step: int,
    ) -> None:
        if not self.save_debug:
            return
        output = screenshot.copy()
        cv2.rectangle(output, (panel.x, panel.y), (panel.x + panel.w, panel.y + panel.h), (255, 0, 0), 1)
        for cell in cells:
            color = (0, 0, 255) if cell in occupied else (0, 255, 0)
            cv2.rectangle(output, (cell.x, cell.y), (cell.x + cell.w, cell.y + cell.h), color, 1)
        self.capture.save_debug(output, self.debug_dir, f"loot_{step:02d}")
