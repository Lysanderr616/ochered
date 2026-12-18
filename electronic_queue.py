import tkinter as tk
from tkinter import ttk, messagebox
import csv
import os
from datetime import datetime

APP_DIR = os.path.dirname(os.path.abspath(__file__))
QUEUE_FILE = os.path.join(APP_DIR, "queue.csv")
HISTORY_FILE = os.path.join(APP_DIR, "history.csv")

QUEUE_FIELDS = ["number", "name", "service", "category", "created", "status", "window", "called_at", "started_at", "finished_at"]
HISTORY_FIELDS = ["number", "name", "service", "category", "window", "created", "called_at", "started_at", "finished_at", "duration_minutes"]

PRIORITY = {"Льготный": 0, "По записи": 1, "Без записи": 2}
AVG_SERVICE_MINUTES = 10


def read_csv(path, fields):
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", newline="", encoding="utf-8-sig") as file:
            return list(csv.DictReader(file))
    except (OSError, csv.Error):
        return []


def write_csv(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


class QueueApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Электронная очередь")
        self.root.geometry("1120x720")
        self.root.minsize(950, 620)
        self.root.configure(bg="#eef2f7")

        self.tickets = read_csv(QUEUE_FILE, QUEUE_FIELDS)
        self.history = read_csv(HISTORY_FILE, HISTORY_FIELDS)
        self.counters = self.load_counters()
        self.window_vars = {}

        self.setup_style()
        self.build_ui()
        self.refresh()

    def load_counters(self):
        counters = {str(i): 0 for i in range(1, 5)}
        for item in self.tickets:
            try:
                n = int(item["number"].split("-")[-1])
                counters["1"] = max(counters["1"], n)
            except (ValueError, IndexError, KeyError):
                pass
        for item in self.history:
            try:
                n = int(item["number"].split("-")[-1])
                counters["1"] = max(counters["1"], n)
            except (ValueError, IndexError, KeyError):
                pass
        return counters

    def setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", rowheight=29, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        style.configure("TButton", font=("Segoe UI", 10), padding=7)
        style.configure("TLabel", font=("Segoe UI", 10))
        style.configure("Header.TLabel", font=("Segoe UI", 20, "bold"), background="#eef2f7", foreground="#172554")
        style.configure("Card.TLabelframe", background="white", padding=12)
        style.configure("Card.TLabelframe.Label", font=("Segoe UI", 11, "bold"), foreground="#1e3a8a")

    def build_ui(self):
        header = tk.Frame(self.root, bg="#1e3a8a", height=76)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="ЭЛЕКТРОННАЯ ОЧЕРЕДЬ", bg="#1e3a8a", fg="white",
                 font=("Segoe UI", 21, "bold")).pack(side="left", padx=24, pady=17)
        tk.Label(header, text="Система обслуживания посетителей", bg="#1e3a8a", fg="#dbeafe",
                 font=("Segoe UI", 10)).pack(side="right", padx=24)

        main = tk.Frame(self.root, bg="#eef2f7", padx=16, pady=14)
        main.pack(fill="both", expand=True)

        top = tk.Frame(main, bg="#eef2f7")
        top.pack(fill="x", pady=(0, 12))

        form = ttk.LabelFrame(top, text="Выдача талона", style="Card.TLabelframe")
        form.pack(side="left", fill="y", padx=(0, 12))

        tk.Label(form, text="ФИО посетителя:", bg="white").grid(row=0, column=0, sticky="w", pady=5)
        self.name_entry = ttk.Entry(form, width=28)
        self.name_entry.grid(row=1, column=0, sticky="ew", pady=(0, 8))

        tk.Label(form, text="Услуга:", bg="white").grid(row=2, column=0, sticky="w", pady=5)
        self.service_box = ttk.Combobox(form, width=25, state="readonly",
            values=["Консультация", "Подача документов", "Получение документов", "Оплата", "Другая услуга"])
        self.service_box.current(0)
        self.service_box.grid(row=3, column=0, sticky="ew", pady=(0, 8))

        tk.Label(form, text="Категория посетителя:", bg="white").grid(row=4, column=0, sticky="w", pady=5)
        self.category_box = ttk.Combobox(form, width=25, state="readonly",
            values=list(PRIORITY.keys()))
        self.category_box.current(2)
        self.category_box.grid(row=5, column=0, sticky="ew", pady=(0, 10))

        ttk.Button(form, text="＋ Выдать талон", command=self.add_ticket).grid(row=6, column=0, sticky="ew")
        self.ticket_result = tk.Label(form, text="Новый талон появится здесь", bg="white",
                                       fg="#1d4ed8", font=("Segoe UI", 10, "bold"), wraplength=230)
        self.ticket_result.grid(row=7, column=0, pady=(10, 0), sticky="w")

        summary = ttk.LabelFrame(top, text="Состояние очереди", style="Card.TLabelframe")
        summary.pack(side="left", fill="both", expand=True)
        self.summary_label = tk.Label(summary, text="", bg="white", justify="left",
                                      font=("Segoe UI", 12), anchor="nw")
        self.summary_label.pack(fill="both", expand=True, padx=8, pady=8)

        middle = ttk.LabelFrame(main, text="Текущая очередь", style="Card.TLabelframe")
        middle.pack(fill="both", expand=True, pady=(0, 12))

        columns = ("number", "name", "service", "category", "status", "wait")
        self.tree = ttk.Treeview(middle, columns=columns, show="headings", height=9)
        headings = {
            "number": "Талон", "name": "Посетитель", "service": "Услуга",
            "category": "Категория", "status": "Статус", "wait": "Ожидание"
        }
        widths = {"number": 90, "name": 170, "service": 190, "category": 130, "status": 120, "wait": 110}
        for col in columns:
            self.tree.heading(col, text=headings[col])
            self.tree.column(col, width=widths[col], anchor="center")
        scrollbar = ttk.Scrollbar(middle, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        scrollbar.pack(side="right", fill="y", padx=(0, 8), pady=8)

        windows = tk.Frame(main, bg="#eef2f7")
        windows.pack(fill="x")
        for i in range(1, 5):
            card = ttk.LabelFrame(windows, text=f"Окно №{i}", style="Card.TLabelframe")
            card.pack(side="left", fill="both", expand=True, padx=(0 if i == 1 else 6, 0))
            var = tk.StringVar(value="Свободно")
            self.window_vars[str(i)] = var
            tk.Label(card, textvariable=var, bg="white", fg="#334155",
                     font=("Segoe UI", 9), wraplength=180, height=2).pack(fill="x", pady=(0, 6))
            ttk.Button(card, text="Вызвать следующего",
                       command=lambda x=i: self.call_next(x)).pack(fill="x", pady=2)
            ttk.Button(card, text="Начать приём",
                       command=lambda x=i: self.start_service(x)).pack(fill="x", pady=2)
            ttk.Button(card, text="Завершить приём",
                       command=lambda x=i: self.finish_service(x)).pack(fill="x", pady=2)

        footer = tk.Frame(main, bg="#eef2f7")
        footer.pack(fill="x", pady=(10, 0))
        ttk.Button(footer, text="Обновить", command=self.refresh).pack(side="left")
        ttk.Button(footer, text="История обслуживания", command=self.show_history).pack(side="left", padx=8)
        ttk.Button(footer, text="Сохранить данные", command=self.save_data).pack(side="left")
        tk.Label(footer, text="Данные сохраняются в CSV автоматически",
                 bg="#eef2f7", fg="#64748b", font=("Segoe UI", 9)).pack(side="right")

    def next_number(self):
        all_numbers = []
        for row in self.tickets + self.history:
            try:
                all_numbers.append(int(row["number"].split("-")[-1]))
            except (ValueError, IndexError, KeyError):
                continue
        return f"A-{max(all_numbers, default=0) + 1:03d}"

    def add_ticket(self):
        name = self.name_entry.get().strip()
        if not name:
            messagebox.showwarning("Внимание", "Введите имя посетителя.")
            return
        number = self.next_number()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ticket = {
            "number": number, "name": name, "service": self.service_box.get(),
            "category": self.category_box.get(), "created": now, "status": "Ожидает",
            "window": "", "called_at": "", "started_at": "", "finished_at": ""
        }
        self.tickets.append(ticket)
        self.name_entry.delete(0, "end")
        self.ticket_result.config(text=f"Ваш талон: {number}\nУслуга: {ticket['service']}")
        self.save_data()
        self.refresh()

    def waiting_tickets(self):
        waiting = [t for t in self.tickets if t["status"] == "Ожидает"]
        return sorted(waiting, key=lambda t: (PRIORITY.get(t["category"], 2), t["created"]))

    def current_ticket(self, window):
        for ticket in self.tickets:
            if ticket["window"] == str(window) and ticket["status"] in ("Вызван", "Обслуживается"):
                return ticket
        return None

    def call_next(self, window):
        if self.current_ticket(window):
            messagebox.showinfo("Окно занято", f"Сначала завершите обслуживание в окне №{window}.")
            return
        waiting = self.waiting_tickets()
        if not waiting:
            messagebox.showinfo("Очередь пуста", "Нет посетителей, ожидающих обслуживания.")
            return
        ticket = waiting[0]
        ticket["status"] = "Вызван"
        ticket["window"] = str(window)
        ticket["called_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.save_data()
        self.refresh()

    def start_service(self, window):
        ticket = self.current_ticket(window)
        if not ticket:
            messagebox.showinfo("Нет посетителя", "Сначала вызовите посетителя.")
            return
        if ticket["status"] == "Обслуживается":
            messagebox.showinfo("Информация", "Приём уже начат.")
            return
        ticket["status"] = "Обслуживается"
        ticket["started_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.save_data()
        self.refresh()

    def finish_service(self, window):
        ticket = self.current_ticket(window)
        if not ticket:
            messagebox.showinfo("Нет посетителя", "В этом окне нет активного талона.")
            return
        if ticket["status"] != "Обслуживается":
            messagebox.showwarning("Внимание", "Сначала нажмите «Начать приём».")
            return
        finished = datetime.now()
        ticket["finished_at"] = finished.strftime("%Y-%m-%d %H:%M:%S")
        try:
            started = datetime.strptime(ticket["started_at"], "%Y-%m-%d %H:%M:%S")
            duration = max(1, round((finished - started).total_seconds() / 60))
        except (ValueError, TypeError):
            duration = AVG_SERVICE_MINUTES
        record = {key: ticket.get(key, "") for key in HISTORY_FIELDS if key != "duration_minutes"}
        record["duration_minutes"] = str(duration)
        self.history.append(record)
        self.tickets.remove(ticket)
        self.save_data()
        self.refresh()
        messagebox.showinfo("Готово", f"Обслуживание талона {ticket['number']} завершено.")

    def estimated_wait(self, ticket):
        waiting = self.waiting_tickets()
        ahead = next((i for i, item in enumerate(waiting) if item is ticket), 0)
        busy = sum(1 for i in range(1, 5) if self.current_ticket(i))
        free_windows = max(1, 4 - busy)
        return round((ahead * AVG_SERVICE_MINUTES) / free_windows)

    def refresh(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for ticket in self.waiting_tickets():
            wait = self.estimated_wait(ticket)
            self.tree.insert("", "end", values=(
                ticket["number"], ticket["name"], ticket["service"],
                ticket["category"], ticket["status"], f"≈ {wait} мин."
            ))
        waiting_count = sum(1 for t in self.tickets if t["status"] == "Ожидает")
        serving_count = sum(1 for t in self.tickets if t["status"] == "Обслуживается")
        called_count = sum(1 for t in self.tickets if t["status"] == "Вызван")
        done_count = len(self.history)
        self.summary_label.config(text=(
            f"Ожидают: {waiting_count}\n"
            f"Вызваны: {called_count}\n"
            f"Обслуживаются: {serving_count}\n"
            f"Завершено всего: {done_count}\n\n"
            f"Приоритет обслуживания:\n"
            f"1. Льготные посетители\n"
            f"2. По предварительной записи\n"
            f"3. Без записи\n\n"
            f"Среднее время обслуживания для расчёта: {AVG_SERVICE_MINUTES} мин."
        ))
        for i in range(1, 5):
            ticket = self.current_ticket(i)
            if ticket:
                self.window_vars[str(i)].set(
                    f"{ticket['number']} — {ticket['name']}\nСтатус: {ticket['status']}"
                )
            else:
                self.window_vars[str(i)].set("Свободно")

    def save_data(self):
        try:
            write_csv(QUEUE_FILE, QUEUE_FIELDS, self.tickets)
            write_csv(HISTORY_FILE, HISTORY_FIELDS, self.history)
        except OSError as error:
            messagebox.showerror("Ошибка сохранения", str(error))

    def show_history(self):
        win = tk.Toplevel(self.root)
        win.title("История обслуживания")
        win.geometry("900x420")
        cols = ("number", "name", "service", "category", "window", "finished_at", "duration_minutes")
        table = ttk.Treeview(win, columns=cols, show="headings")
        labels = {
            "number": "Талон", "name": "Посетитель", "service": "Услуга",
            "category": "Категория", "window": "Окно", "finished_at": "Время завершения",
            "duration_minutes": "Минут"
        }
        for col in cols:
            table.heading(col, text=labels[col])
            table.column(col, width=125, anchor="center")
        for row in reversed(self.history):
            table.insert("", "end", values=tuple(row.get(c, "") for c in cols))
        table.pack(fill="both", expand=True, padx=10, pady=10)
        ttk.Button(win, text="Закрыть", command=win.destroy).pack(pady=(0, 10))

    def on_close(self):
        self.save_data()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = QueueApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()
