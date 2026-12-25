"""Entrada global: hotkeys, cliques sintéticos e ESC seguro."""

from __future__ import annotations

import time

import keyboard as keyboard_lib
import pyautogui
from pynput import mouse as pynput_mouse
from pynput.mouse import Button, Controller

import config as cfg
from modules.bot.base import BotBase
from modules.bot.modes import BotMode, mode_config
from modules.bot.states import State
from modules.capture.capture import Point
from modules.music import MUSIC
from modules.profile import PROFILE
from modules.sounds import SOUNDS


class InputMixin(BotBase):
    """Lida com F6/ESC, cliques injetados e eventos de seleção do usuário."""

    def toggle(self) -> None:
        """Liga ou pausa o bot (tecla F6)."""
        if self.running.is_set():
            self._pause()
            SOUNDS.play_bot_off()
            print("\nBOT DESATIVADO")
            return

        if BotMode.HONRADO in self.active_modes:
            self.honrado_index = 0
            self.honrado_order = []
            self.honrado_next_key_at = 0.0
            self.honrado_next_point_at = 0.0
        if self.active_modes & {
            BotMode.GATUNO,
            BotMode.BOBBY_FISCHER,
            BotMode.MEGAZORD,
        }:
            self.gatuno_next_combo_at = 0.0
            self.gatuno_enemy_seen_at = 0.0
            self.gatuno_enemy_alert_after = 0.0
        if BotMode.BOBBY_FISCHER in self.active_modes:
            self.bobby_next_detect_at = 0.0
            self.bobby_captcha_captured = False
            self.bobby_template_warned = False
            self._stop_captcha_audio()
        if BotMode.MIMIC in self.active_modes:
            self._mimic_started = False
        if BotMode.CRAZY in self.active_modes:
            self._crazy_started = False
        if BotMode.MEGAZORD in self.active_modes:
            self._megazord_started = False
        if BotMode.ZA_WARUDO in self.active_modes:
            self.za_warudo_missing_warned = False
            self._za_warudo_schedule_next()

        if BotMode.FULANO in self.active_modes:
            self._fulano_reset()
        if BotMode.HUNTER in self.active_modes:
            self._hunter_reset()
        if self._primary_mode is not None:
            if self.state is not State.COMBAT:
                self._finish_loot()
            self.state = State.COMBAT
        else:
            self.state = State.IDLE

        if self._needs_mouse():
            self.tracker.set_enabled(True)
        self.running.set()
        PROFILE.tick(True)
        SOUNDS.play_bot_on()
        self._start_background_music()
        self.combat.resume()
        print("\nBOT ATIVADO")

    def _needs_mouse(self) -> bool:
        """True quando algum modo selecionado usa o rastreador de cliques."""
        return any(mode_config(mode).uses_mouse for mode in self.modes)

    def _pause(self) -> None:
        """Pausa o bot e avisa o usuário no log."""
        self.running.clear()
        PROFILE.tick(False)
        self._stop_captcha_audio()
        self._stop_background_music()
        with self._gate:
            self._exclusive_mode = None
            self._captcha_active = False
            self._captcha_pending = False
            self._gate.notify_all()
        if self._needs_mouse():
            self.tracker.set_enabled(False)
        self._mimic_stop()
        self._crazy_stop()
        self._megazord_stop()

    def click(self, point: Point, button: str) -> None:
        """Clique sintético; o tracker ignora o evento gerado por ele."""
        if not self.mode_config.uses_clicks:
            return
        if cfg.VERBOSE_CLICKS:
            print(
                f"[Mouse] movendo para ({point[0]}, {point[1]}) e clicando "
                f"{button} via {cfg.MOUSE_BACKEND}."
            )
        try:
            with self.tracker.ignore_synthetic_clicks(point, button):
                if cfg.MOUSE_BACKEND == "pynput":
                    self._click_pynput(point, button)
                else:
                    pyautogui.click(point[0], point[1], button=button)
        except pyautogui.FailSafeException:
            self._pause()
            print("\nClique abortado pelo fail-safe do PyAutoGUI.")
        except Exception as exc:  # noqa: BLE001 - qualquer backend pode falhar
            print(f"\nErro ao enviar clique: {exc}")
        else:
            if cfg.VERBOSE_CLICKS:
                print(
                    f"[Mouse] clique {button} enviado em ({point[0]}, {point[1]})."
                )

    def _click_pynput(self, point: Point, button: str) -> None:
        """Envia o clique usando o backend pynput."""
        target = pynput_mouse.Button.left if button == "left" else pynput_mouse.Button.right
        controller = pynput_mouse.Controller()
        self._move_pointer(controller, point)
        controller.press(target)
        time.sleep(cfg.MOUSE_HOLD_SECONDS)
        controller.release(target)

    def move_pointer(self, point: Point) -> None:
        """Move o cursor para um ponto em pixels reais, sem clicar."""
        self._move_pointer(pynput_mouse.Controller(), point)

    def _move_pointer(self, controller: Controller, point: Point) -> None:
        """Coloca o cursor na coordenada absoluta salva pela calibração.

        ``controller.move(dx, dy)`` é RELATIVO: soma um deslocamento à posição
        atual. Para ir a um ponto da tela, use ``controller.position`` (equivalente
        ao SetCursorPos do Windows), que recebe x/y absolutos em pixels reais.
        """
        target_x, target_y = int(point[0]), int(point[1])
        positions = [
            (target_x, target_y),
            (target_x, target_y),
            (target_x, target_y),
        ]

        for x, y in positions:
            # Vai até a posição marcada e clica uma vez.
            controller.position = (x, y)
            controller.click(Button.right)
            time.sleep(0.05)

            # Vai 35px à direita e 30px acima.
            controller.position = (x + 30, y - 30)
            controller.click(Button.right, count=5)
            time.sleep(0.05)

    def _pointer_reached(
        self, controller: pynput_mouse.Controller, target_x: int, target_y: int
    ) -> bool:
        """Confere se o pynput chegou perto do ponto pedido."""
        actual = controller.position
        if actual is None:
            return True
        return (
            abs(target_x - int(actual[0])) <= 2
            and abs(target_y - int(actual[1])) <= 2
        )

    def press_escape_safely(self) -> None:
        """ESC do jogo não pode encerrar o bot (é o hotkey global de saída)."""
        self._suppress_exit_until = time.monotonic() + 0.4
        try:
            keyboard_lib.send("esc")
        except Exception as exc:  # noqa: BLE001 - biblioteca de teclado pode falhar
            print(f"Falha ao enviar ESC para o jogo: {exc}")

    def _request_exit(self) -> None:
        """Marca o encerramento do programa (tecla ESC)."""
        if time.monotonic() < self._suppress_exit_until:
            return
        self.shutdown.set()

    def _is_active(self) -> bool:
        """Bot ligado e sem pedido de encerramento (ignora o portão de modos)."""
        return self.running.is_set() and not self.shutdown.is_set()

    def _set_thread_mode(self, mode: BotMode | None) -> None:
        """Guarda o modo dono da thread atual para o portão de prioridade."""
        self._thread_mode.value = mode

    def _get_thread_mode(self) -> BotMode | None:
        return getattr(self._thread_mode, "value", None)

    def _mode_gate_blocked(self, mode: BotMode | None) -> bool:
        """True quando o portão pede para este modo ficar em espera.

        O captcha tem prioridade total: enquanto está pendente ou sendo
        resolvido, todos ficam bloqueados, exceto o próprio BobbyFischer.
        Durante uma ação exclusiva (ex.: Za warudo), os outros modos esperam.
        """
        with self._gate:
            if self._captcha_pending or self._captcha_active:
                return mode is not BotMode.BOBBY_FISCHER
            if self._exclusive_mode is not None:
                return mode != self._exclusive_mode
            return False

    def _begin_exclusive(self, mode: BotMode) -> bool:
        """Reserva os outros modos para uma ação exclusiva deste modo."""
        with self._gate:
            if self._captcha_pending or self._captcha_active:
                return False
            if self._exclusive_mode is not None and self._exclusive_mode != mode:
                return False
            self._exclusive_mode = mode
            return True

    def _end_exclusive(self, mode: BotMode) -> None:
        """Libera a ação exclusiva e acorda quem estiver esperando."""
        with self._gate:
            if self._exclusive_mode == mode:
                self._exclusive_mode = None
                self._gate.notify_all()

    def _begin_captcha(self) -> bool:
        """Assume prioridade máxima e espera ações exclusivas terminarem."""
        with self._gate:
            if not self._is_active():
                return False
            self._captcha_pending = True
            self._gate.notify_all()
            try:
                deadline = time.monotonic() + 2.0
                while self._exclusive_mode is not None:
                    if not self._is_active():
                        return False
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        return False
                    self._gate.wait(timeout=min(0.05, remaining))
                if not self._is_active():
                    return False
                self._captcha_active = True
                return True
            finally:
                self._captcha_pending = False
                self._gate.notify_all()

    def _end_captcha(self) -> None:
        """Encerra a prioridade do captcha e retoma os outros modos."""
        with self._gate:
            self._captcha_active = False
            self._captcha_pending = False
            self._gate.notify_all()

    def _start_captcha_audio(self) -> None:
        """Toca o tema do captcha e marca o início da tentativa."""
        if self._bobby_captcha_music:
            return
        self._bobby_captcha_music = True
        self._bobby_captcha_started_at = time.monotonic()
        self._bobby_captcha_failure_sounded = False
        SOUNDS.start_captcha_theme()

    def _stop_captcha_audio(self) -> None:
        """Interrompe o tema do captcha e limpa o estado da tentativa."""
        was_playing = self._bobby_captcha_music
        self._bobby_captcha_music = False
        self._bobby_captcha_started_at = 0.0
        self._bobby_captcha_failure_sounded = False
        if was_playing:
            SOUNDS.stop_captcha_theme()

    def _note_captcha_failure(self) -> None:
        """Toca 'Gomen Yamanai' após 20s sem resolver o mesmo captcha."""
        if not self._bobby_captcha_music or self._bobby_captcha_failure_sounded:
            return
        threshold = max(0.0, float(cfg.SOUND_CAPTCHA_FAILURE_SECONDS))
        if time.monotonic() - self._bobby_captcha_started_at < threshold:
            return
        self._bobby_captcha_failure_sounded = True
        SOUNDS.play_captcha_failed()

    def _start_background_music(self) -> None:
        """Toca em loop a música escolhida pelo usuário, se houver."""
        path = MUSIC.configured_path()
        if path is None:
            SOUNDS.stop_background_music()
            return
        SOUNDS.start_background_music(str(path))

    def _stop_background_music(self) -> None:
        SOUNDS.stop_background_music()

    def refresh_background_music(self) -> None:
        """Aplica a música atual: troca/para já ou apenas guarda para o próximo F6."""
        self._stop_background_music()
        if self.running.is_set() and not self.shutdown.is_set():
            self._start_background_music()

    def _can_work(self) -> bool:
        """Indica se o bot está ativo e se o modo da thread pode agir."""
        if not self._is_active():
            return False
        return not self._mode_gate_blocked(self._get_thread_mode())

    def _on_enemy_selected(self, position: Point) -> None:
        """Valida o clique do usuário e arma a detecção de morte."""
        print(f"Inimigo confirmado em {position}; detecção de morte armada.")
        self.death.arm()
        if self.mode_config.show_target:
            # Guarda o clique original: o marcador não pode usar posição
            # corrigida pela barra, senão aparece longe do cadáver.
            self._target_mark_position = position
            self._emit_event("enemy_selected", position)
