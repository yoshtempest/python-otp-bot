"""Detecção pelo BattleMenu: compara a tela com e sem o inimigo.

A interface salva duas imagens do **mesmo retângulo** do BattleMenu: uma com a
informação extra do inimigo (nome e barra de vida) e outra sem ela. O bot usa as
duas para descobrir *onde* essa informação aparece e passa a procurar **qualquer**
conteúdo nessa faixa. Assim não precisa de uma imagem para cada tipo de inimigo:
desde que ele apareça na mesma área, a presença é detectada igual.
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
    """Reconhece a presença de qualquer inimigo pelo conteúdo do BattleMenu."""

    def battle_menu_ready(self) -> bool:
        """Informa se as duas imagens e a área do BattleMenu estão prontas."""
        sources = self._battle_sources()
        return (
            sources[0] is not None
            and sources[1] is not None
            and sources[2] is not None
        )

    def enemy_present(self) -> bool | None:
        """True/False conforme o BattleMenu atual; None se não der para dizer."""
        return self._observe_battle_menu()[0]

    def battle_menu_state(self) -> str:
        """Nome do exemplo que o BattleMenu está imitando neste instante."""
        present = self.enemy_present()
        if present is None:
            return "indeterminado"
        return "battle_menu_with_enemy" if present else "battle_menu_no_enemy"

    def battle_menu_detail(self) -> str:
        """Texto curto com as medidas, para explicar a decisão no log."""
        return self._observe_battle_menu()[1]

    def _observe_battle_menu(self) -> tuple[bool | None, str]:
        """Usa um cache curto: várias pistas perguntam no mesmo instante."""
        now = time.monotonic()
        cached = self._battle_cache
        if cached is not None and now - cached[0] <= _CACHE_SECONDS:
            return cached[1], cached[2]

        result = self._classify_battle_menu()
        previous = self._battle_last_state
        current = result[0]
        if current is not None and previous is not None and current != previous:
            before = "battle_menu_with_enemy" if previous else "battle_menu_no_enemy"
            after = "battle_menu_with_enemy" if current else "battle_menu_no_enemy"
            print(f"[BattleMenu] {before} -> {after}: {result[1]}")
        if current is not None:
            self._battle_last_state = current
        self._battle_cache = (now, result[0], result[1])
        return result

    def _battle_sources(
        self,
    ) -> tuple[
        Region | None,
        np.ndarray | None,
        np.ndarray | None,
        np.ndarray | None,
        float,
    ]:
        """Carrega as imagens, a faixa de diferença e o quanto ela muda."""
        if not self.battle_check_enabled or self.battle_menu_region is None:
            return None, None, None, None, 0.0

        with_path = str(self.battle_with_template) if self.battle_with_template else None
        without_path = (
            str(self.battle_without_template) if self.battle_without_template else None
        )
        if with_path is None or without_path is None:
            return self.battle_menu_region, None, None, None, 0.0

        region = self.battle_menu_region
        key = (tuple(region), with_path, without_path, self.battle_diff_threshold)
        if key == self._battle_sources_key:
            return (
                region,
                self._battle_with,
                self._battle_without,
                self._battle_mask,
                self._battle_reference,
            )

        with_image = self.capture.load_template(with_path)
        without_image = self.capture.load_template(without_path)
        mask: np.ndarray | None = None
        reference = 0.0
        if (
            with_image is not None
            and without_image is not None
            and with_image.shape == without_image.shape
        ):
            mask = self._difference_mask(with_image, without_image)
            reference = self._activity(with_image, without_image, mask)

        self._battle_sources_key = key
        self._battle_with = with_image
        self._battle_without = without_image
        self._battle_mask = mask
        self._battle_reference = reference
        return region, with_image, without_image, mask, reference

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

    def _activity(
        self, crop: np.ndarray, empty: np.ndarray, mask: np.ndarray
    ) -> float:
        """Quanto a faixa do inimigo está diferente da imagem 'sem inimigo'."""
        diff = self._difference_image(crop, empty)
        if diff is None:
            return 0.0
        values = diff[mask]
        if values.size == 0:
            return 0.0
        return float(values.mean()) / 255.0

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
        """Compara a tela atual com a imagem vazia na faixa onde o inimigo aparece."""
        region, _with_image, without_image, mask, reference = self._battle_sources()
        if region is None or without_image is None:
            return None, "BattleMenu não calibrado"
        if mask is None:
            return None, "imagens do BattleMenu com tamanhos diferentes"

        crop = self._battle_crop(region)
        if crop is None or crop.size == 0:
            return None, "BattleMenu fora da tela"
        if crop.shape[:2] != without_image.shape[:2]:
            return None, "BattleMenu mudou de tamanho; recalibre"

        activity = self._activity(crop, without_image, mask)
        # Regra pedida: diferente da imagem "sem inimigo" = inimigo presente;
        # igual a ela = inimigo ausente. Os limites vêm da diferença entre as
        # duas imagens calibradas e servem só para não trocar por ruído.
        present_limit = max(self.battle_margin, reference * self.battle_present_fraction)
        absent_limit = max(
            self.battle_margin * 0.5, reference * self.battle_absent_fraction
        )
        detail = (
            f"diferença={activity:.3f}, "
            f"presente>={present_limit:.3f}, vazio<={absent_limit:.3f}"
        )

        # Depois que o inimigo apareceu, só volta a "vazio" quando a imagem
        # ficar bem parecida com battle_menu_no_enemy.png (histerese).
        if self._battle_last_state is True:
            present = activity >= absent_limit
        else:
            present = activity >= present_limit
        return present, f"{'inimigo visível' if present else 'inimigo ausente'} ({detail})"
