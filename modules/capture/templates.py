"""Templates opcionais (modo legado) e casamento por imagem."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from modules.capture.capture_base import ScreenCaptureBase
from modules.capture.models import Point


class TemplateMixin(ScreenCaptureBase):
    """Carrega e procura imagens salvas em disco."""

    @staticmethod
    def load_template(path: Path | str) -> np.ndarray | None:
        path = Path(path)
        if not path.is_file():
            return None
        image = cv2.imread(str(path), cv2.IMREAD_COLOR)
        return image if image is not None else None

    @staticmethod
    def find_template(
        image: np.ndarray,
        template: np.ndarray,
        threshold: float = 0.8,
        method: int = cv2.TM_CCOEFF_NORMED,
    ) -> tuple[Point, float] | None:
        """Template matching em qualquer posição da imagem."""
        if image is None or template is None:
            return None
        if template.shape[0] > image.shape[0] or template.shape[1] > image.shape[1]:
            return None

        result = cv2.matchTemplate(image, template, method)
        _, max_value, _, max_location = cv2.minMaxLoc(result)
        score = float(max_value)
        if score < threshold:
            return None
        return (int(max_location[0]), int(max_location[1])), score
