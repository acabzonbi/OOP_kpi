import sys
import socket
import tkinter as tk
from tkinter import ttk, messagebox

# matplotlib імпортуємо обережно: якщо його немає, повідомимо про це Lab6 станом «помилка»
try:
    import matplotlib
    matplotlib.use("TkAgg")
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
    from matplotlib.figure import Figure
    MPL_ERROR = None
except Exception as e:
    MPL_ERROR = e

OBJECT_NAME = "Object3"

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


def read_vector_from_clipboard(root):  # Читає вектор з системного буфера обміну
    try:
        data = root.clipboard_get()
    except tk.TclError:
        return None, "Буфер обміну порожній або недоступний"

    # Парсинг: числа розділені пробілами, комами або новими рядками
    text = data.replace(",", " ").replace("\n", " ").replace("\t", " ")
    parts = text.split()
    values = []
    for p in parts:
        try:
            values.append(float(p))
        except ValueError:
            continue

    if not values:
        return None, "У буфері обміну не знайдено числових даних"

    return values, None


def run(client):
    if MPL_ERROR is not None:
        raise RuntimeError(f"не вдалося завантажити matplotlib: {MPL_ERROR}")

    root = tk.Tk()
    root.title("Графік y = f(x)")
    root.geometry("700x550+1050+80")
    root.minsize(500, 400)

    main_frame = ttk.Frame(root, padding=8)
    main_frame.pack(fill=tk.BOTH, expand=True)

    # Дані передаються лише через буфер обміну
    vector, err = read_vector_from_clipboard(root)
    if err:
        client.send(STATE_ERROR, err)
        if not client.connected:     # ручний запуск без Lab6 - показуємо помилку самі
            messagebox.showerror("Object3", err + "\n\nЗапустіть спочатку Object2 через Lab6.")
        root.destroy()
        sys.exit(1)

    n = len(vector)
    x = list(range(n))

    header = ttk.Label(
        main_frame,
        text=f"Графік y = f(x)  |  кількість точок: {n}",
        font=("Segoe UI", 10, "bold")
    )
    header.pack(pady=(0, 6))

    # Matplotlib figure
    fig = Figure(figsize=(7, 4.5), dpi=100)
    ax = fig.add_subplot(111)

    ax.plot(x, vector, color="#1f77b4", linewidth=1.8, marker="o", markersize=4, label="y = f(x)")
    ax.set_xlabel("x (індекс елемента)", fontsize=10)
    ax.set_ylabel("y (значення)", fontsize=10)
    ax.set_title("Залежність y від індексу x", fontsize=11)
    ax.grid(True, linestyle="--", alpha=0.6)
    ax.legend(loc="best")

    if n <= 25:
        ax.set_xticks(x)
    else:
        step = max(1, n // 10)
        ax.set_xticks(list(range(0, n, step)))
    fig.tight_layout()

    canvas = FigureCanvasTkAgg(fig, master=main_frame)
    canvas.draw()
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    toolbar = NavigationToolbar2Tk(canvas, main_frame)
    toolbar.update()
    toolbar.pack(side=tk.BOTTOM, fill=tk.X)

    info = ttk.Label(
        main_frame,
        text=f"Мін y = {min(vector):.4f}   |   Макс y = {max(vector):.4f}   |   Середнє = {sum(vector)/n:.4f}",
        font=("Segoe UI", 9)
    )
    info.pack(pady=4)

    print(f"Object3: зчитано {n} значень, графік відображено")
    client.send(STATE_READY, f"побудовано графік, {n} точок")

    root.mainloop()


def main():
    port = run_id = None
    if len(sys.argv) == 3:
        try:
            port = int(sys.argv[1])
            run_id = int(sys.argv[2])
        except ValueError:
            port = run_id = None

    client = StatusClient(port, run_id, OBJECT_NAME)
    client.send(STATE_STARTED)

    try:
        run(client)
    except Exception as e:
        client.send(STATE_ERROR, f"{type(e).__name__}: {e}")
        raise


if __name__ == "__main__":
    main()
