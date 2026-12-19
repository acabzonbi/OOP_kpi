import sys
import os
import subprocess
import time
import socket
import threading
import queue
from collections import namedtuple
import tkinter as tk
from tkinter import ttk, messagebox
import atexit


# Стани, про які об'єкти повідомляють Lab6
STATE_STARTED = "запущено"
STATE_READY = "готово"
STATE_ERROR = "помилка"

WAIT_TIMEOUT = 15.0      # скільки секунд чекаємо на повідомлення від об'єкта
POLL_INTERVAL_MS = 100   # як часто Lab6 забирає повідомлення з черги

# Одне повідомлення: номер запуску | хто надіслав | стан | подробиці
Message = namedtuple("Message", "run_id sender state detail")


class StatusServer:
    """TCP-сервер на localhost. Приймає від Object2 та Object3 повідомлення про стан.

    Формат одного повідомлення (один рядок): run_id|Object|стан|подробиці
    Сервер працює у фоновому потоці й кладе розібрані повідомлення в чергу,
    а головний потік tkinter забирає їх звідти."""

    def __init__(self):
        self.messages = queue.Queue()
        self._closed = False
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.bind(("127.0.0.1", 0))    # порт 0: система сама обирає вільний порт
        self._sock.listen(5)
        self.port = self._sock.getsockname()[1]
        threading.Thread(target=self._accept_loop, daemon=True).start()

    def _accept_loop(self):
        while not self._closed:
            try:
                conn, _ = self._sock.accept()
            except OSError:
                break
            threading.Thread(target=self._client_loop, args=(conn,), daemon=True).start()

    def _client_loop(self, conn):
        try:
            with conn, conn.makefile("r", encoding="utf-8") as reader:
                for line in reader:
                    msg = self._parse(line)
                    if msg is not None:
                        self.messages.put(msg)
        except (OSError, UnicodeDecodeError):
            pass

    @staticmethod
    def _parse(line):
        parts = line.rstrip("\r\n").split("|", 3)
        if len(parts) < 3:
            return None
        try:
            run_id = int(parts[0])
        except ValueError:
            return None
        detail = parts[3] if len(parts) == 4 else ""
        return Message(run_id, parts[1], parts[2], detail)

    def get_all(self):
        """Забирає всі повідомлення, що вже надійшли (без очікування)."""
        result = []
        while True:
            try:
                result.append(self.messages.get_nowait())
            except queue.Empty:
                return result

    def close(self):
        self._closed = True
        try:
            self._sock.close()
        except OSError:
            pass


