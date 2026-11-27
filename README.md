# Python OTP Bot

Automação em quatro etapas, orquestrada em um único ciclo:

1. **Controle**: F6 liga/desliga, ESC encerra; U, I, O e P a cada 3 segundos.
2. **Morte**: rastreia o inimigo selecionado e detecta "Loot of" + ausência da barra de vida.
3. **Loot**: localiza o painel em qualquer posição, clica na primeira célula ocupada até esvaziar e fecha pelo X.
4. **Integração**: ao fechar, volta ao combate imediatamente.

> Use apenas em servidor/ambiente onde automação é permitida.

## Estrutura do código

`bot.py` só monta o objeto e inicia o loop. A lógica está em pacotes dentro de
`modules/`:

| Arquivo | Responsabilidade |
| --- | --- |
| `modules/bot/base.py` | contrato de atributos/métodos compartilhado |
| `modules/bot/components.py` | cria captura, tracker, detectores, combate e coletor |
| `modules/bot/input.py` | F6/ESC, cliques sintéticos e ESC seguro |
| `modules/bot/states.py` | enum dos estados |
| `modules/bot/state_machine.py` | transições combate → loot → coleta → fechar |
| `modules/bot/loot_flow.py` | abertura do cadáver e retorno ao combate |
| `modules/bot/lifecycle.py` | listeners, console e loop principal |
| `modules/loot/models.py` | `LootPanel`, `LootCell` e `CollectResult` |
| `modules/loot/detector_base.py` | contrato compartilhado pelos mixins do detector |
| `modules/loot/templates.py` | casamento por imagens salvas (modo legado) |
| `modules/loot/ocr.py` | âncora pelo título "Loot:" (opcional) |
| `modules/loot/geometry.py` | bordas retas, Hough e grade de células |
| `modules/loot/detector.py` | composição fina das estratégias de detecção |
| `modules/loot/collector_base.py` | contrato compartilhado pelos mixins do coletor |
| `modules/loot/occupancy.py` | células ocupadas por comparação relativa |
| `modules/loot/collection.py` | clique na 1ª célula, espera, repete |
| `modules/loot/closing.py` | clique no X e confirmação do fechamento |
| `modules/loot/debug.py` | imagens de diagnóstico da grade |
| `modules/loot/collector.py` | composição fina da coleta |
| `modules/death/detector_base.py` | contrato compartilhado pelos mixins da morte |
| `modules/death/state.py` | armar/desarmar e contagem de acertos |
| `modules/death/ocr.py` | mensagem "Loot of" no chat |
| `modules/death/bar.py` | barra de vida: presença, ausência e posição |
| `modules/death/decision.py` | combina as pistas e confirma a morte |
| `modules/death/detector.py` | composição fina da detecção de morte |
| `modules/tracker/tracker_base.py` | contrato compartilhado pelos mixins do tracker |
| `modules/tracker/state.py` | ativação, regiões bloqueadas e limpeza |
| `modules/tracker/geometry.py` | filtro dentro do jogo e fora da interface |
| `modules/tracker/synthetic.py` | supressão dos cliques gerados pelo bot |
| `modules/tracker/listener.py` | listener global e candidato a inimigo |
| `modules/tracker/selection.py` | confirmação pela barra de vida |
| `modules/tracker/movement.py` | correção pelo deslocamento da barra |
| `modules/tracker/tracker.py` | composição fina do `MouseTracker` |
| `modules/capture/models.py` | `Point`, `Region` e faixas de cor |
| `modules/capture/capture_base.py` | contrato compartilhado pelos mixins da captura |
| `modules/capture/desktop.py` | captura com mss ou pyautogui e desktop virtual |
| `modules/capture/templates.py` | carregamento e casamento de templates |
| `modules/capture/vision.py` | máscara de cor, bordas e similaridade |
| `modules/capture/debug.py` | salvamento e desenho de imagens de diagnóstico |
| `modules/capture/capture.py` | composição fina do `ScreenCapture` |

## Instalação (Windows)

```powershell
python -m pip install -r requirements.txt
```

O OCR usa **Tesseract**. Instale no Windows pelo instalador da
[UB Mannheim](https://github.com/UB-Mannheim/tesseract/wiki) (marque “Add to PATH”
durante a instalação). O `config.py` também procura automaticamente em
`C:\Program Files\Tesseract-OCR\tesseract.exe`.

Teste no PowerShell:

```powershell
tesseract --version
```

Se preferir WSL: `sudo apt install tesseract-ocr tesseract-ocr-eng`.
Caso o binário esteja em outro lugar, defina `TESSERACT_CMD` em `config.py`
com o caminho completo (use `r"C:\..."` no Windows).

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

A interface grava `calibration.json` (e, se você medir, os recortes em `assets/`).
O `config.py` lê esse arquivo automaticamente — **você não precisa editar código**.
Os recortes em `assets/` são opcionais: no modo genérico eles **não são usados**.
Depois rode:

