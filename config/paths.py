"""Caminhos base do projeto."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
DEBUG_DIR = ROOT / "debug"
