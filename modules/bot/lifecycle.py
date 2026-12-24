"""Inicializa├º├úo, loop principal e encerramento do bot."""



from __future__ import annotations

import threading
import time

from pynput import keyboard as pynput_keyboard

import config as cfg
from modules.bot.base import BotBase
from modules.bot.modes import PRIMARY_MODES, BotMode, mode_config
from modules.bot.states import State
from modules.profile import PROFILE
from modules.sounds import SOUNDS


class LifecycleMixin(BotBase):

    """Controla listeners, console e o la├ºo de execu├º├úo."""



    def run(self) -> None:

        """Inicia os listeners e mant├®m o loop principal at├® o usu├írio sair."""

        self._warn_calibration()

        self._start_listeners()

        self._start_workers()

        self._print_instructions()

        try:

            self._main_loop()

        finally:

            self.running.clear()

            PROFILE.tick(False)

            self._stop_captcha_audio()

            self._stop_background_music()

            SOUNDS.stop_all()

            self.shutdown.set()

            self._stop_listeners()

            self._stop_workers()

            print("Bot encerrado.")



    def _start_listeners(self) -> None:

        """Registra F6, ESC e o listener de cliques do mouse."""

        if self._needs_mouse():

            self.tracker.start()

        self._hotkeys = pynput_keyboard.GlobalHotKeys(

            {cfg.TOGGLE_HOTKEY: self.toggle, cfg.EXIT_HOTKEY: self._request_exit}

        )

        self._hotkeys.start()



    def _stop_listeners(self) -> None:

        """Remove os listeners para n├úo deixar teclas presas."""

        self.tracker.stop()

        self._mimic_stop()

        self._crazy_stop()

        self._megazord_stop()

        if self._hotkeys is not None:

            self._hotkeys.stop()

            self._hotkeys = None



    def _print_instructions(self) -> None:

        """Mostra no console como usar o modo escolhido."""

        print(
            "Bot pronto. Modos: "
            + ", ".join(mode_config(mode).label for mode in self.modes)
        )

        print("F6: ligar/desligar | ESC: encerrar")

        if BotMode.ZA_WARUDO in self.active_modes:
            self._za_warudo_print_instructions()
            if self.mode_config.key is BotMode.ZA_WARUDO:
                return

        if BotMode.FULANO in self.active_modes:
            self._fulano_print_instructions()
            if self.mode_config.key is BotMode.FULANO:
                return
        if BotMode.HUNTER in self.active_modes:
            self._hunter_print_instructions()
            if self.mode_config.key is BotMode.HUNTER:
                return
        if self.mode_config.key.value == "honrado":

            print(

                f"Somente a tecla '{cfg.HONRADO_KEY}', a cada "

                f"{cfg.HONRADO_KEY_INTERVAL:g}s ┬▒ "

                f"{cfg.HONRADO_JITTER_SECONDS * 1000:g}ms, e em cada ponto."

            )

            print(

                f"{len(self.capture_points)} ponto(s), em ordem sorteada a cada "

                f"rodada; clique varia at├® {cfg.HONRADO_POSITION_JITTER_PX}px "

                "em cada dire├º├úo."

            )

            if not self.capture_points:

                print("AVISO: adicione pontos na GUI antes de iniciar.")

            return



        if self.mode_config.key.value == "gatuno":

            print(

                f"Ctrl+W/A/S/D a cada "

                f"{cfg.GATUNO_INTERVAL_MIN:g}-{cfg.GATUNO_INTERVAL_MAX:g}s, "

                f"depois E em atǸ {cfg.GATUNO_AFTER_CTRL_DELAY_MAX * 1000:g}ms."

            )

            print(

                f"Em seguida, E mais {cfg.GATUNO_EXTRA_KEY_PRESSES_MIN}-{cfg.GATUNO_EXTRA_KEY_PRESSES_MAX} vezes, "

                f"com {cfg.GATUNO_EXTRA_KEY_DELAY_MIN * 1000:g}-"

                f"{cfg.GATUNO_EXTRA_KEY_DELAY_MAX * 1000:g}ms entre cada."

            )

            print(

                f"Se o BattleMenu ficar com inimigo por {cfg.GATUNO_ENEMY_ALERT_WAIT_MIN:g}-{cfg.GATUNO_ENEMY_ALERT_WAIT_MAX:g}s, "

                "o Gatuno pausa e envia mensagem + print (alt+tab/colar).",

            )

            return

        if self.mode_config.key.value == "bobby_fischer":

            from modules.bobby.positions import from_config



            positions = from_config(cfg)

            print(

                "Gatuno cont├¡nuo; ao detectar inicio_captcha, pareia as "

                "3 imagens superiores com as 3 inferiores e confirma."

            )

            print(

                f"Cliques a cada {cfg.BOBBY_CLICK_INTERVAL:g}s ┬▒ "

                f"{cfg.BOBBY_CLICK_TIME_JITTER * 1000:g}ms, com posi├º├úo "

                f"┬▒{cfg.BOBBY_CLICK_POSITION_JITTER_PX}px."

            )

            if not positions.ready:

                print(

                    "AVISO: faltam "

                    + ", ".join(positions.missing)

                    + ". Rode `python bobby_calibrate.py` ou use a aba Calibra├º├úo."

                )

            return



        if self.mode_config.key.value == "mimic":

            self._mimic_print_instructions()

            return

        if self.mode_config.key.value == "megazord":

            self._megazord_print_instructions()

            return

        if self.mode_config.detect_death:

            if self.death.battle_menu_ready():

                print(

                    "1) Selecione o inimigo; o BattleMenu com inimigo confirma o alvo."

                )

                print(

                    "2) Quando o BattleMenu ficar como a imagem 'sem inimigo', "

                    "a morte ├® confirmada."

                )

            else:

                print(

                    "AVISO: BattleMenu n├úo calibrado. Capture as imagens 'com inimigo' "

                    "e 'sem inimigo' em python interface.py."

                )

                print("At├® l├í, uso a regra antiga: 'Loot of' + barra de vida.")



        if self.mode_config.uses_loot:

            points = tuple(cfg.LOOT_CLICK_POINTS)

            print("Selecione o inimigo com clique dentro da ├írea do jogo.")

            if len(points) == 3:

                print(

                    "Ao morrer, clico direito em "

                    + ", ".join(str(point) for point in points)

                    + " e paro no que abrir o painel."

                )

            else:

                print(

                    f"AVISO: {len(points)}/3 locais de clique calibrados. "

                    "Defina os 3 em python interface.py."

                )

                print("At├® l├í, clico na ├║ltima posi├º├úo conhecida do inimigo.")

        elif self.mode_config.detect_death:

            print("Modo tester: ao abater, um quadrado vermelho marca o inimigo.")

            print("Nenhum loot ser├í aberto e nenhum clique ser├í enviado.")

        else:

            print("Modo apenas teclado: nenhum clique ser├í enviado pelo bot.")

        print("PyAutoGUI: mouse no canto superior esquerdo pausa o bot.")



    def _warn_calibration(self) -> None:

        """Avisa quando falta algum exemplo de imagem em assets/."""

        if self.mode_config.detect_death and not self.death.battle_menu_ready():

            print(

                "AVISO: faltam as imagens do BattleMenu (com e sem inimigo) "

                "em python interface.py; morte usar├í a regra antiga."

            )

        if not self.mode_config.uses_loot:

            return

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

                "Refa├ºa a calibra├º├úo do painel/c├®lulas na interface."

            )



    def _start_workers(self) -> None:

        """Sobe uma thread para cada modo auxiliar selecionado."""

        self._worker_threads = []

        for mode in self.modes:

            if mode in PRIMARY_MODES:

                continue

            thread = threading.Thread(

                target=self._worker_loop,

                args=(mode,),

                name=f"otp-{mode.value}",

                daemon=True,

            )

            self._worker_threads.append(thread)

            thread.start()

    def _stop_workers(self) -> None:

        """Espera as threads auxiliares saírem depois do shutdown."""

        current = threading.current_thread()

        for thread in self._worker_threads:

            if thread is not current and thread.is_alive():

                thread.join(timeout=2.0)

        self._worker_threads = []

    def _worker_loop(self, mode: BotMode) -> None:

        """Executa o handler do modo enquanto o bot estiver rodando."""

        self._set_thread_mode(mode)

        while not self.shutdown.is_set():

            if not self.running.is_set():

                time.sleep(cfg.LOOP_TICK)

                continue

            # O BobbyFischer continua detectando o captcha mesmo durante uma
            # ação exclusiva; o próprio fluxo dele decide quando pausar o Gatuno.
            if mode is not BotMode.BOBBY_FISCHER and self._mode_gate_blocked(mode):

                time.sleep(cfg.LOOP_TICK)

                continue

            try:

                self._run_worker_step(mode)

            except Exception as exc:  # noqa: BLE001 - um modo não derruba os outros

                print(f"\nErro no modo {mode_config(mode).label}: {exc}")

                self._pause()

            time.sleep(cfg.LOOP_TICK)

    def _run_worker_step(self, mode: BotMode) -> None:

        """Delega o passo para o handler específico do modo auxiliar."""

        if mode is BotMode.HONRADO:

            self._handle_honrado()

        elif mode is BotMode.GATUNO:

            self._gatuno_tick()

        elif mode is BotMode.BOBBY_FISCHER:

            self._handle_bobby()

        elif mode is BotMode.MIMIC:

            self._handle_mimic()

        elif mode is BotMode.CRAZY:

            self._handle_crazy()

        elif mode is BotMode.MEGAZORD:

            self._handle_megazord()

        elif mode is BotMode.ZA_WARUDO:

            self._za_warudo_tick()
        elif mode is BotMode.FULANO:
            self._fulano_tick()
        elif mode is BotMode.HUNTER:
            self._hunter_tick()

    def _main_loop(self) -> None:

        """Repete o passo atual at├® o usu├írio pedir para sair."""

        self._set_thread_mode(self._primary_mode)

        while not self.shutdown.is_set():

            PROFILE.tick(self.running.is_set())

            if self.running.is_set():

                if self._mode_gate_blocked(self._get_thread_mode()):

                    time.sleep(cfg.LOOP_TICK)

                    continue

                try:

                    self._step()

                except Exception as exc:  # noqa: BLE001 - loop nunca deve morrer

                    print(f"\nErro no ciclo ({exc}); bot pausado.")

                    if self.state in (State.OPEN_LOOT, State.COLLECT, State.CLOSE):

                        self._finish_loot()

                    self._pause()

            time.sleep(cfg.LOOP_TICK)

