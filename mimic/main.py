
import json
import time
import threading
from pathlib import Path
from datetime import datetime

from pynput import mouse, keyboard


# ==========================================
# CONFIGURAÇÕES
# ==========================================

RECORDINGS_DIR = Path(__file__).resolve().parent / "recordings"
RECORDINGS_DIR.mkdir(exist_ok=True)

HOTKEY = keyboard.Key.f6

# Estados possíveis:
# idle, recording, playing

state = "idle"
mode = "record"

events = []
last_event_time = 0

lock = threading.RLock()

mouse_controller = mouse.Controller()
keyboard_controller = keyboard.Controller()

action_started = threading.Event()


# ==========================================
# SERIALIZAÇÃO
# ==========================================

def serialize_key(key):
    if isinstance(key, keyboard.Key):
        return {"kind": "special", "value": key.name}

    if key.char is not None:
        return {"kind": "char", "value": key.char}

    return None


def deserialize_key(data):
    if data["kind"] == "special":
        return keyboard.Key[data["value"]]

    return keyboard.KeyCode.from_char(data["value"])


def serialize_button(button):
    return button.name


def deserialize_button(button):
    return mouse.Button[button]


# ==========================================
# GRAVAÇÃO
# ==========================================

def record_event(event_type, **data):
    global last_event_time

    with lock:
        if state != "recording":
            return

        now = time.perf_counter()

        elapsed = (now - last_event_time) * 1000
        last_event_time = now

        events.append({
            "type": event_type,
            "delay": elapsed,
            **data
        })


def start_recording():
    global state, events, last_event_time
    

    with lock:
        if state != "idle":
            return

        events = []
        last_event_time = time.perf_counter()
        state = "recording"

    action_started.set()
    
    print("\n[GRAVANDO] O mímico está observando suas ações.")


def stop_recording():
    global state

    with lock:
        if state != "recording":
            return

        state = "idle"
        recording_copy = list(events)

    filename = datetime.now().strftime(
        "recording_%Y%m%d_%H%M%S.json"
    )

    filepath = RECORDINGS_DIR / filename

    with filepath.open("w", encoding="utf-8") as file:
        json.dump(
            recording_copy,
            file,
            ensure_ascii=False,
            indent=2
        )

    print(f"\n[GRAVAÇÃO SALVA] {filepath}")
    print(f"Total de eventos: {len(recording_copy)}")


# ==========================================
# CAPTURA DO MOUSE
# ==========================================

def on_move(x, y):
    record_event(
        "move",
        x=x,
        y=y
    )


def on_click(x, y, button, pressed):
    record_event(
        "click",
        x=x,
        y=y,
        button=serialize_button(button),
        pressed=pressed
    )


def on_scroll(x, y, dx, dy):
    record_event(
        "scroll",
        x=x,
        y=y,
        dx=dx,
        dy=dy
    )


# ==========================================
# CAPTURA DO TECLADO
# ==========================================

def on_key_press(key):
    global state

    if key == HOTKEY:
        with lock:
            current_state = state

        if current_state == "recording":
            stop_recording()

        elif current_state == "idle" and mode == "record":
            start_recording()

        elif current_state == "idle" and mode == "play":
            action_started.set()
            start_playback()

        return

    serialized = serialize_key(key)

    if serialized:
        record_event(
            "key",
            key=serialized,
            pressed=True
        )


def on_key_release(key):
    if key == HOTKEY:
        return

    serialized = serialize_key(key)

    if serialized:
        record_event(
            "key",
            key=serialized,
            pressed=False
        )


# ==========================================
# REPRODUÇÃO
# ==========================================

