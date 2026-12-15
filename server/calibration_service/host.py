"""Contrato compartilhado pelos mixins do serviço de calibração (tipagem).

``CalibrationService`` combina os mixins; este contrato declara o estado e os
métodos que cada um pode usar dos outros. As implementações reais aparecem
antes deste contrato na ordem de resolução da classe final.
"""

from __future__ import annotations

from typing import Any


class CalibrationHost:
    """Atributos/métodos fornecidos pela composição final."""

    capture: Any
    data: dict[str, Any]
    pending_images: dict[str, Any]
    _lock: Any
    _operation: Any

    @staticmethod
    def _field(key: str) -> dict[str, str]:
        raise NotImplementedError

    @staticmethod
    def _saved_region(value: object) -> tuple[int, int, int, int] | None:
        raise NotImplementedError

    @staticmethod
    def _int(value: object, default: int) -> int:
        raise NotImplementedError

    def _asset_info(self, template: str | None) -> tuple[bool, str | None]:
        raise NotImplementedError

    def _options(self) -> dict[str, bool]:
        raise NotImplementedError

    def _preview(
        self,
        cols: int,
        rows: int,
        options: dict[str, bool],
    ) -> list[str]:
        raise NotImplementedError

    def snapshot(self) -> dict[str, Any]:
        raise NotImplementedError
