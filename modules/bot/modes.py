"""Modos de operação do bot.

Um modo só descreve *capacidades* (usa mouse? faz loot?). A interface e o
próprio Bot consultam esta tabela, então adicionar um terceiro tipo no futuro
não exige mexer na lógica de cada estado.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class BotMode(str, Enum):
    """Tipos de bot disponíveis."""

    KEYBOARD_MOUSE = "keyboard_mouse"
    KEYBOARD_ONLY = "keyboard_only"
    TESTER = "tester"
    HONRADO = "honrado"
    GATUNO = "gatuno"
    BOBBY_FISCHER = "bobby_fischer"
    MIMIC = "mimic"
    CRAZY = "crazy"
    MEGAZORD = "megazord"
    ZA_WARUDO = "za_warudo"
    FULANO = "fulano"
    HUNTER = "hunter"


@dataclass(frozen=True)
class ModeConfig:
    """Capacidades e texto exibido na interface."""

    key: BotMode
    label: str
    description: str
    uses_mouse: bool       # observa o clique do usuário no inimigo
    uses_clicks: bool      # permite cliques sintéticos do bot
    uses_loot: bool        # abre/coleta/fecha o painel
    detect_death: bool     # procure "Loot of" e barra de vida
    track_bar_movement: bool  # corrige a posição pelo movimento da barra
    show_target: bool      # desenha o marcador do alvo na tela
    records_input: bool = False  # grava/reproduz mouse e teclado (modo Mímico)


# Toda interface lê esta tabela: basta adicionar uma entrada aqui para que um
# novo modo apareça sozinho nos botões de rádio.
MODES: dict[BotMode, ModeConfig] = {
    BotMode.KEYBOARD_MOUSE: ModeConfig(
        key=BotMode.KEYBOARD_MOUSE,
        label="Teclado + mouse (atual)",
        description="U, I, O, P e coleta automática de loot com cliques.",
        uses_mouse=True,
        uses_clicks=True,
        uses_loot=True,
        detect_death=True,
        track_bar_movement=True,
        show_target=False,
    ),
    BotMode.KEYBOARD_ONLY: ModeConfig(
        key=BotMode.KEYBOARD_ONLY,
        label="Apenas teclado",
        description="Só U, I, O, P. Sem cliques, sem loot e sem leitura de tela.",
        uses_mouse=False,
        uses_clicks=False,
        uses_loot=False,
        detect_death=False,
        track_bar_movement=False,
        show_target=False,
    ),
    # TESTER: observa o clique e a morte, mas não devolve nenhum clique ao jogo.
    BotMode.TESTER: ModeConfig(
        key=BotMode.TESTER,
        label="Tester (marcar alvo)",
        description="U, I, O, P e um quadrado vermelho no inimigo abatido.",
        uses_mouse=True,
        uses_clicks=False,
        uses_loot=False,
        detect_death=True,
        track_bar_movement=False,
        show_target=True,
    ),
    BotMode.HONRADO: ModeConfig(
        key=BotMode.HONRADO,
        label="O mais honrado",
        description=(
            "Como o Capture, porém com intervalos irregulares (±50ms), "
            "cliques variando até 10px e ordem dos pontos sorteada a cada "
            "rodada; somente a tecla Z."
        ),
        uses_mouse=False,
        uses_clicks=False,
        uses_loot=False,
        detect_death=False,
        track_bar_movement=False,
        show_target=False,
    ),
    BotMode.GATUNO: ModeConfig(
        key=BotMode.GATUNO,
        label="Gatuno",
        description=(
            "Somente teclado: Ctrl+S/A/W/D a cada 0,5-1s, E em até "
            "50ms e mais 2 a 5 E (aleatório) com 0-100ms entre eles."
        ),
        uses_mouse=False,
        uses_clicks=False,
        uses_loot=False,
        detect_death=False,
        track_bar_movement=False,
        show_target=False,
    ),
    BotMode.BOBBY_FISCHER: ModeConfig(
        key=BotMode.BOBBY_FISCHER,
        label="BobbyFischer",
        description=(
            "Gatuno enquanto procura o captcha; ao detectar, pausa, "
            "pareia as 3 imagens superiores com as 3 inferiores girando-as, "
            "clica nos pares e confirma."
        ),
        uses_mouse=False,
        uses_clicks=True,
        uses_loot=False,
        detect_death=False,
        track_bar_movement=False,
        show_target=False,
    ),
    BotMode.MIMIC: ModeConfig(
        key=BotMode.MIMIC,
        label="Mímico (gravar/reproduzir)",
        description=(
            "Grava seus movimentos de mouse e teclado ou reproduz uma "
            "gravação escolhida. F6 inicia e pausa; ESC encerra."
        ),
        uses_mouse=False,
        uses_clicks=False,
        uses_loot=False,
        detect_death=False,
        track_bar_movement=False,
        show_target=False,
        records_input=True,
    ),
    BotMode.CRAZY: ModeConfig(
        key=BotMode.CRAZY,
        label="Crazy (Mímico com deslizes)",
        description=(
            "Reproduz a gravação do Mímico com deslizes: teclas gatilho podem "
            "gerar extras aleatórios e, no loop, W/A/S/D se invertem a cada volta."
        ),
        uses_mouse=False,
        uses_clicks=False,
        uses_loot=False,
        detect_death=False,
        track_bar_movement=False,
        show_target=False,
        records_input=True,
    ),
    BotMode.MEGAZORD: ModeConfig(
        key=BotMode.MEGAZORD,
        label="Megazord (Mímico + Honrado + Gatuno)",
        description=(
            "Reproduz a gravação do Mímico enquanto o O mais honrado atua; "
            "se a gravação ficar 5s sem W/A/S/D, roda o Gatuno por 10s."
        ),
        uses_mouse=False,
        uses_clicks=True,
        uses_loot=False,
        detect_death=False,
        track_bar_movement=False,
        show_target=False,
        records_input=True,
    ),
    BotMode.ZA_WARUDO: ModeConfig(
        key=BotMode.ZA_WARUDO,
        label="Za warudo",
        description=(
            "Cada 10-15s (aleatório) pausa os outros modos, pressiona G, "
            "move o mouse até o ponto salvo e clica com o botão esquerdo; "
            "é pausado enquanto o captcha é resolvido."
        ),
        uses_mouse=False,
        uses_clicks=True,
        uses_loot=False,
        detect_death=False,
        track_bar_movement=False,
        show_target=False,
    ),
    BotMode.FULANO: ModeConfig(
        key=BotMode.FULANO,
        label="Fulano (aviso no WhatsApp)",
        description=(
            "Quando aparece um jogador ou uma mensagem no chat, pausa os outros "
            "modos e cola um print na conversa aberta do WhatsApp Web."
        ),
        uses_mouse=False,
        uses_clicks=False,
        uses_loot=False,
        detect_death=False,
        track_bar_movement=False,
        show_target=False,
    ),
    BotMode.HUNTER: ModeConfig(
        key=BotMode.HUNTER,
        label="Hunter x Hunter",
        description=(
            "Anda pela hunt com W/A/S/D enquanto não há inimigo, usa Q/E, "
            "pressiona 3 a cada 10-20s e segue até escadas e cordas calibradas."
        ),
        uses_mouse=False,
        uses_clicks=True,
        uses_loot=False,
        detect_death=False,
        track_bar_movement=False,
        show_target=False,
    ),
}

DEFAULT_MODE = BotMode.KEYBOARD_MOUSE

PRIMARY_MODES = (BotMode.KEYBOARD_MOUSE, BotMode.KEYBOARD_ONLY, BotMode.TESTER)

# O que cada modo executa. Dois modos que compartilham uma função não podem
# rodar juntos (ex.: BobbyFischer já inclui o Gatuno).
MODE_FEATURES: dict[BotMode, frozenset[str]] = {
    BotMode.KEYBOARD_MOUSE: frozenset({"combat"}),
    BotMode.KEYBOARD_ONLY: frozenset({"combat"}),
    BotMode.TESTER: frozenset({"combat"}),
    BotMode.HONRADO: frozenset({"honrado"}),
    BotMode.GATUNO: frozenset({"gatuno"}),
    BotMode.BOBBY_FISCHER: frozenset({"gatuno", "bobby"}),
    BotMode.MIMIC: frozenset({"mimic"}),
    BotMode.CRAZY: frozenset({"mimic", "crazy"}),
    BotMode.MEGAZORD: frozenset({"mimic", "honrado", "gatuno", "megazord"}),
    BotMode.ZA_WARUDO: frozenset({"za_warudo"}),
    BotMode.FULANO: frozenset({"fulano"}),
    # Anda sozinho: não combina com outros modos que controlam W/A/S/D.
    BotMode.HUNTER: frozenset({"hunter", "gatuno", "mimic"}),
}


def normalize_modes(modes: list[BotMode | str] | tuple[BotMode | str, ...]) -> list[BotMode]:
    """Valida uma seleção múltipla, removendo repetidos e conflitos."""
    values: list[BotMode] = []
    for item in modes:
        mode = item if isinstance(item, BotMode) else BotMode(str(item))
        if mode not in values:
            values.append(mode)

    if not values:
        raise ValueError("Escolha pelo menos um modo.")

    for index, first in enumerate(values):
        for second in values[index + 1:]:
            if MODE_FEATURES[first] & MODE_FEATURES[second]:
                raise ValueError(
                    f"{MODES[first].label} e {MODES[second].label} têm funções "
                    "em comum; selecione apenas um deles."
                )
    return values


def primary_mode(modes: tuple[BotMode, ...] | list[BotMode]) -> BotMode | None:
    """Modo de combate principal, se houver."""
    for mode in modes:
        if mode in PRIMARY_MODES:
            return mode
    return None


def mode_config(mode: BotMode | str = DEFAULT_MODE) -> ModeConfig:
    """Resolve um modo, aceitando tanto o enum quanto o nome em texto."""
    if isinstance(mode, str):
        mode = BotMode(mode)
    return MODES[mode]


def available_modes() -> list[ModeConfig]:
    """Ordem de exibição na interface."""
    return list(MODES.values())
