import asyncio
import threading
import tkinter as tk
from datetime import date, timedelta
from tkinter import messagebox, scrolledtext, ttk

from irctc_bot import IRCTCBot


TRAIN_OPTIONS = [
    "15910 - AVADH ASSAM EXP",
    "02570 - NDLS DBG SF SPL",
    "12566 - BIHAR S KRANTI",
    "12558 - SAPT KRANTI EXP",
    "14008 - SADHBHAWNA EXP",
    "15708 - ASR KIR EXPRESS",
    "15706 - CHAMPARAN HMSFR",
    "02564 - NDLS BJU SPL",
    "14006 - LICHCHIVI EXP",
    "15566 - VAISHALI EXP",
    "12562 - SWTANTRTA S EXP",
]

CLASS_OPTIONS = ["SL", "3E", "3A", "2A", "1A"]
QUOTA_OPTIONS = ["GENERAL", "TATKAL", "LADIES", "LOWER BERTH/SR.CITIZEN"]
GENDER_OPTIONS = ["M", "F", "T"]
BERTH_OPTIONS = ["NO PREFERENCE", "LOWER", "MIDDLE", "UPPER", "SIDE LOWER", "SIDE UPPER"]


class IRCTCApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Train Login & Booking Flow Demo - Educational Only")
        self.root.geometry("1200x850")
        self.root.minsize(1050, 720)
        self.root.configure(bg="#0f0f23")

        self.bot = None
        self.bot_thread = None
        self.passenger_rows = []

        self.setup_styles()
        self.create_widgets()
        self.rebuild_passenger_rows()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TLabel", background="#0f0f23", foreground="#e0e0e0", font=("Segoe UI", 10))
        style.configure("Header.TLabel", background="#0f0f23", foreground="#00ff88", font=("Segoe UI", 20, "bold"))
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=8)
        style.configure("Action.TButton", background="#00ff88", foreground="#000000")
        style.configure("Captcha.TButton", background="#ffaa00", foreground="#000000")
        style.configure("Stop.TButton", background="#ff4444", foreground="#ffffff")
        style.configure("TEntry", font=("Segoe UI", 10), padding=5)
        style.configure("TCombobox", font=("Segoe UI", 10), padding=5)
        style.configure("TNotebook", background="#0f0f23", borderwidth=0)
        style.configure("TNotebook.Tab", font=("Segoe UI", 11, "bold"), padding=(18, 9))

    def create_widgets(self):
        ttk.Label(self.root, text="Train Login & Booking Automation Demo", style="Header.TLabel").pack(pady=(10, 4))
        tk.Label(
            self.root,
            text="Login and Booking Form are kept separate",
            fg="#ffb86c", bg="#0f0f23", font=("Segoe UI", 10, "bold"),
        ).pack(pady=(0, 8))

        main = tk.Frame(self.root, bg="#0f0f23")
        main.pack(fill=tk.BOTH, expand=True, padx=16, pady=8)

        left = tk.Frame(main, bg="#0f0f23")
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.notebook = ttk.Notebook(left)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self.login_tab = tk.Frame(self.notebook, bg="#0f0f23")
        self.booking_tab = tk.Frame(self.notebook, bg="#0f0f23")
        self.notebook.add(self.login_tab, text="  Login  ")
        self.notebook.add(self.booking_tab, text="  Booking Form  ")

        self.create_login_tab()
        self.create_booking_tab()

        right = tk.LabelFrame(
            main, text=" Process Logs ", bg="#1a1a3e", fg="#00ff88",
            font=("Segoe UI", 12, "bold"), padx=10, pady=10,
        )
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=False, padx=(15, 0))
        self.log_box = scrolledtext.ScrolledText(
            right, width=44, height=40, font=("Consolas", 9),
            bg="#0a0a1a", fg="#00ff88", insertbackground="#ffffff",
        )
        self.log_box.pack(fill=tk.BOTH, expand=True)

        self.status_var = tk.StringVar(value="Ready...")
        self.status_lbl = tk.Label(
            self.root, textvariable=self.status_var, bg="#0f0f23", fg="#ffd700",
            font=("Segoe UI", 10, "bold"),
        )
        self.status_lbl.pack(pady=(0, 8))

    # ---------------- LOGIN TAB ----------------
    def create_login_tab(self):
        wrap = tk.Frame(self.login_tab, bg="#0f0f23")
        wrap.pack(fill=tk.BOTH, expand=True, padx=18, pady=18)

        cred_box = tk.LabelFrame(
            wrap, text=" Login Credentials ", bg="#1a1a3e", fg="#00ff88",
            font=("Segoe UI", 12, "bold"), padx=18, pady=18,
        )
        cred_box.pack(fill=tk.X, pady=(0, 14))

        tk.Label(cred_box, text="Username", bg="#1a1a3e", fg="#e0e0e0").pack(anchor=tk.W, pady=(0, 3))
        self.username = ttk.Entry(cred_box, width=45)
        self.username.pack(fill=tk.X, pady=(0, 12))

        tk.Label(cred_box, text="Password", bg="#1a1a3e", fg="#e0e0e0").pack(anchor=tk.W, pady=(0, 3))
        self.password = ttk.Entry(cred_box, width=45, show="•")
        self.password.pack(fill=tk.X)

        btn_frame = tk.Frame(wrap, bg="#0f0f23")
        btn_frame.pack(fill=tk.X, pady=14)

        self.login_start_btn = ttk.Button(
            btn_frame, text="▶ START LOGIN", command=self.start_login,
            style="Action.TButton", width=18,
        )
        self.login_start_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.captcha_btn = ttk.Button(
            btn_frame, text="✓ CAPTCHA FILLED", command=self.captcha_filled,
            style="Captcha.TButton", width=18, state=tk.DISABLED,
        )
        self.captcha_btn.pack(side=tk.LEFT, padx=8)

        self.login_stop_btn = ttk.Button(
            btn_frame, text="⏹ STOP / CLOSE", command=self.stop_bot,
            style="Stop.TButton", width=16, state=tk.DISABLED,
        )
        self.login_stop_btn.pack(side=tk.LEFT, padx=8)

        info = tk.LabelFrame(
            wrap, text=" Login Flow ", bg="#1a1a3e", fg="#ffd700",
            font=("Segoe UI", 11, "bold"), padx=14, pady=14,
        )
        info.pack(fill=tk.X, pady=12)
        tk.Label(
            info,
            text=(
                "1. Username and Password enter karo\n"
                "2. START LOGIN click karo\n"
                "3. Login page alag browser page mein open hogi aur credentials auto-fill honge\n"
                "4. CAPTCHA browser mein manually fill karo\n"
                "5. GUI mein CAPTCHA FILLED click karo\n"
                "6. Login demo complete hoga"
            ),
            bg="#1a1a3e", fg="#c9c9dc", justify=tk.LEFT, font=("Segoe UI", 10),
        ).pack(anchor=tk.W)

    # ---------------- BOOKING TAB ----------------
    def create_booking_tab(self):
        left_wrap = tk.Frame(self.booking_tab, bg="#0f0f23")
        left_wrap.pack(fill=tk.BOTH, expand=True)

        canvas = tk.Canvas(left_wrap, bg="#0f0f23", highlightthickness=0)
        scrollbar = ttk.Scrollbar(left_wrap, orient="vertical", command=canvas.yview)
        self.booking_content = tk.Frame(canvas, bg="#0f0f23")
        self.booking_content.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.booking_content, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.create_journey_box()
        self.create_contact_box()
        self.create_passenger_box()
        self.create_booking_buttons()

    def create_journey_box(self):
        box = tk.LabelFrame(
            self.booking_content, text=" Journey & Train Details ", bg="#1a1a3e", fg="#00ff88",
            font=("Segoe UI", 12, "bold"), padx=14, pady=12,
        )
        box.pack(fill=tk.X, padx=10, pady=(10, 6))

        self.from_station = self.add_entry(box, "From Station", "NEW DELHI", 0, 0)
        self.to_station = self.add_entry(box, "To Station", "MUZAFFARPUR JN", 0, 2)
        self.journey_date = self.add_entry(
            box, "Journey Date (DD/MM/YYYY)",
            (date.today() + timedelta(days=1)).strftime("%d/%m/%Y"), 1, 0,
        )

        tk.Label(box, text="Journey Class", bg="#1a1a3e", fg="#e0e0e0").grid(row=1, column=2, sticky="w", padx=6, pady=(6, 2))
        self.journey_class = ttk.Combobox(box, values=CLASS_OPTIONS, state="readonly", width=25)
        self.journey_class.set("SL")
        self.journey_class.grid(row=1, column=3, sticky="ew", padx=6, pady=(6, 2))

        tk.Label(box, text="Journey Quota", bg="#1a1a3e", fg="#e0e0e0").grid(row=2, column=0, sticky="w", padx=6, pady=(6, 2))
        self.journey_quota = ttk.Combobox(box, values=QUOTA_OPTIONS, state="readonly", width=25)
        self.journey_quota.set("GENERAL")
        self.journey_quota.grid(row=2, column=1, sticky="ew", padx=6, pady=(6, 2))

        tk.Label(box, text="Selected Train", bg="#1a1a3e", fg="#e0e0e0").grid(row=2, column=2, sticky="w", padx=6, pady=(6, 2))
        self.train_choice = ttk.Combobox(box, values=TRAIN_OPTIONS, state="readonly", width=29)
        self.train_choice.set("12566 - BIHAR S KRANTI")
        self.train_choice.grid(row=2, column=3, sticky="ew", padx=6, pady=(6, 2))

        tk.Label(box, text="No. of Passengers", bg="#1a1a3e", fg="#e0e0e0").grid(row=3, column=0, sticky="w", padx=6, pady=(6, 2))
        self.passenger_count = tk.Spinbox(box, from_=1, to=6, width=8, command=self.rebuild_passenger_rows)
        self.passenger_count.delete(0, tk.END)
        self.passenger_count.insert(0, "1")
        self.passenger_count.grid(row=3, column=1, sticky="w", padx=6, pady=(6, 2))
        self.passenger_count.bind("<FocusOut>", lambda e: self.rebuild_passenger_rows())
        self.passenger_count.bind("<Return>", lambda e: self.rebuild_passenger_rows())

        for col in range(4):
            box.grid_columnconfigure(col, weight=1)

    def create_contact_box(self):
        box = tk.LabelFrame(
            self.booking_content, text=" Contact Details ", bg="#1a1a3e", fg="#00ff88",
            font=("Segoe UI", 12, "bold"), padx=14, pady=12,
        )
        box.pack(fill=tk.X, padx=10, pady=6)
        self.mobile = self.add_entry(box, "Mobile Number", "9876543210", 0, 0)
        self.email = self.add_entry(box, "Email", "student@example.com", 0, 2)
        for col in range(4):
            box.grid_columnconfigure(col, weight=1)

    def create_passenger_box(self):
        self.passenger_box = tk.LabelFrame(
            self.booking_content, text=" Passenger Details ", bg="#1a1a3e", fg="#00ff88",
            font=("Segoe UI", 12, "bold"), padx=10, pady=10,
        )
        self.passenger_box.pack(fill=tk.X, padx=10, pady=6)

        headers = ["Name", "Age", "Gender", "Berth Preference"]
        for idx, text in enumerate(headers):
            tk.Label(
                self.passenger_box, text=text, bg="#1a1a3e", fg="#ffd700",
                font=("Segoe UI", 9, "bold"),
            ).grid(row=0, column=idx, padx=4, pady=4, sticky="w")

    def create_booking_buttons(self):
        frame = tk.Frame(self.booking_content, bg="#0f0f23")
        frame.pack(fill=tk.X, padx=10, pady=15)
        self.booking_start_btn = ttk.Button(
            frame, text="▶ START BOOKING FORM", command=self.start_booking,
            style="Action.TButton", width=24,
        )
        self.booking_start_btn.pack(side=tk.LEFT, padx=6)
        self.booking_stop_btn = ttk.Button(
            frame, text="⏹ STOP / CLOSE", command=self.stop_bot,
            style="Stop.TButton", width=18, state=tk.DISABLED,
        )
        self.booking_stop_btn.pack(side=tk.LEFT, padx=6)

    def add_entry(self, parent, label, default, row, col):
        tk.Label(parent, text=label, bg="#1a1a3e", fg="#e0e0e0").grid(row=row, column=col, sticky="w", padx=6, pady=(6, 2))
        entry = ttk.Entry(parent, width=28)
        entry.insert(0, default)
        entry.grid(row=row, column=col + 1, sticky="ew", padx=6, pady=(6, 2))
        return entry

    def rebuild_passenger_rows(self):
        if not hasattr(self, "passenger_count") or not hasattr(self, "passenger_box"):
            return
        try:
            count = max(1, min(6, int(self.passenger_count.get())))
        except Exception:
            count = 1

        old_values = []
        for row in self.passenger_rows:
            old_values.append({
                "name": row["name"].get(),
                "age": row["age"].get(),
                "gender": row["gender"].get(),
                "berth": row["berth"].get(),
            })
            for widget in row.values():
                widget.destroy()
        self.passenger_rows.clear()

        for i in range(count):
            saved = old_values[i] if i < len(old_values) else {}
            name = ttk.Entry(self.passenger_box, width=22)
            name.insert(0, saved.get("name", f"Passenger {i + 1}"))
            age = ttk.Entry(self.passenger_box, width=7)
            age.insert(0, saved.get("age", "30"))
            gender = ttk.Combobox(self.passenger_box, values=GENDER_OPTIONS, state="readonly", width=8)
            gender.set(saved.get("gender", "M"))
            berth = ttk.Combobox(self.passenger_box, values=BERTH_OPTIONS, state="readonly", width=18)
            berth.set(saved.get("berth", "NO PREFERENCE"))

            row_no = i + 1
            name.grid(row=row_no, column=0, padx=4, pady=5, sticky="ew")
            age.grid(row=row_no, column=1, padx=4, pady=5, sticky="ew")
            gender.grid(row=row_no, column=2, padx=4, pady=5, sticky="ew")
            berth.grid(row=row_no, column=3, padx=4, pady=5, sticky="ew")
            self.passenger_rows.append({"name": name, "age": age, "gender": gender, "berth": berth})

        self.passenger_box.grid_columnconfigure(0, weight=2)
        self.passenger_box.grid_columnconfigure(3, weight=2)

    def collect_booking_data(self):
        passengers = []
        for idx, row in enumerate(self.passenger_rows, start=1):
            name = row["name"].get().strip()
            age = row["age"].get().strip()
            if not name or not age.isdigit() or not (1 <= int(age) <= 125):
                raise ValueError(f"Passenger {idx} ka valid Name aur Age enter karein.")
            passengers.append({
                "name": name,
                "age": int(age),
                "gender": row["gender"].get(),
                "berth": row["berth"].get(),
            })

        required = {
            "From Station": self.from_station.get().strip(),
            "To Station": self.to_station.get().strip(),
            "Journey Date": self.journey_date.get().strip(),
            "Mobile": self.mobile.get().strip(),
        }
        missing = [label for label, value in required.items() if not value]
        if missing:
            raise ValueError("Missing fields: " + ", ".join(missing))

        return {
            "from_station": self.from_station.get().strip(),
            "to_station": self.to_station.get().strip(),
            "journey_date": self.journey_date.get().strip(),
            "journey_class": self.journey_class.get(),
            "journey_quota": self.journey_quota.get(),
            "train_number": self.train_choice.get().split(" - ", 1)[0],
            "mobile": self.mobile.get().strip(),
            "email": self.email.get().strip(),
            "passengers": passengers,
        }

    # ---------------- SHARED ACTIONS ----------------
    def log(self, message):
        self.root.after(0, lambda: self._log(message))

    def _log(self, message):
        from datetime import datetime
        self.log_box.insert(tk.END, f"[{datetime.now().strftime('%H:%M:%S')}] {message}\n")
        self.log_box.see(tk.END)

    def status(self, message):
        self.root.after(0, lambda: self.status_var.set(message))

    def captcha_alert(self, visible):
        self.root.after(0, lambda: self._captcha_alert(visible))

    def _captcha_alert(self, visible):
        self.captcha_btn.config(state=tk.NORMAL if visible else tk.DISABLED)
        if visible:
            self.status_var.set("CAPTCHA browser mein manually fill karo, phir CAPTCHA FILLED click karo.")

    def set_running(self, mode):
        running = mode is not None
        self.login_start_btn.config(state=tk.DISABLED if running else tk.NORMAL)
        self.booking_start_btn.config(state=tk.DISABLED if running else tk.NORMAL)
        self.login_stop_btn.config(state=tk.NORMAL if running else tk.DISABLED)
        self.booking_stop_btn.config(state=tk.NORMAL if running else tk.DISABLED)
        if not running:
            self.captcha_btn.config(state=tk.DISABLED)

    def start_login(self):
        username = self.username.get().strip()
        password = self.password.get().strip()
        if not username or not password:
            messagebox.showwarning("Missing Fields", "Username aur Password dono enter karo.")
            return

        self.set_running("login")
        self.log_box.delete(1.0, tk.END)
        self.log("=" * 45)
        self.log("LOGIN FLOW START")
        self.log("=" * 45)

        self.bot = IRCTCBot(
            log_callback=self.log,
            status_callback=self.status,
            captcha_callback=self.captcha_alert,
        )
        self.bot_thread = threading.Thread(
            target=self.run_login_async,
            args=(username, password),
            daemon=True,
        )
        self.bot_thread.start()

    def run_login_async(self, username, password):
        asyncio.run(self.bot.run_login_demo(username, password))
        self.root.after(0, self.reset_ui)

    def captcha_filled(self):
        if self.bot:
            self.bot.signal_captcha_filled()
            self.log(">>> CAPTCHA filled signal diya gaya.")
            self.captcha_btn.config(state=tk.DISABLED)

    def start_booking(self):
        self.rebuild_passenger_rows()
        try:
            booking = self.collect_booking_data()
        except ValueError as exc:
            messagebox.showwarning("Check Fields", str(exc))
            return

        self.set_running("booking")
        self.log_box.delete(1.0, tk.END)
        self.log("=" * 45)
        self.log("BOOKING FORM FLOW START")
        self.log("=" * 45)

        self.bot = IRCTCBot(log_callback=self.log, status_callback=self.status)
        self.bot_thread = threading.Thread(
            target=self.run_booking_async,
            args=(booking,),
            daemon=True,
        )
        self.bot_thread.start()

    def run_booking_async(self, booking):
        asyncio.run(self.bot.run_booking_demo(booking))
        self.root.after(0, self.reset_ui)

    def stop_bot(self):
        if self.bot:
            self.bot.request_stop()
            self.log(">>> STOP signal bheja gaya...")
        self.login_stop_btn.config(state=tk.DISABLED)
        self.booking_stop_btn.config(state=tk.DISABLED)

    def reset_ui(self):
        self.set_running(None)
        self.status_var.set("Ready...")
