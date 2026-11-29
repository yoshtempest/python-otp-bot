"""Detecção pelo BattleMenu: compara a tela com e sem o inimigo.

A interface salva duas imagens do **mesmo retângulo** do BattleMenu: uma com a
informação extra do inimigo (nome e barra de vida) e outra sem ela. O bot compara
a tela atual com as duas. Quando a imagem com inimigo aparece e depois some, a
morte foi confirmada — sem depender de OCR nem da cor da barra.
"""

from __future__ import annotations

import time

import cv2
import numpy as np

from modules.capture.capture import Region
from modules.death.detector_base import DeathDetectorBase

_CACHE_SECONDS = 0.08
_MIN_DIFF_PIXELS = 20


class BattleMenuMixin(DeathDetectorBase):
    """Reconhece a presença do inimigo pelo conteúdo do BattleMenu."""

    def battle_menu_ready(self) -> bool:
        """Informa se as duas imagens e a área do BattleMenu estão prontas."""
        region, with_image, without_image, _mask = self._battle_sources()
        return region is not None and with_image is not None and without_image is not None

    def enemy_present(self) -> bool | None:
        """True/False conforme o BattleMenu atual; None se não der para dizer."""
        return self._observe_battle_menu()[0]

    def battle_menu_detail(self) -> str:
        """Texto curto com as pontuações, para explicar a decisão no log."""
        return self._observe_battle_menu()[1]

    def _observe_battle_menu(self) -> tuple[bool | None, str]:
        """Usa um cache curto: várias pistas perguntam no mesmo instante."""
        now = time.monotonic()
        cached = self._battle_cache
        if cached is not None and now - cached[0] <= _CACHE_SECONDS:
            return cached[1], cached[2]

        result = self._classify_battle_menu()
        self._battle_cache = (now, result[0], result[1])
        return result

    def _battle_sources(
        self,
    ) -> tuple[Region | None, np.ndarray | None, np.ndarray | None, np.ndarray | None]:
        """Carrega as duas imagens e calcula onde elas diferem."""
        if not self.battle_check_enabled or self.battle_menu_region is None:
            return None, None, None, None

        with_path = str(self.battle_with_template) if self.battle_with_template else None
        without_path = (
            str(self.battle_without_template) if self.battle_without_template else None
        )
        if with_path is None or without_path is None:
            return self.battle_menu_region, None, None, None

        region = self.battle_menu_region
        key = (tuple(region), with_path, without_path, self.battle_diff_threshold)
        if key == self._battle_sources_key:
            return region, self._battle_with, self._battle_without, self._battle_mask

        with_image = self.capture.load_template(with_path)
        without_image = self.capture.load_template(without_path)
        mask: np.ndarray | None = None
        if with_image is not None and without_image is not None:
            if with_image.shape == without_image.shape:
                mask = self._difference_mask(with_image, without_image)

        self._battle_sources_key = key
        self._battle_with = with_image
        self._battle_without = without_image
        self._battle_mask = mask
        return region, with_image, without_image, mask

    def _difference_mask(self, first: np.ndarray, second: np.ndarray) -> np.ndarray:
        """Destaca só os pixels que mudam entre 'com inimigo' e 'sem inimigo'."""
        diff = self._difference_image(first, second)
        if diff is None:
            return np.full(first.shape[:2], True, dtype=bool)
        _, mask = cv2.threshold(
            diff, self.battle_diff_threshold, 255, cv2.THRESH_BINARY
        )
        mask = cv2.dilate(mask, np.ones((3, 3), dtype=np.uint8), iterations=1)
        if int(cv2.countNonZero(mask)) < _MIN_DIFF_PIXELS:
            # Imagens quase iguais: usa tudo para não comparar um conjunto vazio.
            mask = np.full(first.shape[:2], 255, dtype=np.uint8)
        return mask.astype(bool)

    @staticmethod
    def _gray(image: np.ndarray) -> np.ndarray:
        """Converte para cinza, mantendo imagens já em cinza."""
        if image.ndim == 3:
            return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        return image

    @classmethod
    def _difference_image(cls, first: np.ndarray, second: np.ndarray) -> np.ndarray | None:
        """Diferença por canal: pega também mudanças só de cor."""
        if first.shape != second.shape:
            return None
        if first.ndim == 3 and second.ndim == 3:
            return cv2.absdiff(first, second).max(axis=2)
        return cv2.absdiff(cls._gray(first), cls._gray(second))

    def _score(
        self, crop: np.ndarray, template: np.ndarray, mask: np.ndarray
    ) -> float:
        """Similaridade (0 a 1) somente na área onde as imagens diferem."""
        diff = self._difference_image(crop, template)
        if diff is None:
            return 0.0
        values = diff[mask]
        if values.size == 0:
            return 0.0
        return 1.0 - float(values.mean()) / 255.0

    def _battle_crop(self, region: Region) -> np.ndarray | None:
        """Recorta o BattleMenu já limitado às bordas da captura."""
        x, y, width, height = region
        left, top, screen_width, screen_height = self.capture.bounds
        x1 = max(x, left)
        y1 = max(y, top)
        x2 = min(x + width, left + screen_width)
        y2 = min(y + height, top + screen_height)
        if x2 <= x1 or y2 <= y1:
            return None
        return self.capture.grab((x1, y1, x2 - x1, y2 - y1))

    def _classify_battle_menu(self) -> tuple[bool | None, str]:
        """Compara a tela atual com as duas imagens salvas."""
        region, with_image, without_image, mask = self._battle_sources()
        if region is None or with_image is None or without_image is None:
            return None, "BattleMenu não calibrado"
        if mask is None:
            return None, "imagens do BattleMenu com tamanhos diferentes"

        crop = self._battle_crop(region)
        if crop is None or crop.size == 0:
            return None, "BattleMenu fora da tela"
        if crop.shape[:2] != with_image.shape[:2]:
            return None, "BattleMenu mudou de tamanho; recalibre"

        with_score = self._score(crop, with_image, mask)
        without_score = self._score(crop, without_image, mask)
        detail = f"com={with_score:.2f}, sem={without_score:.2f}"
        difference = with_score - without_score
        if difference >= self.battle_margin:
            return True, f"inimigo visível ({detail})"
        if difference <= -self.battle_margin:
            return False, f"inimigo ausente ({detail})"
        return None, f"BattleMenu incerto ({detail})"
