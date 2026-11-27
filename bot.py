"""Bot de OTP — ciclo único: combate → morte → loot → combate.

F6 liga/desliga; ESC encerra. As quatro etapas são implementadas nos módulos
de ``modules/`` e orquestradas aqui pela máquina de estados.
"""

from __future__ import annotations

import threading
import time

from modules.dpi import make_dpi_aware

make_dpi_aware()

import keyboard as keyboard_lib
import pyautogui
from pynput import keyboard as pynput_keyboard
from pynput import mouse as pynput_mouse

import config as cfg
from modules.combat import CombatController
from modules.death_detector import DeathDetector
from modules.loot_collector import LootCollector
from modules.loot_detector import LootDetector, LootPanel
from modules.mouse_tracker import MouseTracker
from modules.screen_capture import Point, ScreenCapture

COMBAT, OPEN_LOOT, COLLECT, CLOSE = "combate", "abrir loot", "coletar", "fechar painel"


class Bot:
    def __init__(self) -> None:
        pyautogui.PAUSE = cfg.PYAUTOGUI_PAUSE
        pyautogui.FAILSAFE = cfg.PYAUTOGUI_FAILSAFE

        self.running = threading.Event()
        self.shutdown = threading.Event()
        self.state = COMBAT
        self._panel: LootPanel | None = None
        self._mouse_before_loot: Point | None = None
        self._hotkeys: pynput_keyboard.GlobalHotKeys | None = None
        self._suppress_exit_until = 0.0

        self.capture = ScreenCapture()
        self.tracker = MouseTracker(
            select_button=cfg.ENEMY_SELECT_BUTTON,
            game_region=cfg.GAME_VIEW_REGION,
            ignored_regions=tuple(cfg.IGNORED_CLICK_REGIONS),
            require_confirmation=cfg.REQUIRE_BAR_CONFIRMATION,
            confirm_timeout=cfg.SELECTION_CONFIRM_TIMEOUT,
            suppression_seconds=cfg.SELF_CLICK_SUPPRESSION,
        )
        self.tracker.on_enemy_selected = self._on_enemy_selected

        self.death = DeathDetector(
            self.capture,
            self.tracker,
            ocr_enabled=cfg.OCR_ENABLED,
            ocr_language=cfg.OCR_LANGUAGE,
            tesseract_cmd=cfg.TESSERACT_CMD,
            log_region=cfg.LOG_REGION,
            loot_patterns=cfg.LOOT_TEXT_PATTERNS,
            health_check_enabled=cfg.HEALTH_BAR_CHECK_ENABLED,
            bar_search_offset=cfg.TARGET_BAR_SEARCH_OFFSET,
            bar_color_ranges=cfg.TARGET_BAR_COLOR_RANGES,
            bar_min_pixels=cfg.TARGET_BAR_MIN_PIXELS,
            require_armed=cfg.DEATH_REQUIRE_ARMED,
            confirmations=cfg.DEATH_CONFIRMATIONS,
            check_interval=cfg.DEATH_CHECK_INTERVAL,
            require_both=cfg.DEATH_REQUIRE_BOTH,
            ocr_interval=cfg.OCR_INTERVAL,
            verbose=cfg.VERBOSE_DEATH,
        )
        self.detector = LootDetector(
            self.capture,
            panel_templates=cfg.LOOT_PANEL_TEMPLATES,
            close_template=cfg.CLOSE_BUTTON_TEMPLATE,
            template_threshold=cfg.TEMPLATE_THRESHOLD,
            ocr_language=cfg.OCR_LANGUAGE,
            ocr_anchor_offset=cfg.OCR_ANCHOR_OFFSET,
            panel_size_from_ocr=cfg.PANEL_SIZE_FROM_OCR,
            panel_size_from_template=cfg.PANEL_SIZE_FROM_TEMPLATE,
            panel_min_size=cfg.PANEL_MIN_SIZE,
            panel_max_size=cfg.PANEL_MAX_SIZE,
            close_offset=cfg.CLOSE_BUTTON_OFFSET,
            close_size=cfg.CLOSE_BUTTON_SIZE,
            grid_cols=cfg.LOOT_GRID_COLS,
            grid_rows=cfg.LOOT_GRID_ROWS,
            cell_size=cfg.LOOT_CELL_SIZE,
            cell_gap=cfg.LOOT_CELL_GAP,
            grid_offset=cfg.LOOT_GRID_OFFSET,
            use_contour_fallback=cfg.USE_CONTOUR_FALLBACK,
            tesseract_cmd=cfg.TESSERACT_CMD,
            log_region=cfg.LOG_REGION,
            use_ocr_anchor=cfg.USE_OCR_PANEL_ANCHOR,
            panel_require_frame=cfg.PANEL_REQUIRE_FRAME,
        )
        self.combat = CombatController(
            cfg.ATTACK_KEYS,
            cfg.ATTACK_INTERVAL,
            cfg.KEY_HOLD_SECONDS,
            verbose=cfg.VERBOSE_COMBAT,
            sequential=cfg.ATTACK_SEQUENTIAL,
            gap_seconds=cfg.KEY_GAP_SECONDS,
            window_title=cfg.GAME_WINDOW_TITLE,
            escape_before_attack=cfg.ESCAPE_BEFORE_ATTACK,
            escape_callback=self.press_escape_safely,
        )
        self.collector = LootCollector(
            self.capture,
            self.detector,
            click=self.click,
            empty_template_path=cfg.EMPTY_SLOT_TEMPLATE,
            empty_threshold=cfg.EMPTY_SLOT_THRESHOLD,
            edge_threshold=cfg.OCCUPIED_EDGE_THRESHOLD,
            variance_threshold=cfg.OCCUPIED_VARIANCE_THRESHOLD,
            refresh_delay=cfg.LOOT_REFRESH_DELAY,
            max_clicks=cfg.MAX_LOOT_CLICKS,
            max_unchanged_attempts=cfg.MAX_UNCHANGED_ATTEMPTS,
            relocate_panel=cfg.RELOCATE_PANEL_EACH_CLICK,
            close_timeout=cfg.PANEL_CLOSE_TIMEOUT,
            search_interval=cfg.PANEL_SEARCH_INTERVAL,
            save_debug=cfg.SAVE_DEBUG_IMAGES,
            debug_dir=cfg.DEBUG_DIR,
        )

    # --------------------------------------------------------------- controle
    def toggle(self) -> None:
        if self.running.is_set():
            self.running.clear()
            self.tracker.set_enabled(False)
            print("\nBOT DESATIVADO")
        else:
            if self.state != COMBAT:
                # Retomar com estado limpo se o bot foi pausado durante o loot.
                self._finish_loot()
            self.tracker.set_enabled(True)
            self.running.set()
            self.combat.resume()
            print("\nBOT ATIVADO")

    def click(self, point: Point, button: str) -> None:
        """Clique sintético; o tracker ignora o evento gerado por ele."""
        if cfg.VERBOSE_CLICKS:
            print(f"Clique {button} em ({point[0]}, {point[1]}) via {cfg.MOUSE_BACKEND}.")
        try:
            with self.tracker.ignore_synthetic_clicks(point, button):
                if cfg.MOUSE_BACKEND == "pynput":
                    self._click_pynput(point, button)
                else:
                    pyautogui.click(point[0], point[1], button=button)
        except pyautogui.FailSafeException:
            self.running.clear()
            self.tracker.set_enabled(False)
            print("\nClique abortado pelo fail-safe do PyAutoGUI.")
        except Exception as exc:
            print(f"\nErro ao enviar clique: {exc}")
        else:
            if cfg.VERBOSE_CLICKS:
                print("Clique enviado.")

    def _click_pynput(self, point: Point, button: str) -> None:
        controller = pynput_mouse.Controller()
        target = pynput_mouse.Button.left if button == "left" else pynput_mouse.Button.right
        controller.move(int(point[0]), int(point[1]))
        time.sleep(0.03)
        controller.press(target)
        time.sleep(cfg.MOUSE_HOLD_SECONDS)
        controller.release(target)

    def press_escape_safely(self) -> None:
        """ESC do jogo não pode encerrar o bot (é o hotkey global de saída)."""
        self._suppress_exit_until = time.monotonic() + 0.4
        try:
            keyboard_lib.press("esc")
        except Exception as exc:
            print(f"Falha ao enviar ESC para o jogo: {exc}")

    def _request_exit(self) -> None:
        if time.monotonic() < self._suppress_exit_until:
            return
        self.shutdown.set()

    def _can_work(self) -> bool:
        return self.running.is_set() and not self.shutdown.is_set()

    def _on_enemy_selected(self, position: Point) -> None:
        print(f"Inimigo confirmado em {position}; detecção de morte armada.")
        self.death.arm()

    # ----------------------------------------------------------- máquina de estados
    def _warn_calibration(self) -> None:
        pw, ph = cfg.PANEL_SIZE_FROM_TEMPLATE
        ox, oy = cfg.LOOT_GRID_OFFSET
        cw, ch = cfg.LOOT_CELL_SIZE
        gx, gy = cfg.LOOT_CELL_GAP
        needed_w = ox + cfg.LOOT_GRID_COLS * cw + (cfg.LOOT_GRID_COLS - 1) * gx
        needed_h = oy + cfg.LOOT_GRID_ROWS * ch + (cfg.LOOT_GRID_ROWS - 1) * gy
        if needed_w > pw or needed_h > ph:
            print(
                f"AVISO: a grade precisa de {needed_w}x{needed_h} px, "
                f"mas o painel calibrado tem {pw}x{ph} px. "
                "Refaça a calibração do painel/células na interface."
            )

    def run(self) -> None:
        self._warn_calibration()
        self.tracker.start()
        self._hotkeys = pynput_keyboard.GlobalHotKeys(
            {cfg.TOGGLE_HOTKEY: self.toggle, cfg.EXIT_HOTKEY: self._request_exit}
        )
        self._hotkeys.start()

        print("Bot pronto.")
        print("F6: ligar/desligar | ESC: encerrar")
        print("1) Selecione o inimigo com clique dentro da área do jogo.")
        print("2) Ao morrer, o bot abre o loot, coleta, fecha e volta a atacar.")
        print("PyAutoGUI: mouse no canto superior esquerdo pausa o bot.")

        try:
            while not self.shutdown.is_set():
                if self.running.is_set():
                    try:
                        self._step()
                    except Exception as exc:
                        print(f"\nErro no ciclo ({exc}); bot pausado.")
                        if self.state != COMBAT:
                            self._finish_loot()
                        self.running.clear()
                        self.tracker.set_enabled(False)
                time.sleep(cfg.LOOP_TICK)
        finally:
            self.running.clear()
            self.shutdown.set()
            self.tracker.stop()
            if self._hotkeys is not None:
                self._hotkeys.stop()
            print("Bot encerrado.")

    def _step(self) -> None:
        if self.state == COMBAT:
            if not self.combat.tick(True):
                self.running.clear()
                self.tracker.set_enabled(False)
                return
            # O inimigo pode andar depois do clique: a barra corrige a posição.
            if cfg.TRACK_BAR_MOVEMENT:
                detected = self.death.bar_position()
                expected = self.death.expected_bar_center()
                if detected is not None and expected is not None:
                    self.tracker.shift_position(
                        detected,
                        expected,
                        cfg.BAR_MOVE_MIN_DELTA,
                        cfg.BAR_MOVE_MAX_DELTA,
                    )
            # Confirma a seleção quando a barra de vida aparece perto do clique.
            self.tracker.update(self.death.target_bar_visible())
            if self.death.check():
                print("Morte detectada (Loot of + sem barra de vida).")
                self.state = OPEN_LOOT

        elif self.state == OPEN_LOOT:
            self.combat.tick(False)
            self._open_loot()

        elif self.state == COLLECT:
            self.combat.tick(False)
            if self._panel is None:
                self._finish_loot()
                return
            result = self.collector.collect(self._panel, self._can_work)
            self._panel = result.panel or self._panel
            if result.success:
                self.state = CLOSE
            elif result.reason == "pausado":
                return
            else:
                print(f"Coleta interrompida: {result.reason}.")
                self._finish_loot()

        elif self.state == CLOSE:
            self.combat.tick(False)
            if self._panel is not None and not self.collector.close_panel(self._panel, self._can_work):
                print("Falha ao fechar o painel; estado será reiniciado.")
            self._finish_loot()

    def _open_loot(self) -> None:
        position = self.tracker.last_enemy_position
        if position is None:
            print("Sem posição de inimigo; voltando ao combate.")
            self.death.disarm()
            self.state = COMBAT
            self.combat.resume()
            return

        # Durante o loot nenhum clique do usuário pode virar "inimigo".
        self.tracker.set_enabled(False)
        if cfg.RESTORE_MOUSE_AFTER_LOOT:
            position_before = pyautogui.position()
            self._mouse_before_loot = (int(position_before[0]), int(position_before[1]))

        if cfg.LOOT_OPEN_DELAY > 0:
            time.sleep(cfg.LOOT_OPEN_DELAY)
        print(f"Abrindo loot em {position}.")
        self.click(position, cfg.LOOT_OPEN_BUTTON)

        offsets = tuple(cfg.LOOT_OPEN_SEARCH_OFFSETS)
        next_offset = 0
        last_click = time.monotonic()
        left, top, screen_w, screen_h = self.capture.bounds

        deadline = time.monotonic() + cfg.PANEL_OPEN_TIMEOUT
        while time.monotonic() < deadline and self._can_work():
            now = time.monotonic()
            if (
                next_offset < len(offsets)
                and cfg.LOOT_OPEN_RETRY_INTERVAL > 0
                and now - last_click >= cfg.LOOT_OPEN_RETRY_INTERVAL
            ):
                ox, oy = offsets[next_offset]
                retry = (
                    min(max(position[0] + ox, left), left + screen_w - 1),
                    min(max(position[1] + oy, top), top + screen_h - 1),
                )
                self.click(retry, cfg.LOOT_OPEN_BUTTON)
                next_offset += 1
                last_click = now

            time.sleep(cfg.PANEL_SEARCH_INTERVAL)
            panel = self.detector.find()
            if panel is not None:
                self._panel = panel
                self.tracker.block_regions((panel.region(),))
                print(f"Painel localizado: {panel}")
                self.state = COLLECT
                return

        print("Painel de loot não apareceu; voltando ao combate.")
        self.death.disarm()
        self.tracker.clear_position()
        self._restore_mouse()
        self.state = COMBAT
        self.combat.resume()

    def _finish_loot(self) -> None:
        self._restore_mouse()
        self.tracker.block_regions(())
        if cfg.RESET_AFTER_LOOT:
            self.tracker.clear_position()
        self.death.disarm()
        self._panel = None
        self.state = COMBAT
        if self.running.is_set():
            self.tracker.set_enabled(True)
        # Retomada imediata das quatro teclas.
        self.combat.resume()
        print("Coleta finalizada — combate retomado.")

    def _restore_mouse(self) -> None:
        if not (cfg.RESTORE_MOUSE_AFTER_LOOT and self._mouse_before_loot is not None):
            return
        try:
            pyautogui.moveTo(*self._mouse_before_loot)
        except pyautogui.FailSafeException:
            self.running.clear()
            self.tracker.set_enabled(False)
            print("\nRestauração do mouse abortada pelo fail-safe.")
        except Exception as exc:
            print(f"Não foi possível restaurar o mouse: {exc}")
        finally:
            self._mouse_before_loot = None


def main() -> None:
    Bot().run()


if __name__ == "__main__":
    main()
