"""Ajuda de calibração: arraste um retângulo sobre a tela e salve o recorte.

Uso:
    python calibrate.py loot_panel_top
    python calibrate.py close_button
    python calibrate.py empty_slot
    python calibrate.py target_bar

O recorte é salvo em assets/<nome>.png. As coordenadas aparecem apenas para
referência: o bot procura a imagem na tela inteira, não as usa como âncora.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import cv2
import numpy as np

from modules.capture.capture import Region, ScreenCapture
from modules.dpi import make_dpi_aware


def select_region(image: np.ndarray) -> Region | None:
    """Mostra a imagem e devolve o retângulo desenhado pelo usuário."""
    start = None
    current = None
    dragging = False
    done = False

    # A janela pode ser menor que a tela: converte coordenadas do callback.
    display_scale = min(1.0, 1280.0 / float(image.shape[1]))
    display_w = max(1, int(image.shape[1] * display_scale))
    display_h = max(1, int(image.shape[0] * display_scale))

    def on_mouse(
        event: int, x: int, y: int, flags: int, param: object | None
    ) -> None:
        """Callback do OpenCV: acompanha o arraste do mouse."""
        nonlocal start, current, dragging, done
        x = min(image.shape[1] - 1, int(x / display_scale))
        y = min(image.shape[0] - 1, int(y / display_scale))
        if event == cv2.EVENT_LBUTTONDOWN:
            start = (x, y)
            current = (x, y)
            dragging = True
        elif event == cv2.EVENT_MOUSEMOVE and dragging:
            current = (x, y)
        elif event == cv2.EVENT_LBUTTONUP:
            current = (x, y)
            dragging = False
            done = True

    # Exibe uma cópia redimensionada: o callback usa coordenadas dessa cópia.
    preview = cv2.resize(image, (display_w, display_h), interpolation=cv2.INTER_AREA)
    window = "Calibracao - arraste e solte, ENTER confirma, ESC cancela"
    cv2.namedWindow(window, cv2.WINDOW_NORMAL)
    cv2.setMouseCallback(window, on_mouse)

    try:
        while True:
            display = preview.copy()
            if start is not None and current is not None:
                p1 = (int(start[0] * display_scale), int(start[1] * display_scale))
                p2 = (int(current[0] * display_scale), int(current[1] * display_scale))
                cv2.rectangle(display, p1, p2, (0, 0, 255), 2)
            cv2.imshow(window, display)
            key = cv2.waitKey(20) & 0xFF
            if done or key == 13:
                break
            if key == 27:
                return None
    finally:
        cv2.destroyAllWindows()

    if start is None or current is None:
        return None
    x = min(start[0], current[0])
    y = min(start[1], current[1])
    w = abs(current[0] - start[0])
    h = abs(current[1] - start[1])
    if w < 2 or h < 2:
        return None
    return (x, y, w, h)


def main() -> None:
    """Ponto de entrada: configura o ambiente e executa o programa."""
    make_dpi_aware()
    parser = argparse.ArgumentParser(description="Captura templates para o bot.")
    parser.add_argument("name", help="nome do arquivo em assets/ (sem extensão)")
    args = parser.parse_args()

    capture = ScreenCapture()
    print("Foque a janela do jogo em 2 segundos; o terminal não pode estar por cima.")
    time.sleep(2.0)
    image = capture.grab()
    region = select_region(image)
    if region is None:
        print("Nenhuma região selecionada.")
        return

    x, y, w, h = region
    crop = image[y : y + h, x : x + w]
    if not crop.size or float(crop.std()) < 1.0:
        print("Recorte vazio (imagem uniforme). Nada foi salvo.")
        print("Foque o jogo antes de capturar e selecione uma área com detalhes.")
        return
    output = Path("assets") / f"{args.name}.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(output), crop)
    print(f"Região: (x={x}, y={y}, largura={w}, altura={h})")
    print(f"Template salvo: {output}")


if __name__ == "__main__":
    main()
