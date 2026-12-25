# Python OTP Bot

Automação em quatro etapas, orquestrada em um único ciclo:

1. **Controle**: F6 liga/desliga, ESC encerra; U, I, O e P em lote, com 1s de pausa antes de repetir.
2. **Morte**: compara o BattleMenu com duas imagens salvas; quando a informação extra do inimigo some, ele está morto.
3. **Loot**: localiza o painel em qualquer posição, clica na primeira célula ocupada até esvaziar e fecha pelo X.
4. **Integração**: ao fechar, volta ao combate imediatamente.

> Use apenas em servidor/ambiente onde automação é permitida.

## Como iniciar

### Interface React (recomendado)

A lógica continua toda em Python; o React é só a tela. O servidor FastAPI
executa o bot, a calibração e transmite o log por WebSocket.

```powershell
python web_server.py
```

O navegador abre sozinho em `http://127.0.0.1:8000`. Na primeira vez (ou depois
de mudar o visual), compile o frontend:

```powershell
cd web
npm install
npm run build
```

Para editar o visual com recarga automática, deixe o servidor Python rodando e,
em outro terminal:

```powershell
cd web
npm run dev
```

O Vite sobe em `http://127.0.0.1:5173` e encaminha `/api` e `/ws` para o Python.
A tela tem duas abas:

- **Controle**: modo, teclas de ataque, pontos de clique, iniciar/ativar/parar e
  o log em tempo real.
- **Calibração**: os mesmos campos, opções e prévia de `python interface.py`.
  Ao clicar em **Selecionar**, o navegador é minimizado, você arrasta a região
  no jogo e o Python grava a medida e o recorte.

Para usar a janela antiga, os comandos abaixo continuam funcionando:

```powershell
python bot_gui.py
# ou
python bot.py --gui
```

Há dez modos:

| Modo | O que faz |
| --- | --- |
| **Teclado + mouse (atual)** | U/I/O/P em lote (1s de pausa), detecta morte, clica direito nos 3 locais salvos até abrir o painel, coleta e fecha. |
| **Apenas teclado** | Só U/I/O/P, uma por vez, com pausa aleatória de 1 a 2s entre as teclas e tempo entre loops definido na interface. Não envia cliques e não mexe com loot. |
| **Tester (marcar alvo)** | U/I/O/P em lote (1s de pausa), sem loot, com marcador visual no inimigo: azul ao selecionar e vermelho ao abater. |
| **O mais honrado** | Percorre os pontos salvos pressionando apenas `Z`, com intervalos irregulares (±50ms), clique variando até 10px, trajeto de mouse não linear e ordem dos pontos sorteada a cada rodada. |
| **Gatuno** | A cada 0,5-1s pressiona Ctrl+S, Ctrl+A, Ctrl+W ou Ctrl+D, depois E (até 50ms) e mais 2 a 5 E (aleatório) com 0-100ms entre cada. Somente teclado. |
| **BobbyFischer** | Roda o Gatuno enquanto observa a tela; ao detectar `inicio_captcha`, pausa o Gatuno, pareia as 3 imagens superiores com as 3 inferiores, clica em cada par e confirma. |
| **Mímico** | Grava seus movimentos de mouse/teclado ou reproduz uma gravação escolhida, com opção de repetir em loop. F6 inicia e pausa; ao pausar uma gravação, ela é salva. |
| **Crazy** | Reproduz uma gravação do Mímico com deslizes: regras "tecla gatilho → tecla extra (chance%)" e, no loop, W↔S e A↔D invertem a cada volta. |
| **Megazord** | Reproduz o Mímico + O mais honrado; quando a gravação fica 5s sem W/A/S/D, roda o Gatuno por 10s. |
| **Za warudo** | A cada 10-15s (aleatório) pausa os outros modos, pressiona `G`, move o mouse até o ponto salvo e clica com o botão esquerdo; fica pausado enquanto o captcha é detectado/resolvido. |
| **Fulano** | Quando aparece um jogador ou uma mensagem no chat, pausa os outros modos e cola um print na conversa aberta do WhatsApp Web. Pode rodar junto com qualquer outro modo. |
| **Hunter x Hunter** | Anda com W/A/S/D enquanto não há inimigo no BattleMenu, usa Q/E, pressiona 3 a cada 10-20s e vai até escadas e cordas calibradas. |

Os modos são selecionáveis: clique para marcar e clique de novo para desmarcar.
Você pode rodar mais de um ao mesmo tempo (por exemplo, O mais honrado +
Teclado + mouse). Combinações que compartilham funções são recusadas: BobbyFischer já
inclui o Gatuno, e Megazord já inclui Mímico + O mais honrado + Gatuno. Também
só pode haver um modo de combate (Teclado + mouse, Apenas teclado ou Tester) por
vez.

No modo **tester**, um contorno azul aparece quando você seleciona o inimigo.
Quando o bot confirma a morte, ele vira um quadrado vermelho translúcido com o
texto **ABATIDO** na posição usada pelo bot. O marcador usa o clique original,
sem a correção da barra de vida, então não aparece deslocado para a direita.
Assim você confere se o ponto está sobre o cadáver. Nesse modo o bot não abre
loot, não envia cliques e não move o alvo pela barra.

F6 liga/desliga e ESC encerra em todos. O log aparece na própria janela.

### Modo O mais honrado

Na seção **Pontos (O mais honrado)**, clique em **Adicionar ponto**: a janela
fica em segundo plano e o próximo clique esquerdo na tela registra o ponto
`(x, y)` no log e na lista. Para remover, selecione o ponto na lista e clique em
**Remover ponto**. Máximo de 16 pontos. Os pontos ficam salvos em
`capture_points.json` para reaproveitar nas próximas aberturas.

