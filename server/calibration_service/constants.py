"""Constantes derivadas dos campos."""

from __future__ import annotations

from modules.calibration_ui.fields import FIELDS

TEMPLATE_NAMES = tuple(field["template"] for field in FIELDS if field.get("template") is not None)