```powershell
python bot.py
```

**Importante:** em **Painel de loot inteiro**, marque a janela toda (incluindo a
grade), não só a faixa do título. O tamanho calibrado é usado para encontrar a
moldura na tela. Se a grade não couber, o bot avisa no console.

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

## Modo genérico (padrão)

O bot **não procura mais uma imagem idêntica** à que você enviou. Isso resolve o
problema de fundo, cores, posição e nome do inimigo mudarem toda vez:

- **Painel**: encontrado pelas bordas retas e pelo tamanho calibrado
  (`USE_CONTOUR_FALLBACK = True`, `PANEL_SIZE_TOLERANCE = 0.25`);
- **Botão X**: clicado por offset geométrico a partir do canto do painel
  (`CLOSE_BUTTON_OFFSET`), sem template;
- **Células ocupadas**: comparadas entre si na mesma grade, não com um ícone
  fixo (`GENERIC_RELATIVE_MIN_GAP`, `GENERIC_RELATIVE_FRACTION`);
- **Morte**: continua usando o texto estável `Loot of` via OCR.

Para voltar ao modo antigo, coloque os caminhos em `LOOT_PANEL_TEMPLATES`,
`CLOSE_BUTTON_TEMPLATE` e `EMPTY_SLOT_TEMPLATE` no `config.py`.

O fallback por OCR (`USE_OCR_PANEL_ANCHOR`) vem desligado porque a mensagem de
morte no chat também contém "Loot of"; ative-o apenas depois de definir
`LOG_REGION` e conferir a borda da janela (`PANEL_REQUIRE_FRAME`).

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

### O inimigo se move e o loot não abre

O bot guarda o ponto onde você clicou para selecionar o inimigo. Se ele andar
antes de morrer, esse ponto fica desatualizado. Por isso ele agora acompanha a
barra de vida (`TRACK_BAR_MOVEMENT = True`) e corrige a posição enquanto o alvo
está vivo.

Se ainda errar, depois da morte ele tenta cliques ao redor do último ponto
(`LOOT_OPEN_SEARCH_OFFSETS`) a cada `LOOT_OPEN_RETRY_INTERVAL` segundos.

Para o rastreamento pela barra funcionar, meça na interface, no mesmo instante:

- **Ponto do clique no inimigo**;
- **Barra de vida do alvo**.

Se a barra pertencer a outro alvo, desligue `TRACK_BAR_MOVEMENT` e deixe só os
cliques ao redor.

### As teclas não funcionam no jogo

O bot usa a biblioteca `keyboard` (`keyboard.press`), a mesma do código de
referência que funcionou. Se aparece `Combate: u, i, o, p` no console, o bot
**está enviando** as teclas. Nesse caso, verifique:

1. Teste U/I/O/P manualmente no jogo. Se não fizerem nada, configure essas hotkeys
   no cliente ou troque `ATTACK_KEYS` no `config.py`.
2. Execute o PowerShell **como Administrador** se o jogo também rodar como administrador;
   o Windows bloqueia entrada injetada de um processo com privilégio menor.
3. Clique dentro do jogo antes de apertar F6, para garantir que ele tenha foco.
4. Se necessário, preencha `GAME_WINDOW_TITLE` no `config.py` com parte do título
   da janela (ex.: `"Tibia"`). O bot focará a janela antes de cada ciclo.
5. Aumente `KEY_HOLD_SECONDS` para `0.25` se o cliente ignorar pressões curtas.
6. Confira se não há campo de texto do jogo aberto (chat). O bot envia ESC antes
   de cada ciclo (`ESCAPE_BEFORE_ATTACK = True`) para fechar esse campo; esse ESC
   é ignorado pelo atalho global de saída, então não encerra o bot.

Por padrão as teclas são enviadas uma por vez (`ATTACK_SEQUENTIAL = True`),
como no código de referência. Para pressionar todas juntas, mude para `False`.

O rastreamento ignora cliques fora da área do jogo, cliques na interface, cliques no
painel de loot, cliques do próprio bot e seleções cuja barra de vida não apareceu
(`REQUIRE_BAR_CONFIRMATION`). Se ainda não calibrar a barra, mude essa opção para
`False` — nesse caso a posição é aceita na hora.

Mover o mouse para o canto superior esquerdo aciona o fail-safe do PyAutoGUI e pausa o bot.

## Estrutura

```
bot.py                      montagem e F6/ESC
config.py                   todos os parâmetros ajustáveis
calibrate.py                captura de templates
modules/combat.py           teclas U/I/O/P
modules/tracker/            seleção válida do inimigo
modules/death/              OCR + barra de vida + decisão
modules/loot/               painel, botão X e grade
modules/capture/            captura e visão computacional
modules/dpi.py              correção de DPI no Windows
modules/calibration.py      calibration.json → config.py
```
