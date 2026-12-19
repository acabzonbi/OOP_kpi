import sys
import random
import socket
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext

OBJECT_NAME = "Object2"

# Стани, про які об'єкт повідомляє Lab6
STATE_STARTED = "запущено"
STATE_READY = "готово"
STATE_ERROR = "помилка"


class StatusClient:
    """Надсилає Lab6 повідомлення про стан через TCP (localhost).
    Якщо порт не передано (ручний запуск) - нічого не надсилає."""

    def __init__(self, port, run_id, name):
        self.run_id = run_id
        self.name = name
        self.sock = None
        if port is not None:
            try:
                self.sock = socket.create_connection(("127.0.0.1", port), timeout=3)
            except OSError:
                self.sock = None

    @property
    def connected(self):
        return self.sock is not None

    def send(self, state, detail=""):
        if self.sock is None:
            return
        detail = str(detail).replace("\n", " ").replace("|", "/")
        line = f"{self.run_id}|{self.name}|{state}|{detail}\n"
        try:
            self.sock.sendall(line.encode("utf-8"))
        except OSError:
            pass


def run(n, min_val, max_val, client):
    # Генерація вектора
    random.seed()
    vector = [random.uniform(min_val, max_val) for _ in range(n)]

    root = tk.Tk()
    root.title("Вектор випадкових чисел")
    root.geometry("520x420+500+80")
    root.minsize(400, 300)

    main_frame = ttk.Frame(root, padding=10)
    main_frame.pack(fill=tk.BOTH, expand=True)

    header = ttk.Label(
        main_frame,
        text=f"Згенеровано вектор з {n} елементів\nдіапазон: [{min_val:.4g} - {max_val:.4g}]",
        font=("Segoe UI", 10, "bold"),
        justify=tk.CENTER
    )
    header.pack(pady=(0, 8))

    text = scrolledtext.ScrolledText(
        main_frame,
        wrap=tk.NONE,
        font=("Consolas", 10),
        height=16
    )
    text.pack(fill=tk.BOTH, expand=True)

    # Формування виводу у стовпчики
    cols = 5
    lines = []
    for i in range(0, n, cols):
        chunk = vector[i:i + cols]
        line = "  ".join(f"{v:10.4f}" for v in chunk)
        lines.append(line)
    text.insert(tk.END, "\n".join(lines))
    text.config(state=tk.DISABLED)

    def copy_again():
        root.clipboard_clear()
        root.clipboard_append(data_str)
        root.update()
        status.config(text="Дані скопійовано в буфер обміну")

    btn = ttk.Button(main_frame, text="Скопіювати в буфер", command=copy_again)
    btn.pack(pady=8)

    status = ttk.Label(main_frame, text="", foreground="green")
    status.pack()

    # Запис у буфер обміну
    data_str = " ".join(f"{v:.10g}" for v in vector)
    root.clipboard_clear()
    root.clipboard_append(data_str)
    root.update()

    # Перевіряємо, що дані справді потрапили в буфер, і лише тоді повідомляємо «готово»
    try:
        in_clipboard = root.clipboard_get()
    except tk.TclError:
        in_clipboard = None
    if in_clipboard != data_str:
        raise RuntimeError("не вдалося записати дані в буфер обміну")

    status.config(text="Дані записано в буфер обміну")
    print(f"Object2: згенеровано {n} чисел, записано в буфер обміну")

    client.send(STATE_READY, f"{n} чисел записано в буфер обміну")

    root.mainloop()


def main():
    # Запуск: Object2.py <n> <Min> <Max> [<порт Lab6> <номер запуску>]
    if len(sys.argv) not in (4, 6):
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Object2",
            "Запускайте Object2 через Lab6.\n"
            "Або python Object2.py <n> <Min> <Max>"
        )
        root.destroy()
        sys.exit(1)

    port = run_id = None
    if len(sys.argv) == 6:
        try:
            port = int(sys.argv[4])
            run_id = int(sys.argv[5])
        except ValueError:
            port = run_id = None

    client = StatusClient(port, run_id, OBJECT_NAME)
    client.send(STATE_STARTED)

    try:
        n = int(sys.argv[1])
        min_val = float(sys.argv[2])
        max_val = float(sys.argv[3])
        if n <= 0 or min_val >= max_val:
            raise ValueError
    except ValueError:
        message = "Некоректні параметри: n > 0, Min < Max"
        print(message)
        client.send(STATE_ERROR, message)
        sys.exit(1)

    try:
        run(n, min_val, max_val, client)
    except Exception as e:
        client.send(STATE_ERROR, f"{type(e).__name__}: {e}")
        raise


if __name__ == "__main__":
    main()
