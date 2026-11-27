"""Tipos simples usados pela captura e pelo resto do bot."""

from __future__ import annotations

Point = tuple[int, int]
Region = tuple[int, int, int, int]
ColorRange = tuple[tuple[int, int, int], tuple[int, int, int]]
ColorRanges = tuple[ColorRange, ...]