1. A cada rodada, sorteia uma ordem nova e visita **todos os pontos uma vez**
   (nenhum fica de fora e nenhum repete dentro da rodada). A ordem não repete
   as já usadas; só volta a repetir depois de esgotar todas as combinações.
2. Pressiona **somente `Z`**, em intervalos que variam ±50ms.
3. Em cada ponto, arrasta o cursor até uma posição aleatória de até 10px para
   qualquer lado (x e y independentes), pressiona `Z` e clica com o botão
   esquerdo. O deslocamento imita um movimento humano: trajeto não linear, com
   desvios laterais, aproximação final ao alvo e intervalos irregulares entre os
   passos, em vez de teletransportar o cursor.
4. Os atrasos entre arrastar, teclar e clicar também variam ±50ms.
5. Nenhuma outra tecla é enviada: as teclas da interface são ignoradas neste
   modo.

Configuração em `config.py`: `HONRADO_KEY`, `HONRADO_KEY_INTERVAL`,
`HONRADO_POINT_INTERVAL`, `HONRADO_JITTER_SECONDS`,
`HONRADO_POSITION_JITTER_PX`, `HONRADO_MOVE_MIN_STEPS`,
`HONRADO_MOVE_MAX_STEPS`, `HONRADO_MOVE_STEP_PIXELS`,
`HONRADO_MOVE_WANDER_PX`, `HONRADO_MOUSE_HOLD_SECONDS` e os delays
`HONRADO_AFTER_*`.

### Modo Gatuno

Não usa mouse, pontos nem leitura de tela: só teclado.

1. A cada intervalo aleatório de 0,5s a 1s, pressiona `Ctrl+S` ou `Ctrl+A`
   (sorteado).
2. Entre 0 e 50ms depois, pressiona `E`.
3. Em seguida pressiona `E` mais 2 a 5 vezes (aleatório), com intervalos aleatórios de 0 a
   100ms entre cada repetição.

Configuração em `config.py`: `GATUNO_INTERVAL_MIN`, `GATUNO_INTERVAL_MAX`,
`GATUNO_CTRL_KEYS`, `GATUNO_FOLLOW_UP_KEY`, `GATUNO_AFTER_CTRL_DELAY_MIN`,
`GATUNO_AFTER_CTRL_DELAY_MAX`, `GATUNO_EXTRA_KEY_PRESSES_MIN/MAX`,
`GATUNO_EXTRA_KEY_DELAY_MIN` e `GATUNO_EXTRA_KEY_DELAY_MAX`.

### Modo BobbyFischer

O BobbyFischer reaproveita o Gatuno: continua enviando as teclas do Gatuno
enquanto observa a tela e, quando encontra `captcha/imgs/inicio_captcha.png`,
pausa o Gatuno, resolve o captcha e volta ao ciclo.

Antes de usar, meça uma única vez as oito posições. Você pode usar a aba
**Calibração** da interface React/Tk ou o assistente:

```powershell
python bobby_calibrate.py
```

O assistente pede, na ordem:

1. as três imagens superiores (arraste um retângulo em volta de cada uma);
2. as três imagens inferiores;
3. a área do desafio;
4. o botão confirmar (um clique).

Cada seleção é salva na hora em `calibration.json`; nas próximas execuções as
posições já medidas são puladas. Use `--force` para refazer todas. Depois que as
oito posições existem, o bot não pergunta mais nada.

Mantenha o jogo em primeiro plano e a janela do captcha no mesmo tamanho e
posição usados na calibração; o bot recorta as imagens exatamente pelas medidas
salvas. Para as seis imagens, arraste um retângulo em volta de cada uma (um
quadrado de tamanho parecido em todas ajuda no casamento).

Se a interface web já estiver aberta quando você usar o assistente, reinicie o
servidor para a aba Calibração mostrar os valores novos. O bot relê o
`calibration.json` ao iniciar, então as medidas já valem para a próxima execução
mesmo sem reiniciar.

Ao detectar o captcha, o BobbyFischer:

1. recorta as três superiores e as três inferiores usando posição e tamanho
   salvos;
2. gira cada superior de 2 em 2 graus e procura a melhor correspondência em
   uma janela ao redor de cada inferior, limitada pela área do desafio;
3. escolhe a combinação de três pares com maior similaridade, sem repetir uma
   inferior;
4. clica na superior e depois na inferior de cada par, com intervalo base de
   0,5s variando ±15ms e posição variando até 10px em x/y;
5. clica no botão confirmar;
6. após o captcha fechar, desloca o cursor 15–20px à direita, clica uma vez
   com o botão esquerdo e arrasta o mouse 170–250px para a direita;
7. volta a procurar o `inicio_captcha`.

Se o pareamento não atingir a similaridade mínima, ele não clica em nada e
tenta de novo alguns segundos depois. O template do `inicio_captcha` e os
limites ficam em `config.py` (`BOBBY_*`). A lógica de casamento está em
`modules/bobby/` e o comportamento do modo em `modules/bot/bobby_mode.py`.
O extra pós-captcha é configurado por `BOBBY_EXTRA_MOVE_MIN/MAX_PX`,
`BOBBY_EXTRA_DRAG_MIN/MAX_PX` e `BOBBY_EXTRA_BEFORE_DRAG_DELAY`.

