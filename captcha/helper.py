import pyautogui
import keyboard

while True:
    keyboard.wait("q")
    print(pyautogui.locateOnScreen("regiao.png", confidence=0.9))
    