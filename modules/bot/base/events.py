"""Eventos e montagem."""

from __future__ import annotations

from modules.bot.base.attrs import BotAttrs


class BotEventsBase(BotAttrs):
    mode_config: ModeConfig

    attack_keys: tuple[str, ...]

    capture_points: tuple[tuple[int, int], ...]

    capture_index: int

    capture_next_key_at: float

    capture_next_extra_keys_at: float

    honrado_index: int

    honrado_order: list[int]

    honrado_used_orders: set[tuple[int, ...]]

    honrado_last_order: tuple[int, ...] | None

    honrado_next_key_at: float

    honrado_next_point_at: float

    gatuno_next_combo_at: float

    bobby_next_detect_at: float

    bobby_template: object | None

    bobby_template_warned: bool

    on_event: Callable[[str, object], None] | None