Para o detector aprender com o captcha real, abra o card **BobbyFischer -
dataset** na aba Controle da interface React. Com a "área do desafio" calibrada, o
bot salva sozinho um recorte em `captcha/dataset/raw/` a cada captcha detectado
(um por aparição, antes de qualquer clique); o botão de captura manual continua
disponível e `BOBBY_AUTO_CAPTURE = False` desliga o automático. A partir de 10
recortes as mutações são geradas automaticamente. Para o modelo aprender com os
recortes novos, clique em **Treinar modelo**. O treino grava
`captcha/dataset/model.npz` com um kNN leve (miniaturas em cinza + grade de cor)
treinado com os recortes positivos, as mutações e negativos sem captcha. O card
mostra a validação (recortes reais deixados de fora do treino). O bot usa o
modelo quando ele está confiante e cai no detector antigo por templates quando
o modelo está ausente ou incerto. Para desligar o modelo, use
`BOBBY_DATASET_MODEL_ENABLED = False` em `config/bobby.py`.

### Modo Mímico

Grava e reproduz exatamente o que você faz com mouse e teclado. Na interface
React (ou na janela Tk), escolha **Mímico**, selecione **Gravar** ou
**Reproduzir** e, se for reproduzir, uma gravação da lista. Depois clique em
**Iniciar bot** e pressione **F6** para começar. F6 de novo pausa: ao pausar uma
gravação em andamento, ela é salva automaticamente. Marque **Repetir em loop**
para reproduzir a gravação continuamente até parar com F6. Entre as teclas
pressionadas há uma variação aleatória extra de 10 a 50 ms
(`MIMIC_KEY_JITTER_MIN`/`MAX` em `config/mimic.py`). A lixeira ao lado da lista
exclui a gravação escolhida, com confirmação.

As gravações ficam em `mimic/recordings/` como JSON (lista de eventos com o
atraso em milissegundos). F6 e ESC não entram na gravação, para não acionarem o
próprio bot durante a reprodução. O mímico não usa calibração nem loot, e só lê a
tela quando há reações cadastradas.

#### Reações por imagem

No cartão **Reações do Mímico** (React ou Tk), escreva uma mensagem que
identifique a situação, informe as teclas e clique em **Selecionar imagem** para
recortar da tela o que o bot deve reconhecer. Durante a reprodução, quando algo
parecido aparece:

1. a gravação para no ponto atual e solta as teclas/botões pressionados;
2. as teclas da reação são enviadas em ordem aleatória, com 100 ms a 1 s entre
   elas: uma vez cada ou, com **Repetir até a imagem sumir**, continuamente;
3. a gravação continua de onde parou.

A mensagem aparece no log; ela não é interpretada como instrução. No
comportamento "uma vez", a reação só dispara de novo depois que a imagem some.
As reações valem para o modo Mímico no desktop e ficam em `mimic/reactions/`
(fora do Git). A sensibilidade está em `MIMIC_REACTION_THRESHOLD`
(`config/mimic.py`).

### Mímico no Android (APK nativo)

O `android/` traz um app nativo em Kotlin + Jetpack Compose que dispensa Termux
e ADB: instale o APK, conceda acessibilidade, sobreposição e notificações, e use
os controles flutuantes sobre o jogo. A gravação direta por acessibilidade exige
Android 14+; em Android antigo ela usa **Shizuku ou root** (a reprodução funciona
a partir do Android 8). Para compilar e ver os detalhes, consulte
`android/README.md`.

### Alternativa: Termux + ADB

O núcleo do bot usa bibliotecas do Windows (`pynput`, `pyautogui`, `mss`), então
o `web_server.py` completo não roda no Termux. O modo Mímico tem um servidor
mobile próprio, feito só com a biblioteca padrão do Python e o `adb`:

1. Instale o **Termux** (F-Droid) e rode:

   ```bash
   pkg install python android-tools
   ```

2. Ative **Depuração sem fio** nas opções de desenvolvedor do Android.
3. Conecte o adb ao próprio celular:

   ```bash
   adb pair 127.0.0.1:PORTA_DE_PAREAMENTO CÓDIGO
   adb connect 127.0.0.1:PORTA_DE_CONEXÃO
   adb devices
   ```

   Aceite o pedido de autorização que aparece na tela.

4. No repositório, inicie o servidor mobile:

   ```bash
   python web_server.py --mobile-mimic
   # ou: python mimic/mobile.py
   ```

5. Abra `http://127.0.0.1:8765` no navegador do celular, escolha **Gravar** ou
   uma gravação e **Reproduzir**. Ao gravar, há uma contagem de 3 segundos para
   você trocar para o jogo; o toque no botão **Parar** é descartado da gravação.

A gravação usa `getevent` e a reprodução usa `input tap/swipe/keyevent`. O ADB
reproduz **um toque por vez**, então multitouch não é fiel, e os tempos podem
variar. Use `termux-wake-lock` para o Android não suspender o Termux durante a
gravação. Se houver mais de um touchscreen, defina `MIMIC_TOUCH_DEVICE`; para
escolher outro executável/ dispositivo, use `MIMIC_ADB` e `MIMIC_ADB_SERIAL`.

### Modo Crazy

Reproduz uma gravação do Mímico aplicando “deslizes”. Na interface, adicione
regras no formato:

- **tecla gatilho**: tecla que precisa ser pressionada na gravação;
- **tecla extra**: o que o Crazy pode enviar;
- **chance (%)**: probabilidade de o extra acontecer naquele pressionamento.

Exemplo: gatilho `W`, extra `Z`, chance `10` → sempre que a gravação pressionar
W, há 10% de chance de o Crazy pressionar Z.

