"""Menu de console do Mímico."""

from __future__ import annotations

import time

from mimic.console.session import MimicSession
from modules.mimic.storage import list_recordings


def select_recording() -> str | None:
    """Mostra as gravações e devolve a escolhida."""
    files = list_recordings()
    if not files:
        print("\nNenhuma gravação encontrada.")
        return None

    print("\n===== GRAVAÇÕES DISPONÍVEIS =====")
    for index, name in enumerate(files, start=1):
        print(f"{index}. {name}")

    try:
        choice = int(input("\nEscolha uma gravação: "))
    except ValueError:
        print("Opção inválida.")
        return None
    if choice < 1 or choice > len(files):
        print("Opção inválida.")
        return None
    return files[choice - 1]


def main() -> None:
    """Loop principal do app de console."""
    session = MimicSession()

    print("\n================================")
    print("          MÍMICO BOT")
    print("================================")

    try:
        while True:
            if session.state != "idle":
                time.sleep(0.1)
                continue

            print("\n1. Iniciar gravação")
            print("2. Realizar cópia")
            print("3. Sair")
            option = input("\nEscolha: ").strip()

            if option == "1":
                session.choose_record()
                print("\nPressione F6 para iniciar.")
                print("Pressione F6 novamente para parar.")
                session.wait_for_action()
                session.wait_until_idle()
            elif option == "2":
                recording = select_recording()
                if recording:
                    session.choose_play(recording)
                    print("\nPressione F6 para reproduzir.")
                    session.wait_for_action()
                    session.wait_until_idle()
            elif option == "3":
                break
            else:
                print("Opção inválida.")
    except KeyboardInterrupt:
        print("\nEncerrando...")
    finally:
        session.close()
