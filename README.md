# Python OTP Bot

Automação em quatro etapas, orquestrada em um único ciclo:

1. **Controle**: F6 liga/desliga, ESC encerra; U, I, O e P a cada 3 segundos.
2. **Morte**: rastreia o inimigo selecionado e detecta "Loot of" + ausência da barra de vida.
3. **Loot**: localiza o painel em qualquer posição, clica na primeira célula ocupada até esvaziar e fecha pelo X.
4. **Integração**: ao fechar, volta ao combate imediatamente.

> Use apenas em servidor/ambiente onde automação é permitida.

## Instalação (Windows)

```powershell
python -m pip install -r requirements.txt
```

O OCR usa Tesseract: instale o binário (por exemplo, `tesseract-ocr-w64-setup.exe`)
e, se não estiver no PATH, defina `TESSERACT_CMD` em `config.py`.

Se o projeto estiver no WSL, acesse-o por `\\wsl$\Ubuntu\home\Marcelo\projects\python-otp-bot`
(o nome da distribuição pode variar: `wsl -l -q`).

## Calibração pela interface (recomendado)

Abra o jogo com um baú/painel de loot visível e rode:

```powershell
python interface.py
```

Na janela:

1. Clique em **Selecionar** ao lado de cada item e arraste sobre o elemento na tela.
   - ESC cancela a seleção; **Limpar** apaga uma medida.
2. Preencha **Colunas** e **Linhas** da grade.
3. Deixe as caixas da barra de vida desmarcadas no primeiro teste (o bot usa só o OCR).
4. Clique em **Salvar tudo**.

A interface grava `calibration.json` e os templates em `assets/`. O `config.py`
lê esse arquivo automaticamente — **você não precisa editar código**. Depois rode:

```powershell
python bot.py
```

Se `python interface.py` reclamar de Tkinter: no Windows reinstale o Python
marcando “tcl/tk and IDLE”; no WSL rode `sudo apt install python3-tk` (com WSLg).

### Calibração manual (opcional)

Se preferir o terminal, `calibrate.py` ainda funciona:

```powershell
python calibrate.py loot_panel_top
python calibrate.py close_button
python calibrate.py empty_slot
```

Nesse caso você precisa preencher os offsets no `config.py` com os valores impressos.
Sem templates o painel não é localizado de forma confiável. O fallback por OCR
(`USE_OCR_PANEL_ANCHOR`) vem desligado porque a mensagem de morte no chat também
contém "Loot of"; ative-o apenas depois de definir `LOG_REGION` e conferir a
borda da janela (`PANEL_REQUIRE_FRAME`).

Referência rápida do que a interface calcula por você:

| Config | O que ajustar |
| --- | --- |
| `GAME_VIEW_REGION` | área onde cliques são aceitos como seleção de inimigo |
| `IGNORED_CLICK_REGIONS` | chat, inventário, mapa, barra de hotkeys etc. |
| `TARGET_BAR_SEARCH_OFFSET` | onde a barra do alvo aparece em relação ao clique |
| `TARGET_BAR_COLOR_RANGES` | cores HSV da barra (verde/vermelho) |
| `LOG_REGION` | região do chat onde aparece "Loot of" |
| `PANEL_SIZE_FROM_TEMPLATE` / `OCR_ANCHOR_OFFSET` | retângulo do painel |
| `CLOSE_BUTTON_OFFSET` | posição do X dentro do painel |
| `LOOT_GRID_*` | origem, tamanho e espaçamento das células |

Para depurar a detecção de itens, ligue `SAVE_DEBUG_IMAGES = True`; as imagens
anotadas vão para `debug/` (verde = vazio, vermelho = ocupado).

## Uso

```powershell
python bot.py
```

1. Pressione F6.
2. Selecione o inimigo com `ENEMY_SELECT_BUTTON` (padrão: clique esquerdo) dentro da área do jogo.
3. Quando ele morrer, o bot clica na última posição com o botão direito, espera o painel,
   clica repetidamente na **primeira posição ocupada**, espera a reorganização e fecha com o X.
   Não há fallback por ESC: ESC encerra o bot.
4. O combate é retomado na hora.

O rastreamento ignora cliques fora da área do jogo, cliques na interface, cliques no
painel de loot, cliques do próprio bot e seleções cuja barra de vida não apareceu
(`REQUIRE_BAR_CONFIRMATION`). Se ainda não calibrar a barra, mude essa opção para
`False` — nesse caso a posição é aceita na hora.

Mover o mouse para o canto superior esquerdo aciona o fail-safe do PyAutoGUI e pausa o bot.

## Estrutura

```
bot.py                  máquina de estados e F6/ESC
config.py               todos os parâmetros ajustáveis
calibrate.py            captura de templates
modules/combat.py       teclas U/I/O/P
modules/mouse_tracker.py seleção válida do inimigo
modules/death_detector.py OCR + barra de vida
modules/loot_detector.py  painel, botão X e grade
modules/loot_collector.py clique na 1ª célula, espera, repete, fecha
modules/screen_capture.py captura e visão computacional
```