Com o loop ligado, cada volta alterna a direção: na primeira, W/A/S/D saem
normais; na segunda, W↔S e A↔D; na terceira, voltam ao normal, e assim por
diante. As regras sempre leem a tecla **original** da gravação, antes da
inversão.

Configuração em `config/crazy.py`: `CRAZY_RULES_MAX`, `CRAZY_EXTRA_DELAY_MIN/MAX`,
`CRAZY_EXTRA_RELEASE_MIN/MAX` e `CRAZY_WASD_SWAP`.

### Modo Megazord

Combina três modos ao mesmo tempo:

1. **Mímico**: reproduz a gravação escolhida (o loop é opcional, como no
   Mímico).
2. **O mais honrado**: continua pressionando `Z` e visitando os pontos de
   clique cadastrados.
3. **Gatuno**: roda por **10 segundos** e para. Ele é disparado uma vez sempre
   que a gravação fica **5 segundos ou mais** sem pressionar `W`, `A`, `S` ou
   `D`. Quando uma dessas teclas volta a ser pressionada na gravação, o gatilho
   é rearmado.

O Megazord sempre reproduz a gravação; a opção **Gravar** do Mímico é ignorada
nesse modo. F6 inicia/pausa e ESC encerra, parando também as threads auxiliares.

Configuração em `config/megazord.py`: `MEGAZORD_WASD_KEYS`,
`MEGAZORD_GATUNO_GAP_SECONDS`, `MEGAZORD_GATUNO_BURST_SECONDS` e
`MEGAZORD_TICK_SECONDS`.

### Modo Fulano

Selecione **Fulano** junto com os modos que quiser vigiar. Antes de ativar:

- deixe o WhatsApp Web aberto na conversa que deve receber a foto, como aba
  ativa da janela do navegador (o título da janela precisa conter "WhatsApp");
- calibre as duas imagens do BattleMenu e configure o jogo para que ele mostre
  apenas jogadores. Nos modos que usam o BattleMenu para monstros (Teclado +
  mouse e Tester), a detecção de jogador fica desligada;
- para ser avisado quando conversarem com você, meça **Fulano: chat com
  jogadores** na aba **Calibração**. Escolha uma área que só mude com mensagens
  de jogadores (por exemplo, a aba de mensagens privadas): qualquer texto novo
  ali dispara o aviso, inclusive mensagens do sistema.

Quando um jogador fica visível por 2 s ou o chat muda, o Fulano pausa tudo, copia um print,
foca o WhatsApp, cola, envia e devolve o foco ao jogo. Se a janela em primeiro
plano não for o WhatsApp, nada é colado. O bot continua pausado até você apertar
F6. Com o Fulano ligado, o alerta próprio do Gatuno não é disparado. Os tempos
ficam em `config/fulano.py`.

### Modo Hunter x Hunter

- **Movimento**: W, A, S ou D em intervalos de 0 a 1 s, só quando o BattleMenu
  não está como `battle_menu_with_enemy`.
- **Ação**: Q ou E em intervalos de 0 a 1 s, com ou sem inimigo.
- **Tecla 3**: uma vez a cada 10 a 20 s.
- **Escadas e cordas**: capture **Hunter: escada** e/ou **Hunter: corda** na aba
  **Calibração** e meça a **Área do jogo (mapa)**. O bot considera o jogador no
  centro do mapa, calcula a distância em quadrados até a escada mais próxima,
  anda até ela e a usa com o botão direito. Se ficar bloqueado, desiste por 15 s.

`HUNTER_VIEW_TILES` em `config/hunter.py` precisa ser igual ao número de quadrados
visíveis no seu cliente (padrão 15x11). O Hunter não contorna obstáculos nem segue
rota traçada, e não combina com modos que também andam (Gatuno, BobbyFischer,
Mímico, Crazy e Megazord).

### Modo Za warudo

A cada intervalo aleatório de **10 a 15 segundos**:

1. pausa os outros modos (O mais honrado, Gatuno, BobbyFischer, Mímico,
   Crazy, Megazord e combate);
2. pressiona `G`;
3. move o mouse até um ponto sorteado a no máximo 10px do configurado, em
   qualquer direção (`ZA_WARUDO_POSITION_JITTER_PX`), e clica com o botão
   esquerdo. O trajeto é sempre uma curva sorteada, com ritmo irregular, nunca
   uma linha reta;
4. retoma os outros modos.

O captcha tem prioridade: se o BobbyFischer detectar o captcha (ou estiver
resolvendo), o Za warudo fica pausado e não inicia nem continua o ciclo; quando o
captcha termina, os modos são retomados. O ponto do clique é configurado no
campo **Za warudo: ponto do clique** da aba **Calibração** e salvo em
`calibration.json` (`ZA_WARUDO_POINT`). Os tempos e passos do movimento ficam em
`config/za_warudo.py`.

### Perfil e XP

Na interface React, uma barra de perfil fica sempre visível logo abaixo do
cabeçalho, tanto na aba **Controle** quanto na aba **Calibração**. Ela mostra a
foto de perfil, o apelido (editável a qualquer momento), o nível e a barra de XP.

- Enquanto o bot está **ativo** (ligado com F6; apenas iniciar a thread pausada
  não conta), o usuário ganha **1 XP por segundo**.
- O nível começa em 1 e não tem limite. O XP para subir de nível é:
  - níveis 1 a 9: `10 × nível` (10 a 90 XP);
  - níveis 10 a 19: `nível²` (100 a 361 XP);
  - níveis 20 a 29: `nível³` (8.000 a 24.389 XP);
  - a cada faixa seguinte de 10 níveis o expoente sobe 1 (30–39 à quarta
    potência etc.), ou seja, `nível ** (nível // 10 + 1)` a partir do nível 10.
