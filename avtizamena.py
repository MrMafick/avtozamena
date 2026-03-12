import tkinter as tk
import threading
import time
from pynput import keyboard
import pyperclip

# ---------- НАСТРОЙКИ ----------
USE_CTRL_V = False  # True = вставка через Ctrl+V, False = прямой ввод type()
# --------------------------------

# ---------- Словарь английских слов ----------
WORD_LIST = [
    "apple", "application", "apply", "apricot", "banana", "ball", "cat", "car",
    "dog", "door", "python", "program", "project", "tab", "table",
    "window", "word", "hello", "world", "help", "home", "house",
    "keyboard", "mouse", "screen", "computer", "code", "language",
    "example", "text", "input", "field", "caret", "overlay",
    "suggestion", "autocomplete", "disk", "display", "distance", "dictionary"
]
WORD_LIST = [w.lower() for w in WORD_LIST]

# ---------- Глобальные переменные ----------
current_word = ""
suggestions = []
selected_index = 0
overlay_visible = False
overlay = None
listbox = None
lock = threading.Lock()

# ---------- Создание оверлея ----------
def create_overlay():
    win = tk.Tk()
    win.title("")
    win.overrideredirect(True)
    win.attributes("-topmost", True)
    win.configure(bg="lightyellow")
    win.withdraw()

    lb = tk.Listbox(win, font=("Arial", 12), bg="lightyellow",
                    selectbackground="lightblue", activestyle="none")
    lb.pack()

    lb.bind("<Double-Button-1>", lambda e: insert_suggestion())
    win.bind("<Escape>", lambda e: hide_overlay())
    return win, lb

def show_overlay():
    global overlay_visible
    if not suggestions:
        return

    listbox.delete(0, tk.END)
    for w in suggestions:
        listbox.insert(tk.END, w)
    if suggestions:
        listbox.selection_clear(0, tk.END)
        listbox.selection_set(selected_index)

    overlay.update_idletasks()
    win_width = overlay.winfo_width()
    win_height = overlay.winfo_height()
    screen_width = overlay.winfo_screenwidth()
    screen_height = overlay.winfo_screenheight()

    x = 10
    y = screen_height - win_height - 10
    overlay.geometry(f"+{x}+{y}")

    overlay.deiconify()
    overlay_visible = True
    print(">>> Окно показано")

def hide_overlay():
    global overlay_visible
    if overlay_visible:
        overlay.withdraw()
        overlay_visible = False
        print(">>> Окно скрыто")

def update_suggestions():
    global suggestions, selected_index
    with lock:
        word = current_word
    if word:
        matches = [w for w in WORD_LIST if w.startswith(word.lower())]
        suggestions = matches[:10]
    else:
        suggestions = []
    selected_index = 0 if suggestions else -1
    print(f">>> Текущее слово: '{word}', подсказки: {suggestions}")

def insert_suggestion():
    global current_word
    if suggestions and selected_index >= 0:
        word = suggestions[selected_index]
        try:
            if USE_CTRL_V:
                old = pyperclip.paste()
                pyperclip.copy(word)
                kb = keyboard.Controller()
                kb.press(keyboard.Key.ctrl)
                kb.press('v')
                kb.release('v')
                kb.release(keyboard.Key.ctrl)
                print(f"Вставлено через Ctrl+V: {word}")
            else:
                keyboard.Controller().type(word)
                print(f"Вставлено через type(): {word}")
        except Exception as e:
            print(f"Ошибка вставки: {e}")

        with lock:
            current_word = ""
        hide_overlay()

# ---------- ИСПРАВЛЕННАЯ функция преобразования vk в английскую букву ----------
def vk_to_english(vk):
    if 65 <= vk <= 90:      # A-Z (верхний регистр)
        return chr(vk).lower()
    return None

# ---------- Глобальный обработчик нажатий ----------
def on_press(key):
    global current_word, selected_index, overlay_visible

    try:
        # Отладочный вывод
        if hasattr(key, 'vk'):
            print(f"Нажата клавиша: vk={key.vk}, char={getattr(key, 'char', None)}")
        else:
            print(f"Нажата спец. клавиша: {key}")

        # Обработка букв через vk
        if hasattr(key, 'vk') and key.vk is not None:
            eng_char = vk_to_english(key.vk)
            if eng_char:
                with lock:
                    current_word += eng_char
                    print(f"Добавлена буква: {eng_char}, слово: {current_word}")
                overlay.after(0, process_letter)
                return True   # разрешаем передачу клавиши дальше

        # Специальные клавиши
        if key == keyboard.Key.backspace:
            with lock:
                if current_word:
                    current_word = current_word[:-1]
                    print(f"Backspace, слово: {current_word}")
            overlay.after(0, process_backspace)
            return False

        if key == keyboard.Key.up:
            if overlay_visible and suggestions:
                selected_index = (selected_index - 1) % len(suggestions)
                overlay.after(0, update_listbox_selection)
            return False

        if key == keyboard.Key.down:
            if overlay_visible and suggestions:
                selected_index = (selected_index + 1) % len(suggestions)
                overlay.after(0, update_listbox_selection)
            return False

        if key == keyboard.Key.tab:
            if overlay_visible and suggestions:
                print(">>> Tab нажат, вставляем слово")
                overlay.after(0, insert_suggestion)
                return False

        if key == keyboard.Key.esc:
            if overlay_visible:
                overlay.after(0, hide_overlay)
                return False

        if key in (keyboard.Key.space, keyboard.Key.enter):
            with lock:
                current_word = ""
            overlay.after(0, hide_overlay)

    except Exception as e:
        print(f"Ошибка в обработчике: {e}")

def update_listbox_selection():
    if suggestions:
        listbox.selection_clear(0, tk.END)
        listbox.selection_set(selected_index)

def process_letter():
    print(">>> process_letter вызван")
    update_suggestions()
    if suggestions and not overlay_visible:
        show_overlay()
    elif suggestions and overlay_visible:
        update_listbox_selection()
    else:
        if overlay_visible:
            hide_overlay()

def process_backspace():
    print(">>> process_backspace вызван")
    update_suggestions()
    if not current_word:
        hide_overlay()
    else:
        if suggestions and overlay_visible:
            update_listbox_selection()
        elif not suggestions and overlay_visible:
            hide_overlay()

# ---------- Запуск ----------
def main():
    global overlay, listbox
    overlay, listbox = create_overlay()

    listener = keyboard.Listener(on_press=on_press)
    listener.start()

    print("=== T9 запущен (финальная версия с исправлением) ===")
    print("Окно подсказок в левом нижнем углу.")
    print("↑/↓ — навигация, Tab/Enter — вставка, Esc — закрыть.")
    print("Метод вставки:", "Ctrl+V" if USE_CTRL_V else "type()")
    print("Для выхода закройте это окно.\n")

    try:
        overlay.mainloop()
    except KeyboardInterrupt:
        pass
    finally:
        listener.stop()

if __name__ == "__main__":
    main()