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
    def _match_results(
        image: np.ndarray, template: np.ndarray, method: int
    ) -> list[np.ndarray]:
        """Compara em cinza e em bordas; o melhor resultado vence.

        Fundo e cores mudam, mas a forma continua. Usar só a cor quebra quando
        o cliente troca de tema; usar só bordas quebra quando um detalhe muda.
        """
        if method != cv2.TM_CCOEFF_NORMED:
            return [cv2.matchTemplate(image, template, method)]

        gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
        gray_template = (
            cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
            if template.ndim == 3
            else template
        )
        results = [cv2.matchTemplate(gray_image, gray_template, method)]

        edge_image = cv2.Canny(gray_image, 50, 150)
        edge_template = cv2.Canny(gray_template, 50, 150)
        if np.count_nonzero(edge_template) >= max(8, edge_template.size // 500):
            results.append(cv2.matchTemplate(edge_image, edge_template, method))
        return results

    @staticmethod
    def load_template(path: Path | str) -> np.ndarray | None:
        """Carrega um exemplo de imagem de assets/."""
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
        if float(np.std(template)) < 1.0:
            # Imagem sem variação casa com qualquer lugar da tela.
            return None

        best_score = -1.0
        best_location = (0, 0)
        for result in TemplateMixin._match_results(image, template, method):
            _, max_value, _, max_location = cv2.minMaxLoc(result)
            if float(max_value) > best_score:
                best_score = float(max_value)
                best_location = max_location
        score = best_score
        max_location = best_location
        if score < threshold:
            return None
        return (int(max_location[0]), int(max_location[1])), score

    @staticmethod
    def find_templates(
        image: np.ndarray,
        template: np.ndarray,
        threshold: float = 0.8,
        method: int = cv2.TM_CCOEFF_NORMED,
        max_matches: int = 40,
    ) -> list[tuple[Point, float]]:
        """Todas as ocorrências do exemplo, da melhor para a pior.

        Usa supressão por proximidade para não devolver dezenas de respostas
        para a mesma imagem. Coordenadas são locais na imagem informada.
        """
        if image is None or template is None:
            return []
        if template.shape[0] > image.shape[0] or template.shape[1] > image.shape[1]:
            return []
        if float(np.std(template)) < 1.0:
            return []

        results = TemplateMixin._match_results(image, template, method)
        result = results[0].copy()
        for extra in results[1:]:
            np.maximum(result, extra, out=result)
        min_distance = max(4, min(template.shape[0], template.shape[1]) // 2)

        # Pega só máximos locais: ordenar todos os pixels da tela (milhões)
        # deixaria a busca lenta. A dilatação mantém um pico por vizinhança.
        kernel = cv2.getStructuringElement(
            cv2.MORPH_RECT, (min_distance * 2 + 1, min_distance * 2 + 1)
        )
        peaks = cv2.dilate(result, kernel)
        ys, xs = np.where((result >= threshold) & (result == peaks))
        if not len(xs):
            return []

        candidates = sorted(
            ((float(result[y, x]), int(x), int(y)) for x, y in zip(xs, ys)),
            key=lambda item: item[0],
            reverse=True,
        )
        found: list[tuple[Point, float]] = []
        for score, x, y in candidates:
            px, py = x + template.shape[1] // 2, y + template.shape[0] // 2
            if any(
                abs(px - ox) < min_distance and abs(py - oy) < min_distance
                for (ox, oy), _ in found
            ):
                continue
            found.append(((px, py), score))
            if len(found) >= max_matches:
                break
        return found