- O apelido e a foto (PNG quadrado de até 256×256, recortado ao enviar) são
  salvos em `profile.json` e `profile_avatar.png`, ambos ignorados pelo Git.

Rotas da API: `GET /api/profile`, `PUT /api/profile/nickname`,
`PUT /api/profile/avatar` e `GET /api/profile/avatar`. A lógica de XP e
persistência fica em `modules/profile.py`.

### Efeitos sonoros

O bot dispara os arquivos de `assets/sounds/` nos seguintes eventos:

- **`botOn.mp3`**: ao ligar o bot com F6 (ou o botão Ativar).
- **`botOff.mp3`**: ao desligar o bot com F6 (ou o botão Pausar).
- **`zaWarudo.mp3`**: quando o Za warudo assume a ação e pausa os outros modos.
- **`L-Theme.m4a`**: em loop quando o BobbyFischer detecta o captcha; para
  quando o captcha é resolvido (ou o bot é pausado/encerrado).
- **`gomenAmanai.mp3`**: uma vez por captcha se o bot passar 20s ou mais
  tentando resolvê-lo sem conseguir.

Os sons são controlados por `modules/sounds.py` e configurados em
`config/sounds.py` (`SOUNDS_ENABLED`, `SOUNDS_VOLUME` e
`SOUND_CAPTCHA_FAILURE_SECONDS`). No Windows, os MP3 tocam pelo MCI e o tema do
captcha usa um processo PowerShell/WPF em loop (`modules/sound_loop.ps1`) para
poder ser interrompido no meio.

### Música de fundo

Na aba **Controle** (React em **Música de fundo**, ou a seção de mesmo nome na
janela Tk), clique em **Definir música**. A janela de seleção abre na pasta
**Downloads** do usuário e aceita arquivos `.mp3` e `.m4a`.

- A música escolhida toca **em loop enquanto o bot está ativo** (ligado com F6
  ou pelo botão Ativar). Pausar com F6/Parar encerra a música; retomar com F6
  volta a tocá-la.
- Se nenhuma música estiver definida, nenhuma música de fundo toca.
- O botão **Remover** apaga a escolha; **Trocar música** abre novamente o
  seletor. A troca vale na hora se o bot estiver ativo.
- O caminho absoluto é salvo em `music.json` (ignorado pelo Git); o áudio não é
  copiado para o projeto.
- MP3 toca em loop pelo MCI (`play ... repeat`) e M4A pelo mesmo reprodutor
  WPF/PowerShell em loop dos efeitos. O volume fica em
  `SOUNDS_MUSIC_VOLUME` (`config/sounds.py`).

Rotas da API: `GET /api/music`, `POST /api/music/pick` e
`DELETE /api/music`. A persistência fica em `modules/music.py` e a seleção
nativa em `server/desktop_pick.py` (`pick_audio_file`).

### Teclas de ataque na interface

Na seção **Teclas de ataque** da janela, digite uma ou mais teclas separadas
por espaço ou vírgula (ex.: `u i o p a` ou `x, y, z`) e clique em **Adicionar**.
A lista mostra as teclas em uso e o log registra cada inclusão. Para tirar uma
tecla, selecione-a na lista e clique em **Remover** (ou digite a tecla no campo
antes de remover). Sempre resta pelo menos uma tecla. Nomes aceitos pela
biblioteca `keyboard`, como `space`, `enter` e `f1`, também funcionam.

As teclas escolhidas valem para a próxima execução iniciada pela janela; o
terminal (`python bot.py`) continua usando `ATTACK_KEYS` do `config.py`.

No modo **Apenas teclado**, o campo **Tempo entre loops** define quantos segundos
(de 1 a 3600; padrão 1) o bot espera entre a última tecla de um loop e o início
do próximo. Entre uma tecla e outra a pausa é sempre sorteada de 1 a 2s, inclusive
depois do ESC que abre cada loop (`ESCAPE_BEFORE_ATTACK`). Na interface React,
clique em **Salvar** com o bot parado; na Tk, o valor é lido ao clicar em
**Iniciar**. Como as teclas, o valor volta ao padrão ao reabrir a interface.
A rota é `PUT /api/loop-interval` (`{"seconds": 5}`).

Quando o BattleMenu estiver igual a `battle_menu_no_enemy.png`, o bot usa
somente `o`, `u` e `a` (limitados às teclas permitidas na interface). Se o
BattleMenu estiver diferente ou não estiver calibrado, ele usa todas as teclas
permitidas. A cada disparo o estado é reavaliado em tempo real; o log mostra
`[Teclas] BattleMenu ...` e, quando há mudança, `[Teclas] Combate usando: ...`.

Se preferir o terminal, o comando antigo continua igual:

```powershell
python bot.py
```

Ele usa o modo **Teclado + mouse**. Para usar outro modo pelo código:

```python
from bot import Bot
from modules.bot.modes import BotMode

Bot(mode=BotMode.KEYBOARD_ONLY).run()
```

## Estrutura do código

`bot.py` só monta o objeto e inicia o loop. A lógica está em pacotes dentro de
`modules/`:

