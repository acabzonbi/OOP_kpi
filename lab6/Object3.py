#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import os
import tkinter as tk
from tkinter import ttk, messagebox

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
import matplotlib.pyplot as plt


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


def main():
    root = tk.Tk()
    root.title("Графік y = f(x)")
    root.geometry("700x550+1050+80")
    root.minsize(500, 400)

    main_frame = ttk.Frame(root, padding=8)
    main_frame.pack(fill=tk.BOTH, expand=True)

    vector, err = read_vector_from_clipboard(root)
    if err:
        # Спробуємо прочитати з файлу-сигналу
        ready_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".lab6_ready.tmp")
        if os.path.exists(ready_file):
            try:
                with open(ready_file, "r", encoding="utf-8") as f:
                    lines = f.readlines()
                    if len(lines) >= 2:
                        text = lines[1]
                        parts = text.replace(",", " ").split()
                        vector = [float(p) for p in parts if p]
            except Exception:
                pass

        if not vector:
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

    root.mainloop()


if __name__ == "__main__":
    main()
