"""Composição do serviço de calibração."""

from __future__ import annotations

import threading
from typing import Any

import numpy as np

from modules.calibration import load_calibration
from modules.capture.capture import ScreenCapture
from server.calibration_service.actions import ActionsMixin
from server.calibration_service.helpers import CalibrationHelpersMixin
from server.calibration_service.pick import PickMixin
from server.calibration_service.snapshot import SnapshotMixin


class CalibrationService(CalibrationHelpersMixin, SnapshotMixin, PickMixin, ActionsMixin):
    """Mantém as medidas da calibração e executa as seleções na tela."""

    def __init__(self) -> None:
        self.capture = ScreenCapture()
        self.data: dict[str, Any] = load_calibration()
        self.pending_images: dict[str, np.ndarray] = {}
        self._lock = threading.RLock()
        self._operation = threading.Lock()
