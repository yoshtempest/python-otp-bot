"""Serialização e execução dos eventos gravados pelo mímico."""

from __future__ import annotations

from typing import Any

from pynput import keyboard as pynput_keyboard
from pynput import mouse as pynput_mouse


def ignored_key(key: object) -> bool:
    """Teclas de controle do bot não entram na gravação nem na reprodução."""
    return key in (pynput_keyboard.Key.f6, pynput_keyboard.Key.esc)


def serialize_key(key: object) -> dict[str, Any] | None:
    """Converte uma tecla do pynput em JSON simples."""
    if isinstance(key, pynput_keyboard.Key):
        return {"kind": "special", "value": key.name}

    char = getattr(key, "char", None)
    if char is not None:
        return {"kind": "char", "value": char}

    vk = getattr(key, "vk", None)
    if vk is not None:
        return {"kind": "vk", "value": int(vk)}

    return None


def deserialize_key(data: dict[str, Any]) -> object:
    """Reconstrói a tecla a partir do formato salvo."""
    kind = data.get("kind")
    value = data.get("value")
    if kind == "special":
        return pynput_keyboard.Key[value]
    if kind == "vk":
        return pynput_keyboard.KeyCode.from_vk(int(value))
    return pynput_keyboard.KeyCode.from_char(value)


def serialize_button(button: object) -> str:
    """Nome estável do botão do mouse."""
    return getattr(button, "name", str(button))


def deserialize_button(name: str) -> pynput_mouse.Button:
    """Reconstrói o botão do mouse pelo nome salvo."""
    return pynput_mouse.Button[name]


def event_is_ignored(event: dict[str, Any]) -> bool:
    """Indica se o evento usaria F6/ESC (hotkeys do bot)."""
    if event.get("type") != "key":
        return False
    key = event.get("key") or {}
    if key.get("kind") == "special" and key.get("value") in ("f6", "esc"):
        return True
    return False


def execute_event(
    event: dict[str, Any],
    mouse_controller: pynput_mouse.Controller,
    keyboard_controller: pynput_keyboard.Controller,
) -> None:
    """Executa um evento gravado nos controladores do pynput."""
    event_type = event.get("type")

    if event_type in ("move", "click", "scroll"):
        mouse_controller.position = (int(event["x"]), int(event["y"]))

    if event_type == "move":
        return

    if event_type == "click":
        button = deserialize_button(event["button"])
        if event["pressed"]:
            mouse_controller.press(button)
        else:
            mouse_controller.release(button)
        return

    if event_type == "scroll":
        mouse_controller.scroll(int(event["dx"]), int(event["dy"]))
        return

    if event_type == "key":
        if event_is_ignored(event):
            return
        key = deserialize_key(event["key"])
        if event["pressed"]:
            keyboard_controller.press(key)
        else:
            keyboard_controller.release(key)
