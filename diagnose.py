"""Diagnóstico rápido: mostra config, texto lido pelo OCR e testa as teclas."""

from __future__ import annotations

import re

import cv2
import pytesseract

from modules.dpi import make_dpi_aware

# combat.py importa pyautogui; ajuste o DPI antes para não trocar o espaço de
# coordenadas da captura.
make_dpi_aware()

import config
from modules.capture.capture import ScreenCapture
from modules.combat import CombatController


def main() -> None:
    """Ponto de entrada: configura o ambiente e executa o programa."""
    print("=== Configuração ===")
    print("TESSERACT_CMD:", config.TESSERACT_CMD)
    print("LOG_REGION:", config.LOG_REGION)
    print("OCR_ENABLED:", config.OCR_ENABLED)
    print("DEATH_REQUIRE_BOTH:", config.DEATH_REQUIRE_BOTH)
    print("DEATH_REQUIRE_ARMED:", config.DEATH_REQUIRE_ARMED)
    print("HEALTH_BAR_CHECK_ENABLED:", config.HEALTH_BAR_CHECK_ENABLED)
    print("REQUIRE_BAR_CONFIRMATION:", config.REQUIRE_BAR_CONFIRMATION)
    print("ATTACK_KEYS:", config.ATTACK_KEYS, "| intervalo:", config.ATTACK_INTERVAL)

    if config.TESSERACT_CMD:
        pytesseract.pytesseract.tesseract_cmd = config.TESSERACT_CMD

    try:
        print("Versão do Tesseract:", pytesseract.get_tesseract_version())
    except Exception as exc:  # noqa: BLE001 - Tesseract pode falhar de várias formas
        print("ERRO no Tesseract:", exc)
        print("Corrija TESSERACT_CMD no config.py antes de continuar.")
        return

    capture = ScreenCapture()
    image = capture.grab(config.LOG_REGION)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    scale = 1.0 if gray.shape[1] > 1300 else 2.0
    if scale != 1.0:
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    _, threshold = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    print("\n=== OCR da região do chat ===")
    try:
        text = pytesseract.image_to_string(threshold, lang=config.OCR_LANGUAGE)
    except Exception as exc:  # noqa: BLE001 - OCR pode falhar de várias formas
        print("ERRO ao ler OCR:", exc)
        return
    print(text[:2000] if text.strip() else "(nenhum texto reconhecido)")

    patterns = [re.compile(pattern, re.IGNORECASE) for pattern in config.LOOT_TEXT_PATTERNS]
    print("\nContém 'Loot of':", any(p.search(text) for p in patterns))

    print("\n=== Teste das teclas ===")
    print("Clique no jogo para dar foco e pressione ENTER para enviar u/i/o/p.")
    print("Se o cliente receber, você verá os ataques/curas correspondentes.")
    try:
        input("ENTER para testar (Ctrl+C para cancelar): ")
    except KeyboardInterrupt:
        print("Cancelado.")
        return

    CombatController(config.ATTACK_KEYS, config.ATTACK_INTERVAL, config.KEY_HOLD_SECONDS).press_once()
    print("Teclas enviadas: " + ", ".join(config.ATTACK_KEYS))


if __name__ == "__main__":
    main()
