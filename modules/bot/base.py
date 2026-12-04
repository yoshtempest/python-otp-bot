"""Base compartilhada pelos mixins que compõem o Bot.

Não executa nada: apenas declara atributos e assinaturas para que cada parte
possa chamar as outras com tipagem e sem importações circulares.
"""

from __future__ import annotations

import threading
from collections.abc import Callable

from pynput import keyboard as pynput_keyboard
from pynput import mouse as pynput_mouse

from modules.bot.modes import BotMode, ModeConfig
from modules.bot.states import State
from modules.capture.capture import Point, ScreenCapture
from modules.combat import CombatController
from modules.death.detector import DeathDetector
from modules.loot.collector import LootCollector
from modules.loot.detector import LootDetector, LootPanel
from modules.tracker.tracker import MouseTracker


class BotBase:
    """Contrato de atributos e métodos usado por todos os mixins."""

    running: threading.Event
    shutdown: threading.Event
    state: State
    mode: BotMode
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

    _panel: LootPanel | None
    _mouse_before_loot: Point | None
    _target_mark_position: Point | None
    _hotkeys: pynput_keyboard.GlobalHotKeys | None
    _suppress_exit_until: float

    capture: ScreenCapture
    tracker: MouseTracker
    death: DeathDetector
    detector: LootDetector
    combat: CombatController
    collector: LootCollector

    def _emit_event(self, name: str, payload: object = None) -> None:
        """Avisa a interface sobre algo que aconteceu, sem depender dela."""
        if self.on_event is None:
            return
        try:
            self.on_event(name, payload)
        except Exception as exc:  # noqa: BLE001 - a interface nunca para o bot
            print(f"[interface] evento {name} falhou: {exc}")

    #montagem
    def _configure_pyautogui(self) -> None:
        """Aplica pausa e fail-safe do PyAutoGUI a partir do config."""
        raise NotImplementedError

    def _build_all(self) -> None:
        """Cria todos os componentes usados pelo bot."""
        raise NotImplementedError

    #controle de entrada
    def toggle(self) -> None:
        """Liga ou pausa o bot (tecla F6)."""
        raise NotImplementedError

    def _pause(self) -> None:
        """Pausa o bot e avisa o usuário no log."""
        raise NotImplementedError

    def click(self, point: Point, button: str) -> None:
        """Envia um clique sintético, se o modo permitir."""
        raise NotImplementedError

    def _click_pynput(self, point: Point, button: str) -> None:
        """Envia o clique usando o backend pynput."""
        raise NotImplementedError

    def move_pointer(self, point: Point) -> None:
        """Move o cursor para um ponto em pixels reais, sem clicar."""
        raise NotImplementedError

    def _move_pointer(self, controller: pynput_mouse.Controller, point: Point) -> None:
        """Move o cursor e compensa diferenças de DPI antes do clique."""
        raise NotImplementedError

    def press_escape_safely(self) -> None:
        """Tenta pressionar ESC para fechar chat ou campo de texto."""
        raise NotImplementedError

    def _request_exit(self) -> None:
        """Marca o encerramento do programa (tecla ESC)."""
        raise NotImplementedError

    def _can_work(self) -> bool:
        """Indica se o bot está ativo e pode agir."""
        raise NotImplementedError

    def _on_enemy_selected(self, position: Point) -> None:
        """Valida o clique do usuário e arma a detecção de morte."""
        raise NotImplementedError

    #ciclo de vida
    def run(self) -> None:
        """Inicia os listeners e mantém o loop principal até o usuário sair."""
        raise NotImplementedError

    def _start_listeners(self) -> None:
        """Registra F6, ESC e o listener de cliques do mouse."""
        raise NotImplementedError

    def _stop_listeners(self) -> None:
        """Remove os listeners para não deixar teclas presas."""
        raise NotImplementedError

    def _print_instructions(self) -> None:
        """Mostra no console como usar o modo escolhido."""
        raise NotImplementedError

    def _warn_calibration(self) -> None:
        """Avisa quando falta algum exemplo de imagem em assets/."""
        raise NotImplementedError

    def _main_loop(self) -> None:
        """Repete o passo atual até o usuário pedir para sair."""
        raise NotImplementedError

    #máquina de estados
    def _step(self) -> None:
        """Executa o tratador correspondente ao estado atual."""
        raise NotImplementedError

    def _handle_combat(self) -> None:
        """Envia as teclas de ataque e verifica se o alvo morreu."""
        raise NotImplementedError

    def resolve_attack_keys(self) -> tuple[str, ...]:
        """Teclas válidas agora, consultadas a cada disparo do combate."""
        raise NotImplementedError

    def _track_enemy_movement(self, bar_visible: bool | None) -> None:
        """Corrige a posição do alvo pelo movimento da barra."""
        raise NotImplementedError

    def _handle_open_loot(self) -> None:
        """Abre o cadáver e procura o painel de loot."""
        raise NotImplementedError

    def _handle_collect(self) -> None:
        """Coleta um item por vez enquanto o painel estiver aberto."""
        raise NotImplementedError

    def _handle_close(self) -> None:
        """Fecha o painel e avisa que a coleta terminou."""
        raise NotImplementedError

    def _handle_capture(self) -> None:
        """Executa um passo do modo Capture."""
        raise NotImplementedError

    def _handle_honrado(self) -> None:
        """Executa um passo do modo O mais honrado."""
        raise NotImplementedError

    def _handle_gatuno(self) -> None:
        """Executa um passo do modo Gatuno."""
        raise NotImplementedError

    def _gatuno_tick(self) -> None:
        """Executa um passo do Gatuno (também usado pelo BobbyFischer)."""
        raise NotImplementedError

    def _handle_bobby(self) -> None:
        """Executa um passo do modo BobbyFischer."""
        raise NotImplementedError

    #fluxo do loot
    def _open_loot(self) -> None:
        """Valida a posição, abre o loot e muda para o estado de coleta."""
        raise NotImplementedError

    def _prepare_loot(self) -> None:
        """Prepara o mouse e bloqueia novos cliques do usuário."""
        raise NotImplementedError

    def _open_panel(self, position: Point) -> LootPanel | None:
        """Clica no cadáver e espera o painel aparecer."""
        raise NotImplementedError

    def _retry_point(self, position: Point, offset: tuple[int, int]) -> Point:
        """Calcula um ponto próximo ao cadáver para nova tentativa."""
        raise NotImplementedError

    def _clickable(self, point: Point) -> bool:
        """Bloqueia cliques fora da área do jogo ou sobre a interface."""
        raise NotImplementedError

    def _finish_loot(self) -> None:
        """Encerra a coleta e volta ao combate."""
        raise NotImplementedError

    def _return_to_combat(
        self, message: str | None = None, *, clear_position: bool = True
    ) -> None:
        """Restaura o mouse e volta ao estado de combate."""
        raise NotImplementedError

    def _restore_mouse(self) -> None:
        """Devolve o cursor à posição anterior ao loot."""
        raise NotImplementedError