| Arquivo | Responsabilidade |
| --- | --- |
| `modules/bot/base.py` | contrato de atributos/métodos compartilhado |
| `modules/bot/components.py` | cria captura, tracker, detectores, combate e coletor |
| `modules/bot/input.py` | F6/ESC, cliques sintéticos e ESC seguro |
| `modules/bot/modes.py` | tipos de bot e capacidades de cada modo |
| `web_server.py` | ponto de entrada da API que serve a interface React |
| `server/api.py` | rotas REST, WebSocket e arquivos compilados do React |
| `server/controller.py` | estado, ações do bot, pontos e log em tempo real |
| `server/calibration_service.py` | calibração visual exposta para a web |
| `server/desktop.py` | minimiza o navegador e seleciona regiões na tela |
| `server/overlay.py` | marcador do modo tester em uma thread Tk própria |
| `web/` | interface React (Vite): controle, calibração e log |
| `bot_gui.py` | ponto de entrada da janela (reexporta `BotApp` e `main`) |
| `modules/gui/tk.py` | importação única do Tkinter com mensagem amigável |
| `modules/gui/base.py` | contrato compartilhado pelos mixins da interface |
| `modules/gui/layout.py` | widgets: modos, botões, status e log |
| `modules/gui/log.py` | fila de prints, redirecionamento do stdout e área de log |
| `modules/gui/runner.py` | thread do bot, eventos, overlay e botões iniciar/parar |
| `modules/gui/mimic.py` | escolha de gravar/reproduzir e lista de gravações no Tk |
| `modules/gui/crazy.py` | editor de regras do Crazy no Tk |
| `modules/gui/app.py` | composição final de `BotApp` |
| `interface.py` | ponto de entrada da calibração (reexporta `CalibratorApp` e `main`) |
| `modules/calibration_ui/fields.py` | campos medidos, textos das opções e exemplos obrigatórios |
| `modules/calibration_ui/base.py` | contrato compartilhado pelos mixins da calibração |
| `modules/calibration_ui/picker.py` | janela transparente para arrastar a seleção |
| `modules/calibration_ui/layout.py` | widgets: campos, opções, prévia e botões |
| `modules/calibration_ui/preview.py` | prévia dos valores que serão salvos |
| `modules/calibration_ui/actions.py` | selecionar, limpar e salvar calibração |
| `modules/calibration_ui/app.py` | composição final de `CalibratorApp` |
| `modules/bot/states.py` | enum dos estados |
| `modules/bot/state_machine.py` | transições combate → loot → coleta → fechar |
| `modules/bot/loot_flow.py` | abertura do cadáver e retorno ao combate |
| `modules/bot/lifecycle.py` | listeners, console e loop principal |
| `modules/bot/gatuno_mode.py` | ciclo de teclas do Gatuno |
| `modules/bot/bobby_mode.py` | Gatuno + detecção e resolução do captcha |
| `modules/bot/mimic_mode/` | fluxo do estado Mímico, início/fim da gravação e textos |
| `modules/bot/megazord_mode/` | fluxo do Megazord, reprodução combinada e threads do Honrado/Gatuno |
| `modules/bot/crazy_mode/` | fluxo e reprodução do Crazy com regras de deslize |
| `modules/bot/fulano_mode.py` | aviso com print no WhatsApp |
| `modules/windows_focus.py` | busca e foco de janelas pelo título |
| `modules/bot/hunter_mode.py` | caça: movimento, ações e navegação até escadas/cordas |
| `modules/bot/za_warudo_mode.py` | ciclo do Za warudo: pausa os modos, tecla G, movimento e clique |
| `modules/mimic/recorder.py` | escuta global de mouse/teclado durante a gravação |
| `modules/mimic/player.py` | reprodução dos eventos com os atrasos gravados |
| `modules/mimic/reactions.py` | reações por imagem: armazenamento, detecção e teclas |
| `modules/mimic/storage.py` | lista, lê e salva gravações em `mimic/recordings/` |
| `modules/mimic/crazy.py` | regras do Crazy: inversão WASD e extras aleatórios |
| `modules/mimic/events.py` | serialização das teclas/botões e execução de um evento |
| `modules/mimic/android/commands.py` | chamadas ao adb e descoberta de dispositivos |
| `modules/mimic/android/input_parser.py` | parser do `getevent`, resolução e coordenadas |
| `modules/mimic/android/recorder.py` | gravação de toques no Android via ADB |
| `modules/mimic/android/player.py` | reprodução no Android via `input` |
| `mimic/mobile_state.py` | estado da gravação/reprodução do servidor mobile |
| `mimic/mobile_http.py` | rotas HTTP da página mobile |
| `mimic/mobile.py` | ponto de entrada do servidor mobile (Termux) |
| `mimic/console/` | menu, sessão e hotkey F6 do app de console |
| `mimic/mobile.html` | página mobile de gravar/reproduzir |
| `modules/bobby/positions.py` | chaves e leitura das posições salvas |
| `modules/bobby/dataset.py` | captura de recortes, mutações e status do dataset |
| `modules/bobby/model.py` | modelo kNN (treino, validação e classificação) |
| `modules/bobby/solver.py` | rotação, casamento e escolha dos três pares |
| `bobby_calibrate.py` | assistente de primeira execução do BobbyFischer |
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
| `modules/death/battle_menu.py` | morte pela imagem do BattleMenu com e sem inimigo |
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
| `modules/ui/target_overlay.py` | marcador visual do alvo no modo tester |
| `modules/profile.py` | perfil do usuário: apelido, avatar, XP por segundo ativo e níveis |
| `modules/sounds.py` | efeitos sonoros, tema do captcha e música de fundo em loop |
| `modules/sound_loop.ps1` | reprodutor WPF em loop usado para M4A e tema do captcha |
| `config/sounds.py` | caminhos dos sons, volumes, ativação e limite de 20s do captcha |
| `modules/music.py` | música de fundo escolhida pelo usuário e `music.json` |
| `modules/gui/music.py` | seção de música de fundo na janela Tk |
| `server/controller/profile.py` | ações de perfil no controlador e publicação do estado |
| `server/api/routes_profile.py` | rotas REST de perfil, apelido e avatar |
| `server/controller/music.py` | ações da música de fundo no controlador |
| `server/api/routes_music.py` | rotas REST de seleção e remoção da música |
| `web/src/components/ControlPanel/MusicCard/` | botão Definir música e status na aba Controle |
| `web/src/App/ProfileBar/` | barra de perfil sempre visível abaixo do cabeçalho |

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

