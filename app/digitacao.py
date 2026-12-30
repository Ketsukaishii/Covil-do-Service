import time
import keyboard, pyperclip

def tecla(k):
    keyboard.send(k)
    time.sleep(0.06)

def texto(t, colar):
    if not colar:
        keyboard.write(t, delay=0.01)
    else:
        anterior = pyperclip.paste()  # só texto é restaurado
        try:
            pyperclip.copy(t)
            time.sleep(0.05)
            keyboard.send("ctrl+v")
            time.sleep(0.15)
        finally:
            pyperclip.copy(anterior)
    time.sleep(0.06)
