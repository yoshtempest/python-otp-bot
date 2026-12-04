"""Estado compartilhado entre a API HTTP/WebSocket e o bot em execução."""

from __future__ import annotations

import asyncio
import contextlib
import json
import sys
import threading
from pathlib import Path
from typing import Any

import config as cfg
from bot import Bot
from modules.attack_keys import normalize_keys
from modules.bot.modes import DEFAULT_MODE, BotMode, ModeConfig, available_modes, mode_config
from modules.calibration import apply_to_config
from server.calibration_service import CalibrationService
from server.desktop import hide_browser, pick_mouse_point, restore_window
from server.overlay import ThreadedOverlay


class ControllerError(Exception):
    """Erro esperado de uma ação da interface (modo inválido, bot rodando...)."""


class AppController:
    """Guarda as escolhas da tela, executa o bot e publica o log em tempo real."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._clients: set[asyncio.Queue[dict[str, Any]]] = set()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._last_status: dict[str, Any] | None = None
        self._picking_point = False
        self._console = sys.stdout

        self.modes: list[ModeConfig] = available_modes()
        self.selected_mode: BotMode = DEFAULT_MODE
        self.attack_keys: list[str] = normalize_keys(cfg.ATTACK_KEYS)
        self.capture_points: list[tuple[int, int]] = self._load_capture_points()

        self.bot: Bot | None = None
        self.thread: threading.Thread | None = None
        self.overlay = ThreadedOverlay()
        self.calibration = CalibrationService()

    # ------------------------------------------------------------- estado
    def state_payload(self) -> dict[str, Any]:
        """Monta o retrato enviado a cada atualização da interface."""
        with self._lock:
            running = self.thread is not None and self.thread.is_alive()
            active = bool(self.bot is not None and self.bot.running.is_set())
            paused = running and not active
            if not running:
                status_text = "Parado."
            elif active:
                status_text = "Ativo — F6 pausa."
            else:
                status_text = "Pausado — F6 retoma."

            return {
                "modes": [
                    {
                        "key": mode.key.value,
                        "label": mode.label,
                        "description": mode.description,
                        "capabilities": {
                            "mouse": mode.uses_mouse,
                            "clicks": mode.uses_clicks,
                            "loot": mode.uses_loot,
                            "death": mode.detect_death,
                            "target": mode.show_target,
                        },
                    }
                    for mode in self.modes
                ],
                "selected_mode": self.selected_mode.value,
                "attack_keys": list(self.attack_keys),
                "capture_points": [list(point) for point in self.capture_points],
                "capture_points_max": int(cfg.CAPTURE_POINTS_MAX),
                "capture_points_file": str(cfg.CAPTURE_POINTS_FILE),
                "status": {
                    "running": running,
                    "active": active,
                    "paused": paused,
                    "text": status_text,
                },
                "calibration": self.calibration.summary(),
            }

    # ------------------------------------------------------------- eventos
    def attach_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        """Guarda o loop do uvicorn para publicar eventos de outras threads."""
        self._loop = loop

    async def subscribe(self) -> asyncio.Queue[dict[str, Any]]:
        """Cria uma fila de mensagens para um cliente WebSocket."""
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self._clients.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[dict[str, Any]]) -> None:
        """Remove a fila quando o navegador desconecta."""
        self._clients.discard(queue)

    def broadcast(self, message: dict[str, Any]) -> None:
        """Publica para todos os clientes (deve rodar no loop do servidor)."""
        for queue in list(self._clients):
            queue.put_nowait(message)

    def publish(self, message: dict[str, Any]) -> None:
        """Versão segura para chamar de qualquer thread (bot, Tk, requests)."""
        loop = self._loop
        if loop is None or loop.is_closed():
            return
        with contextlib.suppress(RuntimeError):
            loop.call_soon_threadsafe(self.broadcast, message)

    def log(self, text: str, echo: bool = False) -> None:
        """Envia texto ao log da interface e, opcionalmente, ao terminal."""
        if echo:
            with contextlib.suppress(Exception):
                self._console.write(text)
                self._console.flush()
        self.publish({"type": "log", "text": text})

    async def watch_status(self) -> None:
        """Reenvia o estado quando o bot muda por F6/ESC, sem polling da tela."""
        while True:
            await asyncio.sleep(0.75)
            message = {"type": "status", "state": self.state_payload()}
            if message != self._last_status:
                self._last_status = message
                self.broadcast(message)

    # ------------------------------------------------------------- escolhas
    def set_mode(self, mode: str) -> dict[str, Any]:
        """Troca o modo do próximo bot."""
        try:
            value = BotMode(mode)
        except ValueError as exc:
            raise ControllerError("Escolha um tipo de bot válido.") from exc
        with self._lock:
            self._ensure_stopped("Não dá para trocar o modo com o bot em execução.")
            self.selected_mode = value
        return self.state_payload()

    def set_attack_keys(self, keys: list[str]) -> dict[str, Any]:
        """Substitui a lista de teclas de ataque da próxima execução."""
        normalized = normalize_keys(keys)
        if not normalized:
            raise ControllerError("Informe pelo menos uma tecla de ataque.")
        with self._lock:
            self._ensure_stopped("Não dá para editar as teclas com o bot em execução.")
            self.attack_keys = normalized
        return self.state_payload()

    # ------------------------------------------------------------- pontos
    def pick_capture_point(self) -> dict[str, Any]:
        """Esconde o navegador e registra o próximo clique esquerdo na tela."""
        with self._lock:
            self._ensure_stopped("Pare o bot antes de adicionar um ponto.")
            if len(self.capture_points) >= int(cfg.CAPTURE_POINTS_MAX):
                raise ControllerError(
                    f"Limite de {cfg.CAPTURE_POINTS_MAX} pontos atingido."
                )
            if self._picking_point:
                raise ControllerError("Já existe uma captura de ponto em andamento.")
            self._picking_point = True

        hwnd = hide_browser()
        try:
            point = pick_mouse_point()
        finally:
            restore_window(hwnd)
            with self._lock:
                self._picking_point = False

        if point is None:
            raise ControllerError("Nenhum clique foi registrado. Tente novamente.")

        with self._lock:
            self.capture_points.append(point)
            self._save_capture_points()
        self.log(
            f"[Capture] Ponto adicionado: ({point[0]}, {point[1]})\n"
        )
        return self.state_payload()

    def remove_capture_point(self, index: int) -> dict[str, Any]:
        """Remove um ponto pelo índice exibido na lista."""
        with self._lock:
            self._ensure_stopped("Pare o bot antes de remover um ponto.")
            if not 0 <= index < len(self.capture_points):
                raise ControllerError("Ponto inválido.")
            removed = self.capture_points.pop(index)
            self._save_capture_points()
        self.log(f"[Capture] Ponto removido: ({removed[0]}, {removed[1]})\n")
        return self.state_payload()

    # ------------------------------------------------------------- bot
    def start(self) -> dict[str, Any]:
        """Cria o objeto Bot e inicia a thread de execução."""
        with self._lock:
            if self.thread is not None and self.thread.is_alive():
                raise ControllerError("O bot já está em execução.")
            mode = self.selected_mode
            config = mode_config(mode)
            # O assistente do BobbyFischer pode ter gravado calibration.json em
            # outro processo; relê o arquivo para o bot já nascer com as medidas.
            apply_to_config(cfg)
            bot = Bot(
                mode=mode,
                attack_keys=tuple(self.attack_keys),
                capture_points=tuple(self.capture_points),
            )
            bot.on_event = self._on_bot_event
            self.bot = bot
            if config.show_target:
                self.overlay.start()
            self.thread = threading.Thread(
                target=self._run_bot,
                args=(bot,),
                name="otp-bot",
                daemon=True,
            )
            self.log(f"\n--- {config.label} ---\n")

        self.thread.start()
        self.publish({"type": "status", "state": self.state_payload()})
        return self.state_payload()

    def toggle(self) -> dict[str, Any]:
        """Liga/pausa o bot, equivalente a pressionar F6."""
        with self._lock:
            bot = self.bot
            alive = self.thread is not None and self.thread.is_alive()
        if bot is None or not alive:
            raise ControllerError("Inicie o bot antes de ativar/pausar.")
        bot.toggle()
        self.publish({"type": "status", "state": self.state_payload()})
        return self.state_payload()

    def stop(self) -> dict[str, Any]:
        """Pede ao bot para encerrar e esconde o marcador do alvo."""
        self.overlay.hide()
        with self._lock:
            bot = self.bot
            if bot is not None:
                bot.running.clear()
                bot.shutdown.set()
        self.publish({"type": "status", "state": self.state_payload()})
        return self.state_payload()

    def shutdown(self) -> None:
        """Encerra a thread do bot e o marcador quando o servidor fecha."""
        self.stop()
        thread = self.thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=2.0)
        self.overlay.close()

    def _run_bot(self, bot: Bot) -> None:
        """Executa o loop do bot e mantém a interface informada."""
        try:
            bot.run()
        except Exception as exc:  # noqa: BLE001 - erro do bot não derruba a API
            print(f"\nErro no bot: {exc}\n")
        finally:
            self.overlay.hide()
            self.publish({"type": "status", "state": self.state_payload()})

    def _on_bot_event(self, name: str, payload: object) -> None:
        """Recebe eventos do bot e repassa ao marcador e ao navegador."""
        if isinstance(payload, tuple) and len(payload) == 2:
            killed = name == "enemy_killed"
            self.overlay.show((int(payload[0]), int(payload[1])), killed=killed)
            self.publish(
                {
                    "type": "target",
                    "killed": killed,
                    "position": [int(payload[0]), int(payload[1])],
                }
            )

    # ------------------------------------------------------------- internos
    def _ensure_stopped(self, message: str) -> None:
        if self.thread is not None and self.thread.is_alive():
            raise ControllerError(message)

    def _capture_points_path(self) -> Path:
        return Path(cfg.CAPTURE_POINTS_FILE)

    def _load_capture_points(self) -> list[tuple[int, int]]:
        path = self._capture_points_path()
        if not path.is_file():
            return []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001 - arquivo pode estar corrompido
            return []
        points: list[tuple[int, int]] = []
        if isinstance(data, list):
            for item in data:
                if (
                    isinstance(item, (list, tuple))
                    and len(item) == 2
                    and all(isinstance(number, int) for number in item)
                ):
                    points.append((int(item[0]), int(item[1])))
                if len(points) >= int(cfg.CAPTURE_POINTS_MAX):
                    break
        return points

    def _save_capture_points(self) -> None:
        path = self._capture_points_path()
        try:
            path.write_text(
                json.dumps(self.capture_points, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception as exc:  # noqa: BLE001 - persistência é best-effort
            self.log(f"[Capture] Falha ao salvar pontos: {exc}\n")