Abra o jogo com o painel de loot visível e o BattleMenu aparecendo na tela.
Rode:

```powershell
python interface.py
```

Na janela:

1. Clique em **Selecionar** e arraste sobre cada exemplo:
   - **Topo/borda do painel** → `assets/loot_panel_top.png`;
   - **Botão X** → `assets/close_button.png`;
   - **1ª célula vazia** → `assets/empty_slot.png`;
   - **BattleMenu (área fixa)** → marque uma vez o retângulo do BattleMenu;
   - **Barra de vida do alvo** → `assets/target_bar.png` (opcional, serve
     só para acompanhar o inimigo que se move).
2. Com um inimigo vivo aparecendo no BattleMenu, clique em **Selecionar** em
   **BattleMenu com inimigo** (`assets/battle_menu_with_enemy.png`). A janela
   captura sozinha o mesmo retângulo marcado no passo 1.
3. Sem o inimigo no BattleMenu, clique em **Selecionar** em
   **BattleMenu sem inimigo** (`assets/battle_menu_no_enemy.png`). É essa
   comparação que diz ao bot que o inimigo morreu.
4. Marque os **1º, 2º e 3º locais de clique no loot**: são os pontos onde o
   bot vai clicar com o botão direito quando abater um inimigo, nessa ordem.
   Ele para no primeiro que abrir o painel e passa a clicar nos itens.
   Escolha lugares do mapa onde um cadáver costuma aparecer; eles ficam
   salvos no `calibration.json` e não precisam ser refeitos a cada partida.
5. Preencha **Colunas** e **Linhas** da grade.
6. Clique em **Salvar tudo**.

Com as duas imagens do BattleMenu, o bot ignora o "Loot of" e a barra. A regra
é literal:

- BattleMenu **diferente** de `assets/battle_menu_no_enemy.png` → há inimigo e a
  detecção é armada;
- BattleMenu voltou a ser **igual** a `assets/battle_menu_no_enemy.png` → o
  inimigo morreu e o bot clica direito nos 3 locais salvos.

**Não precisa capturar um tipo de inimigo por imagem**: as duas fotos só ensinam
ao bot *onde* o inimigo aparece; qualquer nome/barra nessa mesma faixa conta
como inimigo. Se cada tipo aparecesse em uma linha diferente, aí seria preciso
ampliar a área capturada. Sem as duas imagens, o bot avisa no console e continua
com a regra antiga.

No log da janela (ou no console) aparece
`[BattleMenu] battle_menu_no_enemy -> battle_menu_with_enemy ...` quando o inimigo
aparece e a linha inversa quando ele morre. Em seguida aparece
`[Morte] BattleMenu: battle_menu_with_enemy -> battle_menu_no_enemy ...`,
`[Loot] local 1/3: ...` para cada coordenada salva e, ao abrir o painel,
`[Loot] painel aberto no local ...; próximos locais serão ignorados`. Cada item
coletado também é anunciado com `[Loot] item N: ...`. Se as linhas do BattleMenu
não aparecerem, a imagem calibrada e a área capturada não estão batendo —
refaça os dois exemplos na interface.

O `calibration.json` guarda preferências (linhas, colunas e caixas), as regiões
de segurança **Área do jogo (mapa)** e **Chat / log**, os **3 locais de clique**,
a área do BattleMenu com suas duas imagens e o ponto do clique do **Za warudo**
(**Za warudo: ponto do clique**). Mapa e chat só impedem cliques
fora do jogo; os locais de clique abrem o baú; o BattleMenu decide a morte.
As demais coordenadas X/Y **não são usadas como âncora**: a janela pode mudar
de lugar, então o bot procura os exemplos na tela inteira — exceto o
BattleMenu, que precisa do mesmo retângulo das duas imagens. Se você mover ou
redimensionar o jogo, refaça as marcações. Depois rode:

```powershell
python bot.py
```

Se `python interface.py` reclamar de Tkinter: no Windows reinstale o Python
marcando “tcl/tk and IDLE”; no WSL rode `sudo apt install python3-tk` (com WSLg).

### Calibração manual (opcional)

Se preferir o terminal:

```powershell
python calibrate.py loot_panel_top
python calibrate.py close_button
python calibrate.py empty_slot
python calibrate.py target_bar
```

As coordenadas impressas servem só para conferir o recorte; não precisa copiá-las
para o `config.py`.

## Detecção por imagem (padrão)

| Arquivo em `assets/` | O que o bot faz com ele |
| --- | --- |
| `loot_panel_top.png` | Procura o topo do painel em qualquer posição da tela e mede a altura pela moldura. |
| `close_button.png` | Localiza o X dentro do painel encontrado; nunca usa offset fixo. |
| `empty_slot.png` | Mede tamanho e espaçamento da grade pelas células vazias encontradas no painel. |
| `target_bar.png` | Confirma a barra do alvo perto do último clique; ignora barras distantes. |

