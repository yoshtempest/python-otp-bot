# AGENTS.md — Guia para agentes de código

Este arquivo orienta agentes (humanos ou IA) que forem alterar este repositório.
Leia o `README.md` para os detalhes de uso; aqui ficam a arquitetura, as regras
que não podem ser quebradas, os comandos de verificação e as armadilhas.

## 1. Objetivo do projeto

Automação de combate/loot para um cliente de jogo no Windows, em Python:

- `Bot` captura a tela, detecta morte pelo BattleMenu, abre o loot, coleta e
  volta ao combate.
- A lógica toda fica em Python (`bot.py` + `modules/`).
- Existem duas camadas visuais:
  - **React** (`web/`) servida pela API FastAPI (`server/`) — interface
    principal para controle e calibração.
  - **Tkinter** (`bot_gui.py` / `interface.py`) — interfaces antigas, mantidas
    funcionando.
- O React é só apresentação: não mova processamento de imagem, decisão de morte,
  cliques ou teclas para JavaScript.

Use apenas em ambientes onde automação é permitida.

## 2. Regras de ouro

1. **Python é a fonte da verdade.** Novas regras de bot, loot, morte, teclas e
   calibração vão para `modules/` (ou `config.py`), nunca para o frontend.
2. **Paridade entre interfaces.** Ao mudar uma funcionalidade visível, mantenha
   a versão Tk e a versão React coerentes. As listas de modos (`MODES`) e de
   campos (`FIELDS`) são compartilhadas — prefira estender os dados a duplicar
   lógica.
3. **DPI antes de importar entrada/captura.** `make_dpi_aware()` precisa rodar
   antes de `pyautogui`, `pynput` ou `ScreenCapture`. Os pontos de entrada
   (`bot.py`, `bot_gui.py`, `interface.py`, `web_server.py`) e
   `server/desktop.py`/`server/overlay.py` já fazem isso; preserve a ordem dos
   imports.
4. **Tkinter tem dono de thread.** Objetos Tk só podem ser usados na thread que
   criou o `Tk()`. O marcador do tester vive em `server/overlay.py`; a seleção de
   região abre e fecha o Tk dentro da própria requisição.
5. **Coordenadas são pixels reais da tela.** Use `controller.position = (x, y)`
   (absoluto). Nunca troque por `controller.move(dx, dy)` (relativo).
6. **Bot em execução bloqueia edição.** Com a thread viva, a API rejeita troca de
   modo/teclas/pontos e seleção de região (HTTP 409). Salvar calibração é
   permitido e vale para a próxima execução.
7. **Não destrua dados do usuário.** `calibration.json`, `capture_points.json`,
   `mimic/recordings/*.json` e os PNGs de `assets/` são medições/gravações reais.
   Nunca os sobrescreva em testes; a gravação só deve acontecer pelas ações
   explícitas de salvar/selecionar.
8. **Nunca ative o bot em teste automatizado.** Iniciar cria a thread em pausa;
   `toggle`/F6 começa a enviar teclas e cliques reais. Teste apenas
   iniciar → consultar estado → parar, e prefira o modo `keyboard_only`.
9. **Recortes inválidos devem ser recusados.** Use `usable_crop()` de
   `modules/calibration.py`; recortes vazios/uniformes/quase brancos indicam
   que a janela da interface foi capturada em vez do jogo.
10. **Log vai para stdout.** O servidor redireciona `sys.stdout` para o
    WebSocket; use `print(...)` no código do bot para que a mensagem apareça na
    interface.

## 3. Ambiente e comandos

Ambiente atual: Windows, Python 3.x com Tkinter, Node.js/npm instalados.

```powershell
# dependências Python
python -m pip install -r requirements.txt

# interface React (API + frontend compilado)
python web_server.py                 # http://127.0.0.1:8000
python web_server.py --port 8011 --no-browser

# desenvolvimento do visual (outro terminal)
cd web
npm install
npm run dev                          # http://127.0.0.1:5173 (proxy para :8000)
npm run build                        # gera web/dist, servido pelo FastAPI

# interfaces antigas
python bot_gui.py                    # controle
python interface.py                  # calibração visual
python bot.py                        # terminal, modo Teclado + mouse
python diagnose.py                   # diagnóstico de OCR/config
```

`npm run dev` assume a API em `127.0.0.1:8000` (veja `web/vite.config.js`).
`web/dist`, `web/node_modules` e `*.pyc` não entram no Git.

