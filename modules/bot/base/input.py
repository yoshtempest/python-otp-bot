"""Controle de entrada."""

from __future__ import annotations

from pynput import mouse as pynput_mouse

from modules.bot.base.attrs import BotAttrs
from modules.bot.modes import BotMode
from modules.capture.capture import Point


class BotInputBase(BotAttrs):
    def toggle(self) -> None:
        raise NotImplementedError

    def _pause(self) -> None:
        raise NotImplementedError

    def _needs_mouse(self) -> bool:
        raise NotImplementedError

    def click(self, point: Point, button: str) -> None:
        raise NotImplementedError

    def _click_pynput(self, point: Point, button: str) -> None:
        raise NotImplementedError

    def move_pointer(self, point: Point) -> None:
        raise NotImplementedError

    def _move_pointer(self, controller: pynput_mouse.Controller, point: Point) -> None:
        raise NotImplementedError

    def press_escape_safely(self) -> None:
        raise NotImplementedError

    def _request_exit(self) -> None:
        raise NotImplementedError

    def _can_work(self) -> bool:
        raise NotImplementedError

    def _is_active(self) -> bool:
        raise NotImplementedError

    def _mode_gate_blocked(self, mode: BotMode | None) -> bool:
        raise NotImplementedError

    def _begin_exclusive(self, mode: BotMode) -> bool:
        raise NotImplementedError

    def _end_exclusive(self, mode: BotMode) -> None:
        raise NotImplementedError

    def _begin_captcha(self) -> bool:
        raise NotImplementedError

    def _end_captcha(self) -> None:
        raise NotImplementedError

    def _start_captcha_audio(self) -> None:
        raise NotImplementedError

    def _stop_captcha_audio(self) -> None:
        raise NotImplementedError

    def _note_captcha_failure(self) -> None:
        raise NotImplementedError

    def _start_background_music(self) -> None:
        raise NotImplementedError

    def _stop_background_music(self) -> None:
        raise NotImplementedError

    def refresh_background_music(self) -> None:
        raise NotImplementedError

    def _set_thread_mode(self, mode: BotMode | None) -> None:
        raise NotImplementedError

    def _get_thread_mode(self) -> BotMode | None:
        raise NotImplementedError


    def _on_enemy_selected(self, position: Point) -> None:
        raise NotImplementedError