O que muda na prática:

- **Painel**: encontrado pelo exemplo do topo; se falhar, usa bordas retas como
  fallback (`USE_CONTOUR_FALLBACK`).
- **Botão X**: casado por imagem dentro do painel; o fallback por offset só
  serve para emergência.
- **Células ocupadas**: a grade é medida pelo exemplo de célula vazia; se não
  houver exemplo, as células são comparadas entre si
  (`GENERIC_RELATIVE_MIN_GAP`, `GENERIC_RELATIVE_FRACTION`).
- **Barra do alvo**: procurada por imagem perto do clique. Sem o arquivo, a cor
  só é aceita dentro do recorte local e o rastreamento de movimento não parte
  de uma mancha qualquer na tela.
- **Morte**: continua usando o texto estável `Loot of` via OCR.

O fallback por OCR (`USE_OCR_PANEL_ANCHOR`) vem desligado porque a mensagem de
morte no chat também contém "Loot of".

Se o painel mudar de tamanho, atualize só os exemplos; não meça offsets. Para
depurar, ligue `SAVE_DEBUG_IMAGES = True`: as imagens anotadas vão para `debug/`
(verde = vazio, vermelho = ocupado).

### Por que apareceu "Painel pelo botão X"

Isso significa que `loot_panel_top.png` **não casou** e o bot usou o X como
último recurso. Um X genérico na interface pode reconstruir um retângulo alto
(chat, mapa etc.) e gerar cliques em lugares errados. Por padrão esse caminho
está desligado (`USE_CLOSE_TEMPLATE_AS_PANEL_ANCHOR = False`), o fallback por
contornos também (`USE_CONTOUR_FALLBACK = False`) e o painel precisa ser largo
e baixo (`PANEL_MAX_HEIGHT`, `PANEL_MAX_ASPECT`, `PANEL_MIN_FRAME_SCORE = 4`).

Se aparecer essa mensagem, recapture **Topo/borda do painel** na interface.
O X continua servindo para **clicar** em `close_button.png`, mas não deve ser
usado para localizar o painel.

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

Para o rastreamento funcionar, capture **Barra de vida do alvo** na interface
enquanto o inimigo está selecionado. O bot procura essa imagem perto do clique,
aceita apenas correspondências dentro de `BAR_MATCH_MAX_DISTANCE` e nunca deixa
a correção sair da área do jogo ou entrar no chat. Sem o arquivo
`assets/target_bar.png`, ele não "puxa" o alvo para objetos coloridos da tela.

Se a barra de outro monstro aparecer mais perto, desligue
`TRACK_BAR_MOVEMENT` em `config.py` e deixe só os cliques ao redor
(`LOOT_OPEN_SEARCH_OFFSETS`). Ative `VERBOSE_DEATH = True` para ver no console
cada correção e o valor exato de `Abrindo loot em (x, y).`.

### As teclas não funcionam no jogo

O bot usa a biblioteca `keyboard` (`keyboard.send`, que pressiona **e solta**
cada tecla; `keyboard.press` sozinho deixaria a tecla presa e o jogo agiria sem
parar). Se aparece `Combate: u, i, o, p` no console, o bot **está enviando** as
teclas. Nesse caso, verifique:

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
Depois do lote completo o bot aguarda `ATTACK_INTERVAL` (1s por padrão) antes
de repetir; no modo O mais honrado, `Z` segue o próprio intervalo
(`HONRADO_KEY_INTERVAL`) e o trajeto até os pontos tem jitter.

O rastreamento ignora cliques fora da área do jogo, cliques na interface, cliques no
painel de loot, cliques do próprio bot e seleções cuja barra de vida não apareceu
(`REQUIRE_BAR_CONFIRMATION`). Se ainda não calibrar a barra, mude essa opção para
`False` — nesse caso a posição é aceita na hora.

Mover o mouse para o canto superior esquerdo aciona o fail-safe do PyAutoGUI e pausa o bot.

### Posição do mouse nos cliques

A calibração e o bot usam **pixels reais** da tela. O bot coloca o cursor com
`controller.position = (x, y)` do `pynput`, que é uma posição **absoluta**
(`SetCursorPos`). Não use `controller.move(dx, dy)`: ele é **relativo**, soma um
deslocamento à posição atual e faz o clique cair longe do ponto marcado.

`bot.py`, `bot_gui.py`, `interface.py` e `modules/capture/capture.py` chamam
`make_dpi_aware()` **antes** de importar `pyautogui`/`pynput`, para manter a
captura e o cursor na mesma resolução.

Se aparecer o aviso `cursor em ... ao tentar ...`, rode o bot e a calibração na
mesma resolução/escala do Windows e refaça os 3 pontos em `python interface.py`.

## Estrutura

```
web_server.py               API + interface React (FastAPI/uvicorn)
server/                     estado do bot, calibração e WebSocket
web/                        interface React (Vite)
mimic/                      gravações e app de console do Mímico
modules/mimic/              gravação/reprodução compartilhada pelo Mímico
android/                    APK nativo do Mímico (Kotlin + Compose)
bot.py                      montagem e F6/ESC
config.py                   todos os parâmetros ajustáveis
calibrate.py                captura de templates
modules/combat.py           teclas U/I/O/P
modules/tracker/            seleção válida do inimigo
modules/death/              BattleMenu + OCR + barra de vida + decisão
modules/loot/               painel, botão X e grade
modules/capture/            captura e visão computacional
modules/dpi.py              correção de DPI no Windows
modules/calibration.py      calibration.json → config.py
```