## 4. Mapa do repositório

| Caminho | Papel |
| --- | --- |
| `bot.py` | monta o `Bot`, hotkeys F6/ESC e loop principal |
| `config.py` | todos os parâmetros; calibração aplica valores nele |
| `calibration.json` | medidas e opções salvas pela calibração |
| `capture_points.json` | pontos (x, y) dos modos Capture/Honrado |
| `assets/` | templates PNG usados na visão computacional |
| `modules/bot/` | modos, estados, combate, loot flow, ciclo de vida |
| `modules/bot/mimic_mode/` | modo Mímico: fluxo, ciclo de gravação/reprodução e instruções |
| `modules/bot/megazord_mode/` | Megazord: Mímico + Honrado + rajadas do Gatuno |
| `modules/bot/crazy_mode/` | Crazy: deslizes e inversão sobre uma gravação do Mímico |
| `modules/bot/fulano_mode.py` | Fulano: print no WhatsApp ao detectar jogador ou mensagem |
| `modules/bot/hunter_mode.py` | Hunter x Hunter: caça e navegação até escadas/cordas |
| `modules/mimic/reactions.py` | reações por imagem do Mímico (dados em `mimic/reactions/`) |
| `modules/mimic/` | gravação, reprodução e armazenamento das sequências do Mímico |
| `modules/gui/mimic.py` | controles do Mímico na janela Tk |
| `mimic/mobile.py` | Mímico no Android via Termux + ADB (sem interface desktop) |
| `modules/mimic/android/` | backend ADB: comandos, parser do `getevent`, gravação e reprodução |
| `android/` | APK nativo do Mímico: acessibilidade, gravação, reprodução e controles flutuantes |
| `modules/capture/` | `ScreenCapture`, visão, templates e debug |
| `modules/death/` | BattleMenu, OCR, barra de vida e decisão |
| `modules/tracker/` | seleção/rastreamento do inimigo |
| `modules/loot/` | painel, células, coleta e fechamento |
| `modules/calibration.py` | carga/salvamento e aplicação em `config.py` |
| `modules/calibration_ui/` | campos, picker, layout e ações da calibração Tk |
| `modules/gui/` | GUI Tk de controle, runner, log e pontos |
| `modules/attack_keys.py` | parsing único de teclas (`split_keys`) |
| `modules/bobby/` | posições e casamento das imagens do captcha do BobbyFischer |
| `modules/ui/target_overlay.py` | marcador azul/vermelho do modo tester |
| `bobby_calibrate.py` | assistente de terminal para medir as 8 posições do Bobby |
| `server/controller.py` | estado, ações do bot, pontos e broadcast |
| `server/api.py` | rotas REST, WebSocket e arquivos do React |
| `server/calibration_service.py` | calibração visual via web |
| `server/desktop.py` | minimizar/restaurar navegador e selecionar na tela |
| `server/overlay.py` | overlay do tester em thread Tk própria |
| `web/src/api.js` | todas as chamadas HTTP do React |
| `web/src/App/` | `index.jsx` com estado global, abas e WebSocket |
| `web/src/components/` | `index.jsx` por componente; subcomponentes e helpers em pastas próprias (`Card/`, `functions/`) |
| `web/src/styles.css` | estilos globais e compartilhados por 2+ componentes (variáveis em `:root`) |
| `web/src/**/styles.module.css` | estilos exclusivos de cada componente |
| `captcha/` | subprojeto separado; não faz parte do fluxo principal |
| `python` | artefato vazio de 0 bytes; ignore (não delete sem pedir) |

## 5. Backend e contrato da API

Rotas principais (FastAPI, `server/api.py`):

| Método/rota | Uso |
| --- | --- |
| `GET /api/state` | retrato completo (modos, teclas, pontos, status, resumo) |
| `PUT /api/mode` / `PUT /api/attack-keys` / `PUT /api/loop-interval` | escolhas da próxima execução |
| `POST /api/bot/start` | cria a thread já **pausada** |
| `POST /api/bot/toggle` | equivalente a F6 (ativar/pausar) |
| `POST /api/bot/stop` | encerra a thread e esconde o overlay |
| `POST /api/capture-points/pick` / `DELETE /api/capture-points/{i}` | pontos |
| `GET /api/calibration` | campos, opções, prévia, pendências |
| `POST /api/calibration/{preview,pick,clear,save}` | calibração |
| `GET /api/calibration/assets/{name}` | PNG de exemplo (nome validado) |
| `WS /ws` | mensagens `hello`, `status`, `log`, `target` |

