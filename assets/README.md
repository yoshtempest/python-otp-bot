# Exemplos de imagem

O bot procura estes recortes na tela inteira: **não usa X/Y fixo**. Gere-os com
`python interface.py` (recomendado) ou no terminal:

```powershell
python calibrate.py loot_panel_top
python calibrate.py close_button
python calibrate.py empty_slot
python calibrate.py target_bar
```

Arraste o retângulo sobre o elemento e confirme com ENTER. As coordenadas
mostradas no terminal servem só para conferir o recorte; não copie para o
`config.py`.

> Se o PNG sair todo branco/cinza claro, a janela de calibração entrou na
> captura. A `interface.py` agora esconde a janela antes de capturar e recusa
> imagens uniformes. Recapture o exemplo; um arquivo branco é ignorado pelo bot.

## loot_panel_top.png

Parte estável do painel: título, borda superior ou canto. Evite texto que muda
e animações. O bot usa a posição encontrada para localizar o painel e mede a
altura pela moldura.

## close_button.png

Apenas o ícone X. O bot procura o X dentro do painel encontrado, sem offset
fixo.

## empty_slot.png

Uma célula vazia. O bot mede o tamanho e o espaçamento da grade pelas células
encontradas no painel. Se o recorte tiver outro tamanho, ele é redimensionado.

## target_bar.png

Barra de vida do alvo, capturada enquanto o inimigo está selecionado. Sem ela,
o bot não acompanha o movimento pela barra — ele usa só o ponto do seu clique e
os cliques de retry ao redor.

## Como a comparação funciona

A busca usa cinza **e** bordas, então trocar cor/fundo do cliente não quebra o
casamento. Se um exemplo ficar muito genérico (imagem sem variação), ele é
ignorado e o bot cai para o fallback: bordas retas para o painel e comparação
relativa entre células para o loot.
