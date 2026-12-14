#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import os
import subprocess
import time
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import atexit


class Lab6App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Менеджер")
        self.root.geometry("420x280+50+50")
        self.root.resizable(False, False)
        self.proc_object2 = None
        self.proc_object3 = None
        self.ready_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".lab6_ready.tmp")
        self._build_ui()
        atexit.register(self._cleanup)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _build_ui(self):
        main_frame = ttk.Frame(self.root, padding=15)
        main_frame.pack(fill=tk.BOTH, expand=True)

        title = ttk.Label(
            main_frame,
            text="Лабораторна робота 6\nПобудова програмної системи\nз множини об'єктів.",
            justify=tk.CENTER,
            font=("Segoe UI", 11, "bold")
        )
        title.pack(pady=(0, 15))

        info = ttk.Label(
            main_frame,
            text="Варіант 3\n\n"
                 "1. Введіть параметри n, Min, Max\n"
                 "2. Програма автоматично запустить Object2 і Object3\n"
                 "3. Спостерігайте результати у їх вікнах",
            justify=tk.LEFT
        )
        info.pack(pady=(0, 15))

        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack()

        self.btn_run = ttk.Button(
            btn_frame,
            text="Виконати",
            command=self.start_task,
            width=25
        )
        self.btn_run.pack(side=tk.LEFT, padx=5)

        ttk.Button(
            btn_frame,
            text="Вихід",
            command=self.on_close,
            width=12
        ).pack(side=tk.LEFT, padx=5)

        self.status = ttk.Label(main_frame, text="Готово до роботи", foreground="green")
        self.status.pack(pady=(20, 0))

    def start_task(self):
        dialog = ParamDialog(self.root)
        self.root.wait_window(dialog)

        if not dialog.result:
            return

        n, min_val, max_val = dialog.result

        #Перевірка або завершення попередніх екземплярів
        self._terminate_children()

        if os.path.exists(self.ready_file):
            try:
                os.remove(self.ready_file)
            except OSError:
                pass

        self.status.config(text="Запуск Object2...", foreground="blue")
        self.root.update()

        # Запуск Object2 з параметрами через командний рядок
        script_dir = os.path.dirname(os.path.abspath(__file__))
        object2_path = os.path.join(script_dir, "Object2.py")

        try:
            self.proc_object2 = subprocess.Popen(
                [sys.executable, object2_path, str(n), str(min_val), str(max_val)],
                cwd=script_dir
            )
        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося запустити Object2:\n{e}")
            self.status.config(text="Помилка запуску Object2", foreground="red")
            return

        self.status.config(text="Очікування даних від Object2...", foreground="blue")
        self.root.update()

        timeout = 15.0
        start = time.time()
        while time.time() - start < timeout:
            if os.path.exists(self.ready_file):
                break
            time.sleep(0.2)
            self.root.update()
        else:
            messagebox.showwarning(
                "Увага",
                "Object2 не надіслав сигнал готовності вчасно.\n"
                "Спробую все одно запустити Object3."
            )

        # Невелика пауза для гарантії запису в буфер
        time.sleep(0.3)

        self.status.config(text="Запуск Object3...", foreground="blue")
        self.root.update()

        object3_path = os.path.join(script_dir, "Object3.py")
        try:
            self.proc_object3 = subprocess.Popen(
                [sys.executable, object3_path],
                cwd=script_dir
            )
        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося запустити Object3:\n{e}")
            self.status.config(text="Помилка запуску Object3", foreground="red")
            return

        self.status.config(
            text="Система працює.",
            foreground="green"
        )

    def _terminate_children(self):  #Завершує попередні процеси Object2, Object3
        for proc, name in ((self.proc_object2, "Object2"), (self.proc_object3, "Object3")):
            if proc is not None and proc.poll() is None:
                try:
                    proc.terminate()
                    proc.wait(timeout=2)
                except Exception:
                    try:
                        proc.kill()
                    except Exception:
                        pass
        self.proc_object2 = None
        self.proc_object3 = None

        if os.path.exists(self.ready_file):
            try:
                os.remove(self.ready_file)
            except OSError:
                pass

    def _cleanup(self):
        self._terminate_children()

    def on_close(self):
        if messagebox.askokcancel("Вихід", "Завершити роботу та закрити дочірні вікна?"):
            self._terminate_children()
            self.root.destroy()

    def run(self):
        self.root.mainloop()


class ParamDialog(tk.Toplevel):  # Діалог введення n, Min, Max
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Параметри завдання")
        self.geometry("320x220+200+150")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.result = None

        frame = ttk.Frame(self, padding=15)
        frame.pack(fill=tk.BOTH, expand=True)
        ttk.Label(frame, text="Введіть параметри:", font=("Segoe UI", 10, "bold")).grid(
            row=0, column=0, columnspan=2, pady=(0, 12)
        )

        ttk.Label(frame, text="n (кількість елементів):").grid(row=1, column=0, sticky=tk.W, pady=4)
        self.entry_n = ttk.Entry(frame, width=18)
        self.entry_n.grid(row=1, column=1, pady=4)
        self.entry_n.insert(0, "20")

        ttk.Label(frame, text="Min:").grid(row=2, column=0, sticky=tk.W, pady=4)
        self.entry_min = ttk.Entry(frame, width=18)
        self.entry_min.grid(row=2, column=1, pady=4)
        self.entry_min.insert(0, "0.0")

        ttk.Label(frame, text="Max:").grid(row=3, column=0, sticky=tk.W, pady=4)
        self.entry_max = ttk.Entry(frame, width=18)
        self.entry_max.grid(row=3, column=1, pady=4)
        self.entry_max.insert(0, "10.0")

        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=(18, 0))

        ttk.Button(btn_frame, text="Виконати", command=self.on_ok, width=16).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Скасувати", command=self.on_cancel, width=12).pack(side=tk.LEFT, padx=5)

        self.entry_n.focus_set()
        self.bind("<Return>", lambda e: self.on_ok())
        self.bind("<Escape>", lambda e: self.on_cancel())

    def on_ok(self):
        try:
            n = int(self.entry_n.get().strip())
            min_val = float(self.entry_min.get().strip().replace(",", "."))
            max_val = float(self.entry_max.get().strip().replace(",", "."))

            if n <= 0:
                raise ValueError("n має бути додатним цілим числом")
            if min_val >= max_val:
                raise ValueError("Min має бути меншим за Max")

            self.result = (n, min_val, max_val)
            self.destroy()
        except ValueError as e:
            messagebox.showerror("Помилка введення", str(e), parent=self)

    def on_cancel(self):
        self.result = None
        self.destroy()


if __name__ == "__main__":
    app = Lab6App()
    app.run()