Regras ao mexer no backend:

- `AppController` é dono do estado. Chame métodos dele a partir das rotas; não
  replique lógica de start/stop no frontend.
- Threads do bot/Tk publicam com `controller.publish(...)` (thread-safe).
  `broadcast`/`watch_status` rodam no loop do servidor.
- `ControllerError` → HTTP 409; `CalibrationError` → 422; campo/arquivo
  desconhecido → 404. Mantenha esse padrão em rotas novas.
- Rotas são `def` síncronas de propósito (FastAPI usa threadpool) para não
  travar o loop durante captura/Tk/clique.
- O WebSocket só envia; mensagens recebidas são ignoradas (keep-alive).
- O catch-all SPA valida o caminho dentro de `web/dist`; não remova essa
  proteção nem sirva arquivos fora da pasta.
- Ao adicionar uma rota, atualize `web/src/api.js` e o componente que a usa.
- `status.running` = thread viva; `status.active` = evento `running` setado.
  Após `start`, o bot fica `paused` até `toggle`/F6 — isso é intencional.
- Logs do `print` passam pelo `_StdoutTee`; evite prints duplicados no servidor.

## 6. Frontend React

- React 19 + Vite 8, sem framework de UI e sem dependências novas sem
  necessidade real.
- Chamadas HTTP somente via `web/src/api.js` (mensagens de erro já viram
  `Error`). Não espalhe `fetch` pelos componentes.
- O estado global vem de `GET /api/state` + WebSocket (`hello`/`status`); ações
  retornam o estado novo e atualizam a tela.
- Textos e mensagens em português (pt-BR), tom direto.
- CSS: cada componente tem seu `styles.module.css`; no JSX use
  `styles.classe`. Só estilos usados por 2+ componentes ficam em `styles.css`.
  Use variáveis de `:root`, classes BEM-like (`card__header`, `button--primary`)
  e respeite `prefers-reduced-motion` e foco visível.
- Ícones vêm de `lucide-react`; não recrie SVGs locais nem adicione outra
  biblioteca de ícones.
- Calibração: ao selecionar/limpar, o snapshot novo atualiza os campos, mas não
  descarte edições locais de colunas/linhas/opções (não sincronize esses
  estados em `pick`/`clear`).
- Toda ação demorada deve ter estado `busy` e feedback (toast/overlay).
- Depois de mexer no visual, rode `npm run build`; o FastAPI serve `web/dist`.
  Sem build, a API mostra uma página de instruções.

## 7. Convenções de código

Python:

- `from __future__ import annotations` no topo de módulos novos.
- Type hints e docstrings curtas em português; identificadores em inglês.
- 4 espaços, imports em grupos (stdlib, terceiros, projeto).
- `pathlib.Path` para arquivos; JSON em UTF-8, `ensure_ascii=False`, indent 2.
- Exceções amplas só com comentário `# noqa: BLE001` (padrão do projeto).
- Prefira helpers compartilhados (`modules/attack_keys.py`,
  `modules/calibration.py`) a regras duplicadas entre Tk e React.

JavaScript/React:

- 2 espaços, aspas simples, sem ponto e vírgula (estilo atual).
- Componentes em PascalCase; funções/arquivos auxiliares em camelCase.
- Exporte o componente principal como `default` e ícones/utilitários nomeados.
- Mantenha acessibilidade: `type="button"`, `aria-label`, `role`, `disabled`.

Dados:

- Chaves de calibração em `UPPER_SNAKE_CASE`; modos em `snake_case`; tipos de
  mensagem WS em minúsculas.
- Não renomeie chaves existentes sem migrar `calibration.json`,
  `config.py` e ambas as interfaces.

## 8. Receitas rápidas

**Novo modo de bot**
1. Adicione o valor em `BotMode` e uma entrada em `MODES` com capacidades.
2. Ajuste o comportamento em `modules/bot/` consultando as capacidades.
3. As duas interfaces listam modos automaticamente; confirme no React e no Tk.

**Novo campo de calibração**
1. Adicione em `FIELDS` (`modules/calibration_ui/fields.py`) com
   `key`/`label`/`mode` e, se aplicável, `template`/`use_region`.
