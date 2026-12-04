"""Casamento das imagens do captcha do BobbyFischer.

Cada imagem superior é girada em passos pequenos e procurada dentro de uma
janela ao redor de cada imagem inferior. O conjunto de três pares é escolhido
pela melhor soma de similaridade, sem repetir uma imagem inferior.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass

import cv2
import numpy as np

from modules.bobby.positions import Region, BobbyPositions


@dataclass(frozen=True)
class Match:
    """Um par superior/inferior encontrado."""

    top_index: int
    bottom_index: int
    score: float
    angle: int
    source: tuple[int, int]
    target: tuple[int, int]


@dataclass(frozen=True)
class _Candidate:
    """Melhor rotação de uma superior dentro da janela de uma inferior."""

    score: float
    angle: int
    target: tuple[int, int]


def _crop(
    image: np.ndarray, bounds: Region, region: Region
) -> np.ndarray | None:
    """Recorta uma região absoluta da captura, que começa em ``bounds``."""
    left, top, _, _ = bounds
    x, y, width, height = region
    x1 = x - left
    y1 = y - top
    x2 = x1 + width
    y2 = y1 + height
    if x1 < 0 or y1 < 0 or x2 > image.shape[1] or y2 > image.shape[0]:
        return None
    crop = image[y1:y2, x1:x2]
    return crop if crop.size else None


def _gray(image: np.ndarray) -> np.ndarray:
    """Converte para cinza; o casamento não depende do tema do cliente."""
    if image.ndim == 3:
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return image


def _search_window(
    bottom: Region,
    challenge: Region | None,
    template_width: int,
    template_height: int,
    padding: int,
) -> Region | None:
    """Janela ao redor da inferior, limitada pela área do desafio."""
    x, y, width, height = bottom
    wx = x - padding
    wy = y - padding
    ww = width + padding * 2
    wh = height + padding * 2

    if challenge is not None:
        cx, cy, cw, ch = challenge
        nx1 = max(wx, cx)
        ny1 = max(wy, cy)
        nx2 = min(wx + ww, cx + cw)
        ny2 = min(wy + wh, cy + ch)
        if nx2 - nx1 >= template_width and ny2 - ny1 >= template_height:
            return (nx1, ny1, nx2 - nx1, ny2 - ny1)

    if ww >= template_width and wh >= template_height:
        return (wx, wy, ww, wh)
    return None


def _rotations(template: np.ndarray, step: int) -> list[tuple[int, np.ndarray]]:
    """Todas as rotações do exemplo, com o mesmo tamanho do original."""
    height, width = template.shape[:2]
    center = (width / 2 - 0.5, height / 2 - 0.5)
    rotated: list[tuple[int, np.ndarray]] = []
    for angle in range(0, 360, max(1, step)):
        matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
        image = cv2.warpAffine(
            template,
            matrix,
            (width, height),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_REPLICATE,
        )
        rotated.append((angle, image))
    return rotated


def _best_match(
    rotations: list[tuple[int, np.ndarray]],
    window: np.ndarray,
    window_origin: tuple[int, int],
    threshold: float,
) -> _Candidate | None:
    """Compara todas as rotações com uma janela e devolve a melhor."""
    best: _Candidate | None = None
    height, width = window.shape[:2]
    for angle, rotated in rotations:
        if rotated.shape[0] > height or rotated.shape[1] > width:
            continue
        if float(np.std(rotated)) < 1.0:
            continue
        result = cv2.matchTemplate(window, rotated, cv2.TM_CCOEFF_NORMED)
        _, score, _, location = cv2.minMaxLoc(result)
        if best is None or float(score) > best.score:
            target = (
                window_origin[0] + int(location[0]) + rotated.shape[1] // 2,
                window_origin[1] + int(location[1]) + rotated.shape[0] // 2,
            )
            best = _Candidate(float(score), angle, target)
    if best is None or best.score < threshold:
        return None
    return best


def find_pairing(
    screenshot: np.ndarray,
    bounds: Region,
    positions: BobbyPositions,
    *,
    threshold: float,
    rotation_step: int,
    search_padding: int,
) -> tuple[Match, ...] | None:
    """Encontra os três pares; None se não houver combinação boa o bastante."""
    if not positions.ready or len(positions.tops) != 3 or len(positions.bottoms) != 3:
        return None

    tops = [_crop(screenshot, bounds, region) for region in positions.tops]
    if any(image is None for image in tops):
        return None

    gray_tops = [_gray(image) for image in tops if image is not None]
    if any(float(np.std(image)) < 1.0 for image in gray_tops):
        return None

    candidates: list[list[_Candidate | None]] = []
    for top in gray_tops:
        rotations = _rotations(top, rotation_step)
        row: list[_Candidate | None] = []
        for bottom in positions.bottoms:
            window_region = _search_window(
                bottom,
                positions.challenge,
                top.shape[1],
                top.shape[0],
                search_padding,
            )
            if window_region is None:
                row.append(None)
                continue
            window = _crop(screenshot, bounds, window_region)
            if window is None:
                row.append(None)
                continue
            row.append(
                _best_match(
                    rotations,
                    _gray(window),
                    (window_region[0], window_region[1]),
                    threshold,
                )
            )
        candidates.append(row)

    best_order: tuple[int, ...] | None = None
    best_total = float("-inf")
    for order in itertools.permutations(range(len(positions.bottoms))):
        if any(candidates[index][column] is None for index, column in enumerate(order)):
            continue
        total = sum(
            candidates[index][column].score  # type: ignore[union-attr]
            for index, column in enumerate(order)
        )
        if total > best_total:
            best_total = total
            best_order = order

    if best_order is None:
        return None

    matches: list[Match] = []
    for top_index, bottom_index in enumerate(best_order):
        candidate = candidates[top_index][bottom_index]
        assert candidate is not None
        top_region = positions.tops[top_index]
        source = (
            top_region[0] + top_region[2] // 2,
            top_region[1] + top_region[3] // 2,
        )
        matches.append(
            Match(
                top_index=top_index,
                bottom_index=bottom_index,
                score=candidate.score,
                angle=candidate.angle,
                source=source,
                target=candidate.target,
            )
        )
    return tuple(matches)
