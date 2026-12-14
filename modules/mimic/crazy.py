"""Regras do Crazy: inversão de WASD por volta e teclas extras aleatórias."""

from __future__ import annotations

import random
from typing import Any

import config as cfg


def _normalize_key(value: object) -> str:
    text = str(value).strip()
    return text.lower() if len(text) == 1 and text.isalpha() else text


def normalize_rules(rules: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    """Valida a lista de regras vinda da interface."""
    if rules is None:
        return []
    if not isinstance(rules, list):
        raise TypeError("As regras do Crazy devem ser uma lista.")

    result: list[dict[str, Any]] = []
    for item in rules:
        if not isinstance(item, dict):
            raise TypeError("Regra do Crazy inválida.")
        trigger = _normalize_key(item.get("trigger", ""))
        extra = _normalize_key(item.get("extra", ""))
        try:
            chance = float(item.get("chance", 0))
        except (TypeError, ValueError) as exc:
            raise ValueError("Porcentagem do Crazy inválida.") from exc
        if not trigger or not extra:
            raise ValueError("Informe a tecla gatilho e a tecla extra.")
        if not 0 <= chance <= 100:
            raise ValueError("A porcentagem deve ficar entre 0 e 100.")
        result.append({"trigger": trigger, "extra": extra, "chance": chance})

    if len(result) > int(cfg.CRAZY_RULES_MAX):
        raise ValueError(f"Máximo de {cfg.CRAZY_RULES_MAX} regras.")
    return result


class CrazyTransform:
    """Transforma eventos do Mímico em deslizes e extras."""

    def __init__(self, rules: list[dict[str, Any]], swap: dict[str, str] | None = None) -> None:
        self._rules = normalize_rules(rules)
        self._swap = dict(swap or cfg.CRAZY_WASD_SWAP)

    def __call__(self, event: dict[str, Any], loop_index: int) -> list[dict[str, Any]]:
        inverted = loop_index % 2 == 1
        output = [self._invert(event) if inverted else event]

        if event.get("type") == "key" and event.get("pressed"):
            value = self._key_value(event)
            for rule in self._rules:
                if rule["trigger"] != value:
                    continue
                if random.random() * 100 >= float(rule["chance"]):
                    continue
                output.append(
                    self._key_event(
                        str(rule["extra"]),
                        pressed=True,
                        delay=random.uniform(
                            cfg.CRAZY_EXTRA_DELAY_MIN,
                            cfg.CRAZY_EXTRA_DELAY_MAX,
                        ) * 1000,
                    )
                )
                output.append(
                    self._key_event(
                        str(rule["extra"]),
                        pressed=False,
                        delay=random.uniform(
                            cfg.CRAZY_EXTRA_RELEASE_MIN,
                            cfg.CRAZY_EXTRA_RELEASE_MAX,
                        ) * 1000,
                    )
                )
        return output

    def _invert(self, event: dict[str, Any]) -> dict[str, Any]:
        if event.get("type") != "key":
            return event
        key = event.get("key") or {}
        if key.get("kind") != "char":
            return event
        value = str(key.get("value", ""))
        swapped = self._swap.get(value.lower())
        if swapped is None:
            return event
        if value.isupper():
            swapped = swapped.upper()
        return {**event, "key": {**key, "value": swapped}}

    @staticmethod
    def _key_value(event: dict[str, Any]) -> str:
        key = event.get("key") or {}
        return str(key.get("value", "")).lower()

    @staticmethod
    def _key_event(value: str, pressed: bool, delay: float) -> dict[str, Any]:
        kind = "char" if len(value) == 1 else "special"
        return {
            "type": "key",
            "delay": delay,
            "key": {"kind": kind, "value": value},
            "pressed": pressed,
        }
