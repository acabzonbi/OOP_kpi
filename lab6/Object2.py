#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import random
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext


def main():
    if len(sys.argv) != 4:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Object2",
            "Запускайте Object2 через Lab6.\n"
            "Або python Object2.py <n> <Min> <Max>"
        )
        root.destroy()
        sys.exit(1)

    try:
        n = int(sys.argv[1])
        min_val = float(sys.argv[2])
        max_val = float(sys.argv[3])
        if n <= 0 or min_val >= max_val:
            raise ValueError
    except ValueError:
        print("Некоректні параметри: n > 0, Min < Max")
        sys.exit(1)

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

    # Текстове поле з числами у кілька стовпчиків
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
    root.update()  # щоб clipboard точно оновився

    status.config(text="Дані записано в буфер обміну")

    # Сигнал готовності для Lab6
    ready_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".lab6_ready.tmp")
    try:
        with open(ready_file, "w", encoding="utf-8") as f:
            f.write("ready\n")
            f.write(data_str)
    except OSError:
        pass

    print(f"Object2: згенеровано {n} чисел, записано в буфер обміну і {ready_file}")

    root.mainloop()


if __name__ == "__main__":
    main()
