"""M├íquina de estados: combate ÔåÆ abrir loot ÔåÆ coletar ÔåÆ fechar."""

from __future__ import annotationsfrom collections.abc import Callableimport config as cfgfrom modules.bot.base import BotBasefrom modules.bot.bobby_mode import BobbyModeMixinfrom modules.bot.crazy_mode import CrazyModeMixinfrom modules.bot.fulano_mode import FulanoModeMixin
from modules.bot.gatuno_mode import GatunoModeMixinfrom modules.bot.honrado_mode import HonradoModeMixinfrom modules.bot.hunter_mode import HunterModeMixin
from modules.bot.megazord_mode import MegazordModeMixinfrom modules.bot.mimic_mode import MimicModeMixinfrom modules.bot.states import Statefrom modules.bot.za_warudo_mode import ZaWarudoModeMixinclass StateMachineMixin(
    CrazyModeMixin, MegazordModeMixin, MimicModeMixin, GatunoModeMixin, BobbyModeMixin, HonradoModeMixin, ZaWarudoModeMixin, FulanoModeMixin, HunterModeMixin, BotBase
):
    """Executa um passo por ciclo e delega o trabalho para os outros mixins."""

    def _step(self) -> None:
        """Executa o tratador correspondente ao estado atual."""
        # Cada estado tem uma fun├º├úo pr├│pria: o bot chama s├│ a do momento.
        handlers: dict[State, Callable[[], None]] = {
            State.IDLE: self._handle_idle,
            State.COMBAT: self._handle_combat,
            State.OPEN_LOOT: self._handle_open_loot,
            State.COLLECT: self._handle_collect,
            State.CLOSE: self._handle_close,
            State.HONRADO: self._handle_honrado,
            State.GATUNO: self._handle_gatuno,
            State.BOBBY_FISCHER: self._handle_bobby,
            State.MIMIC: self._handle_mimic,
            State.MEGAZORD: self._handle_megazord,
        }
        handlers[self.state]()

    def _handle_idle(self) -> None:
        """Nada a fazer: os modos auxiliares rodam em threads."""
        return

    def _handle_combat(self) -> None:
        """Envia as teclas de ataque e verifica se o alvo morreu."""
        battle_visible: bool | None = None
        if self.mode_config.detect_death:
            battle_visible = self.death.enemy_present()

        if not self.combat.tick(True):
            self._pause()
            return

        if not self.mode_config.detect_death:
            return

        bar_visible = self.death.target_bar_visible()
        self._track_enemy_movement(bar_visible)

        # Regra do BattleMenu: assim que ele fica diferente da imagem "sem
        # inimigo", consideramos que h├í um alvo e armamos a detec├º├úo. Isso n├úo
        # depende da barra nem da confirma├º├úo antiga do clique.
        if (
            self.death.battle_menu_ready()
            and battle_visible is True
            and not self.death.armed
        ):
            pending = self.tracker.pending_position
            self.tracker.clear_pending()
            if pending is not None:
                self._on_enemy_selected(pending)
            else:
                print(
                    f"Inimigo vis├¡vel no BattleMenu "
                    f"({self.death.battle_menu_state()}); detec├º├úo de morte armada."
                )
                self.death.arm()

        # Sem BattleMenu calibrado, mant├®m a confirma├º├úo antiga pela barra.
        confirmation = battle_visible if battle_visible is not None else bar_visible
        self.tracker.update(confirmation)
        if self.death.check():
            if self.death.battle_menu_ready():
                print(
                    "[Morte] BattleMenu: battle_menu_with_enemy -> "
                    f"{self.death.battle_menu_state()} "
                    f"({self.death.battle_menu_detail()}). "
                    "Iniciando cliques direitos nos locais salvos em interface.py."
                )
            else:
                print("Morte detectada (Loot of + sem barra de vida).")
            position = self.tracker.last_enemy_position
            if self.mode_config.show_target:
                position = self._target_mark_position or position
                if position is not None:
                    print(f"[tester] marcador em {position}.")
                    self._emit_event("enemy_killed", position)
            if self.mode_config.uses_loot:
                self.state = State.OPEN_LOOT
            else:
                # Modo tester s├│ marca o alvo; n├úo abre nem coleta loot.
                self.death.disarm()

    def resolve_attack_keys(self) -> tuple[str, ...]:
        """Teclas v├ílidas agora, consultadas a cada disparo do combate."""
        allowed = tuple(self.attack_keys)
        if not self.mode_config.detect_death or not self.death.battle_menu_ready():
            keys, state = allowed, "sem leitura"
        else:
            present = self.death.enemy_present()
            if present is not False:
                keys = allowed
                state = "com inimigo" if present is True else "indeterminado"
            else:
                # BattleMenu igual a battle_menu_no_enemy.png: somente O, U e A.
                restricted = tuple(
                    key for key in cfg.ATTACK_KEYS_NO_ENEMY if key in allowed
                )
                keys = restricted or allowed
                state = "sem inimigo"
        if cfg.VERBOSE_COMBAT:
            print(f"[Teclas] BattleMenu {state}: {', '.join(keys)}")
        return keys

    def _track_enemy_movement(self, bar_visible: bool | None) -> None:
        """Corrige a posi├º├úo do alvo pelo movimento da barra."""
        if not cfg.TRACK_BAR_MOVEMENT or not self.mode_config.track_bar_movement:
            return
        if bar_visible is False:
            return
        # Sem a imagem da barra, s├│ corrige quando a cor confirmou localmente.
        # Nunca deixa uma mancha qualquer na tela mover o alvo.
        if not self.death.bar_uses_image() and bar_visible is not True:
            return
        detected = self.death.bar_position()
        expected = self.death.expected_bar_center()
        if detected is None or expected is None:
            return

        before = self.tracker.last_enemy_position
        self.tracker.shift_position(
            detected,
            expected,
            cfg.BAR_MOVE_MIN_DELTA,
            cfg.BAR_MOVE_MAX_DELTA,
        )
        after = self.tracker.last_enemy_position
        if cfg.VERBOSE_DEATH and before != after:
            print(f"[morte] inimigo corrigido pela barra: {before} -> {after}")

    def _handle_open_loot(self) -> None:
        """Abre o cad├íver e procura o painel de loot."""
        self.combat.tick(False)
        self._open_loot()

    def _handle_collect(self) -> None:
        """Coleta um item por vez enquanto o painel estiver aberto."""
        self.combat.tick(False)
        if self._panel is None:
            self._finish_loot()
            return

        result = self.collector.collect(self._panel, self._can_work)
        self._panel = result.panel or self._panel
        if result.success:
            self.state = State.CLOSE
        elif result.reason == "pausado":
            return
        else:
            print(f"Coleta interrompida: {result.reason}.")
            self._finish_loot()

    def _handle_close(self) -> None:
        """Fecha o painel e avisa que a coleta terminou."""
        self.combat.tick(False)
        if self._panel is not None and not self.collector.close_panel(self._panel, self._can_work):
            print("Falha ao fechar o painel; estado ser├í reiniciado.")
        self._finish_loot()