2. Defina o padrão em `config.py` e o tratamento em `modules/calibration.py`.
3. Se for template obrigatório, inclua em `REQUIRED_TEMPLATES`.
4. Teste prévia/salvar nas duas interfaces — sem salvar dados reais de teste.

**Novo endpoint**
1. Crie o método no `AppController` (ou `CalibrationService`) com validações.
2. Adicione o modelo Pydantic e a rota em `server/api.py`.
3. Atualize `web/src/api.js` e o componente; use um `busy` específico.
4. Se a ação muda o estado global, publique `status` ou retorne o estado novo.

**Novo template PNG**
1. Escolha um nome estável em `assets/`.
2. Registre em `FIELDS` (e `REQUIRED_TEMPLATES` se indispensável).
3. A captura deve validar com `usable_crop`; o bot só deve usar o arquivo se
   existir.

## 9. Verificação antes de concluir

```powershell
# sintaxe/imports
python -m compileall -q server web_server.py modules/attack_keys.py
python -c "from server.api import app; print('rotas:', len(app.routes))"

# API sem ativar o bot (modo seguro)
python -c "from fastapi.testclient import TestClient; from server.api import create_app; c=TestClient(create_app()); print(c.get('/api/state').status_code, c.get('/api/calibration').status_code)"

# frontend
cd web
npm run build
```

Teste de servidor real (porta separada, sem navegador):

```powershell
python web_server.py --port 8011 --no-browser
# em outro terminal: GET /api/state, GET /api/calibration, WS /ws
```

- Não chame `POST /api/capture-points/pick` nem `/api/calibration/pick` em teste
  automatizado: eles minimizam janelas e esperam clique/arraste do usuário.
- Não chame `/api/calibration/save` em teste: grava `calibration.json` e PNGs.
- Se iniciar o bot, use `keyboard_only`, não chame `toggle` e pare em seguida;
  aguarde a thread encerrar (o status muda via WS em até ~1s).
- Confirme que o React monta com o build novo (pode usar Chrome headless com
  `--dump-dom`) e que a página servida tem o `#root`.

## 10. Armadilhas conhecidas

- **Windows + DPI:** sem `make_dpi_aware`, captura e cursor divergem.
- **Tk em thread errada:** causa erros intermitentes; use a thread do overlay ou
  a própria requisição, nunca o loop do bot.
- **F6/ESC globais:** pertencem ao bot; iniciar vários bots deixa listeners
  concorrentes. Pare antes de trocar modo/teclas.
- **BattleMenu:** os campos com `use_region` exigem `BATTLE_MENU_REGION` medido;
  sem ele, o fluxo pede um arraste.
- **Pontos de captura:** máximo `CAPTURE_POINTS_MAX` (16), persistidos após cada
  adição/remoção; o índice da API é base 0 (a tela mostra 1-based).
- **Teclas de ataque:** sempre pelo menos uma; `split_keys` deduplica e mantém
  nomes como `space`, `enter`, `f1`.
- **`.pyc` versionados:** o repositório tem alguns bytecodes antigos no Git.
  O `.gitignore` cobre novos; evite incluir alterações de `__pycache__` no diff.
- **Portas:** Vite assume API em `:8000`; ao usar outra porta, ajuste o proxy ou
  rode o build e acesse direto a API.
- **`web/dist` ignorado:** clone novo exige `npm install && npm run build` para
  a interface completa.
- **Falha de recorte:** mensagem de imagem vazia/clara indica que a seleção
  pegou o navegador/Tk; recalibre com o jogo visível.
- **Dados do usuário:** não “conserte” coordenadas manualmente em JSON sem
  pedido; o caminho correto é a calibração.

## 11. Critério de conclusão

Antes de encerrar uma tarefa:

- [ ] A lógica nova está em Python e as duas interfaces continuam coerentes.
- [ ] Nenhum dado do usuário foi sobrescrito por teste.
- [ ] Nenhum bot foi ativado (teclas/cliques reais) durante a verificação.
- [ ] `compileall`, smoke da API e `npm run build` passam.
- [ ] Rotas erradas retornam 409/422/404 conforme o padrão.
- [ ] `README.md` foi atualizado se o uso mudou.
- [ ] `git status` mostra apenas mudanças intencionais (sem `pyc`, `dist`,
      `node_modules`).
