"""Regras do modo Crazy na interface."""

from __future__ import annotations

from typing import Any

import config as cfg
from modules.mimic.crazy import normalize_rules
from server.controller.errors import ControllerError
from server.controller.host import ControllerHost


class CrazyMixin(ControllerHost):
    def crazy_payload(self) -> dict[str, Any]:
        """Regras atuais e limite da interface."""
        with self._lock:
            rules = [dict(rule) for rule in self.crazy_rules]
        return {"rules": rules, "max_rules": int(cfg.CRAZY_RULES_MAX)}

    def set_crazy_rules(self, rules: list[dict[str, Any]]) -> dict[str, Any]:
        """Valida e salva as regras de deslize do Crazy."""
        try:
            normalized = normalize_rules(rules)
        except (TypeError, ValueError) as exc:
            raise ControllerError(str(exc)) from exc
        with self._lock:
            self._ensure_stopped("Não dá para editar o Crazy com o bot em execução.")
            self.crazy_rules = normalized
        return self.state_payload()