def execute_event(event):
    event_type = event["type"]

    if event_type == "move":
        mouse_controller.position = (
            event["x"],
            event["y"]
        )

    elif event_type == "click":
        mouse_controller.position = (
            event["x"],
            event["y"]
        )

        button = deserialize_button(event["button"])

        if event["pressed"]:
            mouse_controller.press(button)
        else:
            mouse_controller.release(button)

    elif event_type == "scroll":
        mouse_controller.position = (
            event["x"],
            event["y"]
        )

        mouse_controller.scroll(
            event["dx"],
            event["dy"]
        )

    elif event_type == "key":
        key = deserialize_key(event["key"])

        if event["pressed"]:
            keyboard_controller.press(key)
        else:
            keyboard_controller.release(key)


def playback():
    global state

    try:
        with lock:
            recording_copy = list(events)

        print("\n[REPRODUZINDO] Iniciando sequência...")

        target_time = time.perf_counter()

        for event in recording_copy:
            with lock:
                if state != "playing":
                    break

            target_time += event["delay"] / 1000

            remaining = target_time - time.perf_counter()

            if remaining > 0:
                time.sleep(remaining)

            with lock:
                if state != "playing":
                    break

            execute_event(event)

        print("[FINALIZADO] Reprodução encerrada.")

    except Exception as error:
        print(f"[ERRO NA REPRODUÇÃO] {error}")

    finally:
        with lock:
            if state == "playing":
                state = "idle"


def start_playback():
    global state

    with lock:
        if state != "idle":
            return

        state = "playing"

    threading.Thread(
        target=playback,
        daemon=True
    ).start()


# ==========================================
# ARQUIVOS
# ==========================================

def list_recordings():
    files = sorted(
        RECORDINGS_DIR.glob("*.json"),
        key=lambda f: f.stat().st_mtime,
        reverse=True
    )

    return files


def select_recording():
    global events

    files = list_recordings()

    if not files:
        print("\nNenhuma gravação encontrada.")
        return False

    print("\n===== GRAVAÇÕES DISPONÍVEIS =====")

    for index, file in enumerate(files, start=1):
        print(f"{index}. {file.name}")

    try:
        choice = int(input("\nEscolha uma gravação: "))

        if choice < 1 or choice > len(files):
            print("Opção inválida.")
            return False

        with files[choice - 1].open(
            "r",
            encoding="utf-8"
        ) as file:
            loaded_events = json.load(file)

        with lock:
            events = loaded_events

        print(f"\nGravação carregada: {files[choice - 1].name}")
        print(f"Eventos: {len(events)}")

        return True

    except (ValueError, OSError, json.JSONDecodeError) as error:
        print(f"Erro ao carregar gravação: {error}")
        return False


# ==========================================
# INICIALIZAÇÃO
# ==========================================

def main():
    global mode, state

    mouse_listener = mouse.Listener(
        on_move=on_move,
        on_click=on_click,
        on_scroll=on_scroll
    )

    keyboard_listener = keyboard.Listener(
        on_press=on_key_press,
        on_release=on_key_release
    )

    mouse_listener.start()
    keyboard_listener.start()

    print("\n================================")
    print("          MÍMICO BOT")
    print("================================")

    try:
        while True:
            with lock:
                current_state = state

            if current_state != "idle":
                time.sleep(0.1)
                continue

            print("\n1. Iniciar gravação")
            print("2. Realizar cópia")
            print("3. Sair")

            option = input("\nEscolha: ").strip()

            if option == "1":
                mode = "record"
                action_started.clear()

                print("\nPressione F6 para iniciar.")
                print("Pressione F6 novamente para parar.")

                action_started.wait()

                while True:
                    with lock:
                        if state == "idle":
                            break
                    time.sleep(0.05)

            elif option == "2":
                if select_recording():
                    mode = "play"
                    action_started.clear()

                    print("\nPressione F6 para reproduzir.")

                    action_started.wait()

                    while True:
                        with lock:
                            if state == "idle":
                                break
                        time.sleep(0.05)

            elif option == "3":
                break

            else:
                print("Opção inválida.")

    except KeyboardInterrupt:
        print("\nEncerrando...")

    finally:
        with lock:
            if state == "recording":
                state = "idle"

        mouse_listener.stop()
        keyboard_listener.stop()


if __name__ == "__main__":
    main()