class Lab6App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Менеджер")
        self.root.geometry("460x470+50+50")
        self.root.resizable(False, False)
        self.proc_object2 = None
        self.proc_object3 = None
        self.script_dir = os.path.dirname(os.path.abspath(__file__))

        self.server = StatusServer()   # канал для повідомлень про стан
        self.run_id = 0                # номер поточного запуску
        self.pending = None            # (ім'я, процес, дедлайн) - від кого чекаємо повідомлення

        self._build_ui()
        atexit.register(self._cleanup)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(POLL_INTERVAL_MS, self._poll)

    def _build_ui(self):
        main_frame = ttk.Frame(self.root, padding=15)
        main_frame.pack(fill=tk.BOTH, expand=True)

        title = ttk.Label(
            main_frame,
            text="Лабораторна робота 6\nПобудова програмної системи\nз множини об'єктів.",
            justify=tk.CENTER,
            font=("Segoe UI", 11, "bold")
        )
        title.pack(pady=(0, 10))

        info = ttk.Label(
            main_frame,
            text="Варіант 3\n\n"
                 "1. Введіть параметри n, Min, Max\n"
                 "2. Lab6 запускає Object2 і чекає від нього повідомлення «готово»\n"
                 "3. Після цього запускається Object3 (дані беруться з буфера обміну)",
            justify=tk.LEFT
        )
        info.pack(pady=(0, 10))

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
        self.status.pack(pady=(12, 6))

        # Журнал отриманих повідомлень
        log_frame = ttk.LabelFrame(main_frame, text="Журнал повідомлень", padding=4)
        log_frame.pack(fill=tk.BOTH, expand=True)
        self.log = tk.Text(log_frame, height=7, width=50, font=("Consolas", 9), state=tk.DISABLED)
        self.log.pack(fill=tk.BOTH, expand=True)

    # допоміжні методи інтерфейсу
    def _set_status(self, text, color):
        self.status.config(text=text, foreground=color)

    def _log(self, text):
        self.log.config(state=tk.NORMAL)
        self.log.insert(tk.END, f"[{time.strftime('%H:%M:%S')}] {text}\n")
        self.log.see(tk.END)
        self.log.config(state=tk.DISABLED)

    # запуск
    def _launch(self, file_name, *args):
        path = os.path.join(self.script_dir, file_name)
        return subprocess.Popen(
            [sys.executable, path] + [str(a) for a in args],
            cwd=self.script_dir
        )

    def _wait_for(self, name, proc):
        """Запам'ятовує, від кого чекаємо повідомлення «готово» / «помилка»."""
        self.pending = (name, proc, time.time() + WAIT_TIMEOUT)

    def start_task(self):
        dialog = ParamDialog(self.root)
        self.root.wait_window(dialog)

        if not dialog.result:
            return

        n, min_val, max_val = dialog.result

        # Завершуємо попередні екземпляри та починаємо новий запуск
        self._terminate_children()
        self.run_id += 1
        self._log(f"--- запуск №{self.run_id}: n={n}, Min={min_val}, Max={max_val} ---")
        self._set_status("Запуск Object2...", "blue")

        # Object2 отримує параметри і порт, на якому Lab6 слухає повідомлення
        try:
            self.proc_object2 = self._launch(
                "Object2.py", n, min_val, max_val, self.server.port, self.run_id
            )
        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося запустити Object2:\n{e}")
            self._set_status("Помилка запуску Object2", "red")
            self._log(f"Lab6: не вдалося запустити Object2: {e}")
            return

        self._wait_for("Object2", self.proc_object2)

    def _start_object3(self):
        if self.proc_object3 is not None:
            return
        self._set_status("Запуск Object3...", "blue")
        try:
            self.proc_object3 = self._launch("Object3.py", self.server.port, self.run_id)
        except Exception as e:
            messagebox.showerror("Помилка", f"Не вдалося запустити Object3:\n{e}")
            self._set_status("Помилка запуску Object3", "red")
            self._log(f"Lab6: не вдалося запустити Object3: {e}")
            return
        self._wait_for("Object3", self.proc_object3)

    # обробка повідомлень
    def _poll(self):
        """Викликається кожні 100 мс: забирає повідомлення з черги та перевіряє очікування."""
        try:
            for msg in self.server.get_all():
                if msg.run_id == self.run_id:      # повідомлення від старих запусків ігноруємо
                    self._handle_message(msg)
            self._check_pending()
        finally:
            try:
                self.root.after(POLL_INTERVAL_MS, self._poll)
            except tk.TclError:
                pass    # вікно вже закрито

    def _handle_message(self, msg):
        line = f"{msg.sender}: {msg.state}"
        if msg.detail:
            line += f" ({msg.detail})"
        self._log(line)

        if msg.state == STATE_ERROR:
            self._fail(msg.sender, msg.detail)
        elif msg.sender == "Object2":
            if msg.state == STATE_STARTED:
                self._set_status("Object2 запущено, генерує вектор...", "blue")
            elif msg.state == STATE_READY:
                self.pending = None
                self._set_status("Object2 готовий. Запуск Object3...", "blue")
                self._start_object3()
        elif msg.sender == "Object3":
            if msg.state == STATE_STARTED:
                self._set_status("Object3 запущено, будує графік...", "blue")
            elif msg.state == STATE_READY:
                self.pending = None
                self._set_status("Система працює: Object2 і Object3 готові.", "green")

    def _fail(self, sender, detail):
        self.pending = None
        self._set_status(f"Помилка в {sender}", "red")
        messagebox.showerror(sender, detail or "Невідома помилка")

    def _check_pending(self):
        """Не блокуємо інтерфейс: перевіряємо, чи не завис / не впав об'єкт, від якого чекаємо відповідь."""
        if self.pending is None:
            return
        name, proc, deadline = self.pending
        now = time.time()
        exited = proc.poll() is not None
        if exited and deadline > now + 0.5:
            # процес уже завершився; даємо 0.5 с, щоб встигли дійти його останні повідомлення
            deadline = now + 0.5
            self.pending = (name, proc, deadline)
        if now >= deadline:
            if exited:
                reason = f"{name} завершився неочікувано (код {proc.returncode})"
            else:
                reason = f"{name} не надіслав повідомлення про стан за {WAIT_TIMEOUT:.0f} с"
            self._log(f"Lab6: {reason}")
            self._fail(name, reason)

    # завершення
    def _terminate_children(self):  # Завершує попередні процеси Object2, Object3
        self.pending = None
        for proc in (self.proc_object2, self.proc_object3):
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

    def _cleanup(self):
        self._terminate_children()
        self.server.close()

    def on_close(self):
        if messagebox.askokcancel("Вихід", "Завершити роботу та закрити дочірні вікна?"):
            self._cleanup()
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
