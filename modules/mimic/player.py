"""Reprodução das sequências gravadas pelo mímico."""

from __future__ import annotations

import random
import threading
import time
from collections.abc import Callable
from typing import Any

from pynput import keyboard as pynput_keyboard
from pynput import mouse as pynput_mouse

import config as cfg
from modules.mimic.events import execute_event


class MimicPlayer:
    """Executa os eventos respeitando os atrasos gravados."""

    def __init__(
        self,
        events: list[dict[str, Any]],
        should_continue: Callable[[], bool],
        on_finished: Callable[[bool], None] | None = None,
        loop: bool = False,
        on_event: Callable[[dict[str, Any]], None] | None = None,
        event_processor: Callable[[dict[str, Any], int], list[dict[str, Any]]] | None = None,
        should_pause: Callable[[], bool] | None = None,
    ) -> None:
        self._events = list(events)
        self._should_continue = should_continue
        self._should_pause = should_pause
        self._on_finished = on_finished
        self._on_event = on_event
        self._event_processor = event_processor
        self._loop = bool(loop)
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._target_time = 0.0
        # Teclas/botões que a gravação deixou pressionados neste instante.
        self._held: dict[tuple[str, str], dict[str, Any]] = {}
        self._execute: Callable[[dict[str, Any]], None] = lambda _event: None

    def start(self) -> None:
        """Inicia a reprodução em uma thread separada."""
        if self._thread is not None and self._thread.is_alive():
            return
        self._thread = threading.Thread(
            target=self._run,
            name="mimic-player",
            daemon=True,
        )
        self._thread.start()

    def stop(self, timeout: float | None = None) -> None:
        """Pede para a reprodução parar e espera a thread sair."""
        self._stop.set()
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(
                timeout=cfg.MIMIC_PLAYER_JOIN_TIMEOUT
                if timeout is None
                else timeout
            )

    def _can_continue(self) -> bool:
        return not self._stop.is_set() and self._should_continue()

    def _is_paused(self) -> bool:
        return self._should_pause is not None and bool(self._should_pause())

    def _wait_for_resume(self) -> bool:
        """Aguarda uma pausa de prioridade sem encerrar a reprodução.

        Solta o que estava pressionado, desloca o relógio pelo tempo parado (os
        próximos eventos não saem em rajada) e pressiona de novo ao voltar.
        """
        if not self._is_paused():
            return self._can_continue()
        paused_at = time.perf_counter()
        held = self._release_held()
        while self._is_paused():
            if not self._can_continue():
                return False
            time.sleep(cfg.MIMIC_WAIT_SLICE)
        self._target_time += max(0.0, time.perf_counter() - paused_at)
        if not self._can_continue():
            return False
        for event in held:
            self._perform(event)
        return True

    def _perform(self, event: dict[str, Any]) -> None:
        """Executa o evento e lembra o que ficou pressionado."""
        self._execute(event)
        kind = str(event.get("type"))
        if kind not in ("key", "click"):
            return
        identity = (kind, repr(event.get("key" if kind == "key" else "button")))
        if event.get("pressed"):
            self._held[identity] = event
        else:
            self._held.pop(identity, None)

    def _release_held(self) -> list[dict[str, Any]]:
        """Solta tudo que está pressionado e devolve os eventos originais."""
        held = list(self._held.values())
        self._held.clear()
        for event in held:
            self._execute({**event, "pressed": False})
        return held

    def _wait_target(self) -> bool:
        """Espera o horário do próximo evento, que se desloca nas pausas."""
        while True:
            if not self._wait_for_resume():
                return False
            remaining = self._target_time - time.perf_counter()
            if remaining <= 0:
                return True
            time.sleep(min(remaining, cfg.MIMIC_WAIT_SLICE))

    def _event_delay(self, event: dict[str, Any]) -> float:
        """Atraso do evento, com jitter extra entre uma tecla e outra."""
        delay = float(event.get("delay", 0.0)) / 1000
        if event.get("type") != "key" or not event.get("pressed"):
            return delay
        low = float(cfg.MIMIC_KEY_JITTER_MIN)
        high = float(cfg.MIMIC_KEY_JITTER_MAX)
        if high <= 0 or high < low:
            return delay
        return delay + random.uniform(low, high)

    def _run(self) -> None:
        if not self._events:
            if self._on_finished is not None:
                self._on_finished(True)
            return
        mouse_controller = pynput_mouse.Controller()
        keyboard_controller = pynput_keyboard.Controller()
        self._execute = lambda event: execute_event(
            event, mouse_controller, keyboard_controller
        )
        self._target_time = time.perf_counter()
        finished = False
        loop_index = 0

        try:
            print("\n[Mímico] Reproduzindo sequência...")
            if self._loop:
                print("[Mímico] Loop ativado; F6 para parar.")
            while self._can_continue():
                completed = True
                for event in self._events:
                    if not self._can_continue():
                        completed = False
                        break
                    if not self._wait_for_resume():
                        completed = False
                        break
                    processed = (
                        self._event_processor(event, loop_index)
                        if self._event_processor is not None
                        else [event]
                    )
                    for item in processed:
                        if not self._can_continue():
                            completed = False
                            break
                        if not self._wait_for_resume():
                            completed = False
                            break
                        self._target_time += self._event_delay(item)
                        if not self._wait_target():
                            completed = False
                            break
                        self._perform(item)
                        if self._on_event is not None:
                            self._on_event(item)
                    if not completed:
                        break
                if not completed:
                    break
                if self._loop:
                    loop_index += 1
                    continue
                finished = True
                break
        except Exception as exc:  # noqa: BLE001 - entrada do sistema pode falhar
            print(f"\n[Mímico] Erro na reprodução: {exc}")
        finally:
            try:
                self._release_held()
            except Exception as exc:  # noqa: BLE001 - entrada do sistema pode falhar
                print(f"\n[Mímico] Falha ao soltar as teclas: {exc}")
            if not self._stop.is_set() and self._on_finished is not None:
                self._on_finished(finished)
            elif not finished:
                print("[Mímico] Reprodução interrompida.")
