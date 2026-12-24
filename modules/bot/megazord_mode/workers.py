"""Threads auxiliares do Megazord: Honrado, monitor de WASD e Gatuno."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable

import config as cfg
from modules.bot.base import BotBase
from modules.bot.modes import BotMode


class MegazordWorkersMixin(BotBase):
    """Executa O mais honrado e dispara rajadas de 10s do Gatuno."""

    def _megazord_stopping(self) -> bool:
        stop = self._megazord_stop_event
        return stop is None or stop.is_set()

    def _megazord_spawn(self, target: Callable[[], None], name: str) -> threading.Thread:
        def runner() -> None:
            self._set_thread_mode(BotMode.MEGAZORD)
            target()

        thread = threading.Thread(target=runner, name=name, daemon=True)
        thread.start()
        return thread

    def _megazord_start_workers(self) -> None:
        """Sobe o loop do Honrado e o monitor de silêncio de WASD."""
        stop = threading.Event()
        with self._megazord_lock:
            if self._megazord_stop_event is not None:
                return
            self._megazord_stop_event = stop
            self._megazord_last_wasd_at = time.monotonic()
            self._megazord_gap_armed = True
            self._megazord_gatuno_active = False
            self._megazord_threads = []

        threads = [
            self._megazord_spawn(self._megazord_honrado_loop, "megazord-honrado"),
            self._megazord_spawn(self._megazord_gap_monitor, "megazord-gap"),
        ]
        with self._megazord_lock:
            self._megazord_threads.extend(threads)

    def _megazord_stop_workers(self) -> None:
        """Pede para as threads auxiliares pararem e espera por elas."""
        with self._megazord_lock:
            stop = self._megazord_stop_event
            self._megazord_stop_event = None
            threads = list(self._megazord_threads)
            self._megazord_threads = []
            self._megazord_gatuno_active = False
        if stop is not None:
            stop.set()

        current = threading.current_thread()
        for thread in threads:
            if thread is not current and thread.is_alive():
                thread.join(timeout=1.0)

    def _megazord_honrado_loop(self) -> None:
        """Mantém o ciclo de O mais honrado rodando junto com o Mímico."""
        while self._is_active() and not self._megazord_stopping():
            if not self._mode_gate_blocked(BotMode.MEGAZORD):
                try:
                    self._handle_honrado()
                except Exception as exc:  # noqa: BLE001 - thread auxiliar não derruba o bot
                    print(f"\n[Megazord] Erro no O mais honrado: {exc}")
                    return
            time.sleep(cfg.MEGAZORD_TICK_SECONDS)

    def _megazord_gap_monitor(self) -> None:
        """Dispara o Gatuno uma vez a cada intervalo de 5s sem WASD."""
        gap = float(cfg.MEGAZORD_GATUNO_GAP_SECONDS)
        while self._is_active() and not self._megazord_stopping():
            if self._mode_gate_blocked(BotMode.MEGAZORD):
                time.sleep(cfg.MEGAZORD_TICK_SECONDS)
                continue
            now = time.monotonic()
            with self._megazord_lock:
                armed = self._megazord_gap_armed
                last = self._megazord_last_wasd_at
                trigger = armed and now - last >= gap
                if trigger:
                    self._megazord_gap_armed = False
            if trigger:
                print(
                    f"\n[Megazord] {gap:g}s sem W/A/S/D na gravação; "
                    f"rodando o Gatuno por {cfg.MEGAZORD_GATUNO_BURST_SECONDS:g}s."
                )
                self._megazord_start_gatuno()
            time.sleep(cfg.MEGAZORD_TICK_SECONDS)

    def _megazord_on_event(self, event: dict[str, object]) -> None:
        """Rearma o Gatuno quando a gravação pressiona W, A, S ou D."""
        if event.get("type") != "key" or not event.get("pressed"):
            return
        data = event.get("key") or {}
        if not isinstance(data, dict) or data.get("kind") != "char":
            return
        value = str(data.get("value", "")).lower()
        if value not in cfg.MEGAZORD_WASD_KEYS:
            return
        with self._megazord_lock:
            self._megazord_last_wasd_at = time.monotonic()
            self._megazord_gap_armed = True

    def _megazord_start_gatuno(self) -> None:
        """Inicia uma rajada do Gatuno, se nenhuma estiver ativa."""
        if self._megazord_stopping():
            return
        with self._megazord_lock:
            if self._megazord_gatuno_active:
                return
            self._megazord_gatuno_active = True
        thread = self._megazord_spawn(self._megazord_gatuno_burst, "megazord-gatuno")
        with self._megazord_lock:
            self._megazord_threads.append(thread)

    def _megazord_gatuno_burst(self) -> None:
        """Roda o ciclo do Gatuno por 10s e para."""
        try:
            self.gatuno_next_combo_at = 0.0
            end = time.monotonic() + float(cfg.MEGAZORD_GATUNO_BURST_SECONDS)
            while (
                self._is_active()
                and not self._megazord_stopping()
                and time.monotonic() < end
            ):
                if not self._mode_gate_blocked(BotMode.MEGAZORD):
                    self._gatuno_tick()
                time.sleep(cfg.MEGAZORD_TICK_SECONDS)
        except Exception as exc:  # noqa: BLE001 - thread auxiliar não derruba o bot
            print(f"\n[Megazord] Erro no Gatuno: {exc}")
        finally:
            with self._megazord_lock:
                self._megazord_gatuno_active = False
            print("\n[Megazord] Rajada do Gatuno encerrada.")
