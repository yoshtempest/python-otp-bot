# Templates de calibração

O bot procura o painel na tela inteira, então **não depende de coordenadas fixas**.
Ainda assim, ele precisa de pequenos recortes (templates) para reconhecer o painel,
o botão X e os espaços vazios. Gere-os com:

```powershell
python calibrate.py loot_panel_top
python calibrate.py close_button
python calibrate.py empty_slot
```

Arraste o retângulo sobre o elemento e confirme com ENTER.

## loot_panel_top.png (ou loot_panel_corner.png)

Recorte de uma parte estável do painel: título, borda superior ou canto.
Evite texto que muda e áreas com animação. Depois ajuste em `config.py`:

- `PANEL_SIZE_FROM_TEMPLATE`: largura/altura totais do painel.
- `OCR_ANCHOR_OFFSET`: deslocamento do canto do template até o canto do painel.

## close_button.png

Recorte apenas do ícone X. Ajuste `CLOSE_BUTTON_OFFSET` em `config.py` com as
coordenadas exibidas pela calibração (distância do canto do painel até o X).

## empty_slot.png

Recorte de **uma célula vazia**, preferencialmente com o mesmo tamanho definido
em `LOOT_CELL_SIZE`. Se o recorte tiver outro tamanho, o código o redimensiona.

## Sem templates

Sem `loot_panel_top.png`/`close_button.png`, o painel não é encontrado de forma
confiável. O fallback por OCR existe, mas vem desligado (`USE_OCR_PANEL_ANCHOR = False`)
porque a mensagem de morte no chat também diz "Loot of ...". Ative-o somente após
definir `LOG_REGION` e validar a borda da janela (`PANEL_REQUIRE_FRAME`).
Sem `empty_slot.png`, a coleta usa limiar de bordas/variância (`OCCUPIED_*`).
