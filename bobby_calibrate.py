"""Assistente de primeira execução do BobbyFischer.

Uso:
    python bobby_calibrate.py
    python bobby_calibrate.py --force

Na primeira vez, o assistente pede as oito posições na tela: três imagens
superiores, três inferiores, a área do desafio e o botão confirmar. Cada medida
é salva imediatamente em calibration.json. Nas próximas execuções as posições
já medidas são puladas; use --force para refazer todas.

O jogo deve estar visível quando você arrastar/clicar. O console é minimizado
sozinho durante a seleção e volta logo depois.
"""

from __future__ import annotations

import argparse
import time

from modules.dpi import make_dpi_aware

# Antes de importar captura, Tk ou pynput: mantém captura e cursor no mesmo DPI.
make_dpi_aware()

import config as cfg
from modules.bobby.positions import (
    ALL_KEYS,
    as_point,
    as_region,
    from_calibration,
)
from modules.calibration import CALIBRATION_FILE, apply_to_config, save_calibration
from modules.calibration import load_calibration
from modules.calibration_ui.fields import FIELDS
from modules.capture.capture import ScreenCapture
from server.desktop import hide_browser, pick_region, restore_window

BOBBY_FIELDS = tuple(field for field in FIELDS if field["key"] in ALL_KEYS)


def _saved_value(data: dict[str, object], field: dict[str, str]) -> tuple[int, ...] | None:
    """Valor já salvo e válido para um campo, ou None."""
    value = data.get(field["key"])
    return as_point(value) if field["mode"] == "point" else as_region(value)


def _pick(field: dict[str, str], capture: ScreenCapture) -> list[int] | None:
    """Pede uma região arrastada ou um clique, conforme o tipo do campo."""
    hwnd = hide_browser()
    try:
        # O mesmo seletor transparente da calibração web/Tk: no modo ponto ele
        # captura o clique sem repassá-lo ao jogo (importante no confirmar).
        region = pick_region(capture.bounds, field["mode"])
        return list(region) if region is not None else None
    finally:
        restore_window(hwnd)


def main() -> None:
    """Executa o assistente e grava somente os campos do BobbyFischer."""
    parser = argparse.ArgumentParser(description="Mede as posições do BobbyFischer.")
    parser.add_argument(
        "--force",
        action="store_true",
        help="refaz também as posições que já estão salvas",
    )
    args = parser.parse_args()

    data = load_calibration()
    positions = from_calibration(data)
    measured = sum(1 for field in BOBBY_FIELDS if _saved_value(data, field) is not None)
    print(f"Arquivo: {CALIBRATION_FILE}")
    print(
        f"Posições já medidas: {measured}/8"
        + (f" (faltam: {', '.join(positions.missing)})" if positions.missing else "")
    )

    capture = ScreenCapture()
    saved = 0
    for index, field in enumerate(BOBBY_FIELDS, start=1):
        key = field["key"]
        existing = _saved_value(data, field)
        if existing is not None and not args.force:
            print(f"[{index}/8] {field['label']}: {existing} (já salvo)")
            continue

        action = "clique no ponto" if field["mode"] == "point" else "arraste a região"
        try:
            answer = input(
                f"[{index}/8] {field['label']} — {action}.\n"
                "  Enter para selecionar, 's' para pular: "
            ).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nInterrompido; o que já foi medido continua salvo.")
            break
        if answer == "s":
            print("  pulado.")
            continue

        time.sleep(0.4)
        result = _pick(field, capture)
        if result is None:
            print("  nenhuma seleção registrada; campo mantido como estava.")
            continue

        data[key] = result
        save_calibration(data, CALIBRATION_FILE)
        saved += 1
        print(f"  salvo: {result}")

    apply_to_config(cfg, data)
    positions = from_calibration(data)
    print()
    print(f"Medidas salvas nesta execução: {saved}.")
    if positions.ready:
        print("BobbyFischer pronto: as oito posições estão completas.")
    else:
        print("Ainda faltam: " + ", ".join(positions.missing) + ".")


if __name__ == "__main__":
    main()
