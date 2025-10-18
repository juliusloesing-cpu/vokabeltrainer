"""
vokabeltrainer_ultimate.py
Ein-Fenster Vokabeltrainer mit Sidebar:
- Start (Training)
- Vokabel-Editor (Add/Edit/Delete/Sort/Search, kein neues Fenster)
- Statistik (Tabelle + Heatmap)
"""

import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, messagebox
import csv, os, json, random, time, datetime, re, unicodedata
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# ------------------- Pfade (anpassen) -------------------
pfad_vokabeln = r"C:\Users\juliu\Vokabeltrainer\vokabeln.csv.csv"
pfad_statistik = r"C:\Users\juliu\Vokabeltrainer\statistik.csv.csv"
pfad_heatmap = r"C:\Users\juliu\Vokabeltrainer\heatmap.json"

# ------------------- Hilfsfunktionen -------------------
def ensure_parent_dir(path):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)

def lade_vokabeln(dateiname):
    vokabeln = []
    try:
        if not os.path.exists(dateiname):
            ensure_parent_dir(dateiname)
            # lege Datei mit Header an
            with open(dateiname, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=["indonesisch", "deutsch"])
                writer.writeheader()
            return vokabeln
        with open(dateiname, encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for zeile in reader:
                indo = zeile.get("indonesisch", "").strip()
                de = zeile.get("deutsch", "").strip()
                if indo and de:
                    vokabeln.append({"indonesisch": indo, "deutsch": de})
    except Exception as e:
        messagebox.showerror("Fehler", f"Laden der Vokabeldatei fehlgeschlagen:\n{e}")
    return vokabeln

def speichere_vokabeln(dateiname, vokabeln):
    try:
        ensure_parent_dir(dateiname)
        with open(dateiname, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["indonesisch", "deutsch"])
            writer.writeheader()
            for v in vokabeln:
                writer.writerow(v)
    except Exception as e:
        messagebox.showerror("Fehler", f"Speichern der Vokabeln fehlgeschlagen:\n{e}")

def speichere_statistik(dateiname, richtige, gesamt, dauer, level):
    try:
        ensure_parent_dir(dateiname)
        header = ["Richtige", "Gesamt", "Prozent", "Dauer (s)", "Level", "Datum"]
        prozent = round((richtige / gesamt) * 100, 1) if gesamt > 0 else 0
        zeile = [richtige, gesamt, prozent, dauer, level, datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")]
        datei_existiert = os.path.exists(dateiname)
        with open(dateiname, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if not datei_existiert:
                writer.writerow(header)
            writer.writerow(zeile)
    except Exception as e:
        messagebox.showerror("Fehler", f"Speichern der Statistik fehlgeschlagen:\n{e}")

def lade_heatmap(dateiname):
    if os.path.exists(dateiname):
        try:
            with open(dateiname, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def speichere_heatmap(dateiname, heatmap):
    try:
        ensure_parent_dir(dateiname)
        with open(dateiname, "w", encoding="utf-8") as f:
            json.dump(heatmap, f, ensure_ascii=False, indent=2)
    except Exception as e:
        messagebox.showerror("Fehler", f"Heatmap speichern fehlgeschlagen:\n{e}")

def normalisiere_text(text):
    if not isinstance(text, str): return ""
    s = unicodedata.normalize("NFKD", text)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9äöüß ]", "", s)
    s = re.sub(r"\s+", " ", s)
    return s

# ------------------- Hauptklasse -------------------
class VokabelTrainer(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("🇮🇩➡️🇩🇪 Vokabeltrainer Ultimate")
        self.geometry("1000x750")
        self.minsize(900, 650)
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # Pfade / Daten
        self.pfad_vokabeln = pfad_vokabeln
        self.pfad_statistik = pfad_statistik
        self.pfad_heatmap = pfad_heatmap

        self.vokabeln = lade_vokabeln(self.pfad_vokabeln)
        self.heatmap = lade_heatmap(self.pfad_heatmap)

        # State für Training
        self.richtige = 0
        self.gesamt = 0
        self.level = 1
        self.xp = 0
        self.xp_per_level = 20
        self.level_icons = ["🥉", "🥈", "🥇", "💎"]
        self.startzeit = None
        self.aktuelle_vokabel = None
        self.tages_training = 0
        self.modus_auswahl = "1"  # "1": id->de, "2": de->id, "3": mix
        self.streak = 0
        self.max_streak = 0

        # Animation state
        self._br_particles_started = False

        # GUI
        self.erzeuge_layout()
        self.after(250, self.start_bottom_right_particles)

    # ------------------- Layout -------------------
    def erzeuge_layout(self):
        self.grid_columnconfigure(1, weight=1)
        # Sidebar (collapsible)
        self.frame_sidebar = ctk.CTkFrame(self, width=60, fg_color="#1e1e1e")
        self.frame_sidebar.grid(row=0, column=0, rowspan=10, sticky="nsw")
        self.frame_sidebar.grid_propagate(False)

        self.sidebar_toggle_btn = ctk.CTkButton(self.frame_sidebar, text="☰", width=40, height=40,
                                                corner_radius=10, fg_color="#2a2a2a", hover_color="#333333",
                                                command=self.toggle_sidebar)
        self.sidebar_toggle_btn.pack(pady=12)

        # Sidebar buttons (not packed yet)
        self.sidebar_buttons_map = {
            "main": "🏠  Start",
            "vokabeln": "📚  Vokabeln",
            "statistik": "📊  Statistik"
        }
        self.sidebar_buttons = {}  # name -> button
        for name, label in self.sidebar_buttons_map.items():
            btn = ctk.CTkButton(self.frame_sidebar, text=label,
                                width=180, height=42, corner_radius=12,
                                fg_color="#2a2a2a", hover_color="#333333",
                                anchor="w",
                                command=lambda n=name: (self.switch_page(n), self.highlight_sidebar(self.sidebar_buttons_map[n])))
            btn.pack_forget()
            self.sidebar_buttons[name] = btn

        # Main container with pages
        self.frame_container = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_container.grid(row=0, column=1, rowspan=10, sticky="nsew")
        self.frame_container.grid_columnconfigure(0, weight=1)
        self.frame_container.grid_rowconfigure(0, weight=1)

        # pages
        self.frames = {}
        for name in ("main", "vokabeln", "statistik"):
            f = ctk.CTkFrame(self.frame_container, fg_color="transparent")
            f.grid(row=0, column=0, sticky="nsew")
            self.frames[name] = f

        # build main page
        self.build_main_page()
        # editor and statistik are built on demand
        self.switch_page("main")

    # ------------------- Sidebar helpers -------------------
    def toggle_sidebar(self):
        cur_w = self.frame_sidebar.cget("width")
        if cur_w == 60:
            # expand
            self.frame_sidebar.configure(width=220)
            for btn in self.sidebar_buttons.values():
                btn.pack(pady=8, padx=8, anchor="w")
            self.highlight_sidebar(self.sidebar_buttons_map["main"])
        else:
            # collapse
            self.frame_sidebar.configure(width=60)
            for btn in self.sidebar_buttons.values():
                btn.pack_forget()

    def highlight_sidebar(self, label_text):
        # Explicit colors (customtkinter requires non-None)
        for name, btn in self.sidebar_buttons.items():
            if btn.cget("text") == label_text:
                btn.configure(fg_color="#2a9d8f", text_color="white")
            else:
                btn.configure(fg_color="transparent", text_color="white")

    def switch_page(self, name):
        if name not in self.frames: return
        self.frames[name].tkraise()
        # rebuild dynamic pages when switching
        if name == "main":
            self.build_main_page()
            self.highlight_sidebar(self.sidebar_buttons_map["main"])
        elif name == "vokabeln":
            self.zeige_vokabel_editor()
            self.highlight_sidebar(self.sidebar_buttons_map["vokabeln"])
        elif name == "statistik":
            self.zeige_statistik()
            self.highlight_sidebar(self.sidebar_buttons_map["statistik"])

    # ------------------- Main / Training -------------------
    def build_main_page(self):
        f = self.frames["main"]
        for w in f.winfo_children(): w.destroy()

        # Title
        lbl_title = ctk.CTkLabel(f, text="🇮🇩 Indonesisch–Deutsch Vokabeltrainer 🇩🇪",
                                 font=ctk.CTkFont(size=26, weight="bold"))
        lbl_title.pack(pady=(20, 10))

        # Modus buttons
        frame_modus = ctk.CTkFrame(f, fg_color="transparent")
        frame_modus.pack(pady=(5, 12))
        self.btn_id_de = ctk.CTkButton(frame_modus, text="🇮🇩 → 🇩🇪\nIndonesisch ➜ Deutsch", height=80, width=220,
                                       fg_color="#4caf50", command=lambda: self.set_modus("1"))
        self.btn_id_de.grid(row=0, column=0, padx=6)
        self.btn_de_id = ctk.CTkButton(frame_modus, text="🇩🇪 → 🇮🇩\nDeutsch ➜ Indonesisch", height=80, width=220,
                                       fg_color="#2196f3", command=lambda: self.set_modus("2"))
        self.btn_de_id.grid(row=0, column=1, padx=6)
        self.btn_mix = ctk.CTkButton(frame_modus, text="🔀 Gemischt\nBeide Richtungen", height=80, width=220,
                                     fg_color="#ff9800", command=lambda: self.set_modus("3"))
        self.btn_mix.grid(row=0, column=2, padx=6)
        self.set_modus(self.modus_auswahl)

        # Frage / Eingabe
        self.frage_label = ctk.CTkLabel(f, text="Klicke auf Start, um die Sitzung zu beginnen.",
                                        font=ctk.CTkFont(size=18, weight="bold"), wraplength=700, justify="center")
        self.frage_label.pack(pady=(6, 8))

        self.eingabe = ctk.CTkEntry(f, placeholder_text="Antwort hier eingeben ...", width=520, height=38,
                                    font=ctk.CTkFont(size=14))
        self.eingabe.pack(pady=(3, 10))
        self.eingabe.bind("<Return>", self.pruefe_antwort)

        # Buttons
        frame_btn = ctk.CTkFrame(f, fg_color="transparent")
        frame_btn.pack(pady=8)
        self.btn_start = ctk.CTkButton(frame_btn, text="Start", width=120, command=self.starte, fg_color="#4caf50")
        self.btn_start.grid(row=0, column=0, padx=6)
        self.btn_pruefen = ctk.CTkButton(frame_btn, text="Prüfen", width=120, command=self.pruefe_antwort, fg_color="#2196f3")
        self.btn_pruefen.grid(row=0, column=1, padx=6)
        self.btn_beenden = ctk.CTkButton(frame_btn, text="Beenden", width=120, command=self.zeige_endfenster, fg_color="#f44336")
        self.btn_beenden.grid(row=0, column=2, padx=6)

        # Ergebnisse / Statistik
        self.ergebnis_label = ctk.CTkLabel(f, text="", font=ctk.CTkFont(size=18, weight="bold"))
        self.ergebnis_label.pack(pady=(8, 4))
        self.stat_label = ctk.CTkLabel(f, text="Noch keine Abfrage gestartet.", font=ctk.CTkFont(size=14))
        self.stat_label.pack(pady=(4, 4))
        self.streak_label = ctk.CTkLabel(f, text=f"Aktuelle Streak: {self.streak} | Max Streak: {self.max_streak}",
                                         font=ctk.CTkFont(size=14))
        self.streak_label.pack(pady=(4, 8))

        # Level & Progress
        frame_progress = ctk.CTkFrame(f, fg_color="transparent")
        frame_progress.pack(pady=8)
        self.level_label = ctk.CTkLabel(frame_progress, text=f"{self.level_icons[min(self.level-1, len(self.level_icons)-1)]} Level {self.level}",
                                        font=ctk.CTkFont(size=16, weight="bold"))
        self.level_label.pack(pady=(5,2))
        self.level_progress = ctk.CTkProgressBar(frame_progress, width=480)
        self.level_progress.pack(pady=(0,6))
        self.level_progress.set(self.xp / self.xp_per_level if self.xp_per_level else 0)
        self.tages_label = ctk.CTkLabel(f, text=f"Heute geübte Vokabeln: {self.tages_training}",
                                        font=ctk.CTkFont(size=14))
        self.tages_label.pack(pady=(4,10))

    def set_modus(self, value):
        self.modus_auswahl = value
        for btn in (self.btn_id_de, self.btn_de_id, self.btn_mix):
            btn.configure(border_width=0)
        if value == "1":
            self.btn_id_de.configure(border_width=3, border_color="white")
        elif value == "2":
            self.btn_de_id.configure(border_width=3, border_color="white")
        else:
            self.btn_mix.configure(border_width=3, border_color="white")

    def starte(self):
        self.richtige = 0; self.gesamt = 0; self.level = 1; self.xp = 0; self.tages_training = 0
        self.streak = 0; self.max_streak = 0
        self.startzeit = time.time()
        self.ergebnis_label.configure(text="")
        self.stat_label.configure(text="Abfrage läuft...")
        self.level_label.configure(text=f"{self.level_icons[0]} Level {self.level}")
        self.level_progress.set(0)
        self.streak_label.configure(text="Aktuelle Streak: 0 | Max Streak: 0")
        self.tages_label.configure(text="Heute geübte Vokabeln: 0")
        self.neue_frage()

    def neue_frage(self):
        if not self.vokabeln:
            self.frage_label.configure(text="Keine Vokabeln vorhanden. Bitte Vokabeln hinzufügen.")
            return
        self.eingabe.delete(0, "end")
        self.aktuelle_vokabel = random.choice(self.vokabeln)
        modus = self.modus_auswahl
        richtung = 0 if modus == "1" else 1 if modus == "2" else random.choice([0,1])
        if richtung == 0:
            self.frage_label.configure(text=f"Was heißt '{self.aktuelle_vokabel['indonesisch']}' auf Deutsch?")
            self.antwort = self.aktuelle_vokabel["deutsch"]
        else:
            self.frage_label.configure(text=f"Was heißt '{self.aktuelle_vokabel['deutsch']}' auf Indonesisch?")
            self.antwort = self.aktuelle_vokabel["indonesisch"]

    # ------------------- Antwort prüfen -------------------
    def pruefe_antwort(self, event=None):
        user = self.eingabe.get().strip()
        if not user:
            return
        self.gesamt += 1
        self.tages_training += 1
        self.tages_label.configure(text=f"Heute geübte Vokabeln: {self.tages_training}")
        user_clean = normalisiere_text(user)
        antworten = re.split(r"[;,/|]", self.antwort)
        antworten = [normalisiere_text(a) for a in antworten]

        heute = datetime.datetime.now().strftime("%Y-%m-%d")
        if heute not in self.heatmap:
            self.heatmap[heute] = {"richtig": 0, "falsch": 0}

        if user_clean in antworten:
            self.richtige += 1
            self.heatmap[heute]["richtig"] += 1
            self.streak += 1
            if self.streak > self.max_streak:
                self.max_streak = self.streak
            bonus = self.streak // 3
            self.add_xp(random.randint(1,3) + bonus)
            self.ergebnis_label.configure(text="✅ Richtig!", text_color="green")
        else:
            self.heatmap[heute]["falsch"] += 1
            self.streak = 0
            korrekt = antworten[0] if antworten else self.antwort
            self.ergebnis_label.configure(text=f"❌ Falsch! Richtige Antwort: {korrekt}", text_color="red")

        self.update_statistik()
        speichere_heatmap(self.pfad_heatmap, self.heatmap)
        self.neue_frage()

    # ------------------- XP & Level -------------------
    def add_xp(self, amount=1):
        self.xp += amount
        leveled_up = False
        while self.xp >= self.xp_per_level:
            self.xp -= self.xp_per_level
            self.level += 1
            icon = self.level_icons[min(self.level-1, len(self.level_icons)-1)]
            self.level_label.configure(text=f"{icon} Level {self.level}")
            leveled_up = True
        self.level_progress.set(self.xp / self.xp_per_level if self.xp_per_level else 0)
        if leveled_up:
            self.level_up_animation()
            messagebox.showinfo("🎉 Level up!", f"Du bist jetzt Level {self.level}!")
        self.streak_label.configure(text=f"Aktuelle Streak: {self.streak} | Max Streak: {self.max_streak}")

    def level_up_animation(self):
        original_color = "#ff6f00"
        colors = ["#ff6f00", "#ffd54f", "#ff6f00"]
        i = 0
        def animate():
            nonlocal i
            self.level_label.configure(text_color=colors[i % len(colors)])
            i += 1
            if i < 6:
                self.after(150, animate)
            else:
                self.level_label.configure(text_color=original_color)
        animate()
        self.start_confetti(color_palette=["#ff6f00", "#ffd54f", "#ff6f00"], count=60, duration=5)

    # ------------------- Confetti (sauber) -------------------
    def start_confetti(self, color_palette=None, count=50, duration=5):
        colors = color_palette or ["red","green","blue","yellow","purple","orange"]
        created = []

        width = self.winfo_width() or 800
        for _ in range(count):
            x = random.randint(0, width)
            y = random.randint(-120, -10)
            dx = random.uniform(-2, 2)
            dy = random.uniform(3, 7)
            size = random.randint(6, 10)
            color = random.choice(colors)
            lbl = tk.Label(self.frame_container, bg=color, bd=0)
            lbl.place(x=x, y=y, width=size, height=size)
            created.append({"lbl": lbl, "x": x, "y": y, "dx": dx, "dy": dy})

        def step():
            remaining = []
            for item in created:
                item["x"] += item["dx"]; item["y"] += item["dy"]
                if item["y"] > self.winfo_height() + 50:
                    try:
                        item["lbl"].destroy()
                    except Exception:
                        pass
                    continue
                try:
                    item["lbl"].place(x=item["x"], y=item["y"])
                except Exception:
                    pass
                remaining.append(item)
            if remaining:
                self.after(30, step)
        step()
        # safety cleanup after duration (in case any remain)
        self.after(int(duration*1000)+200, lambda: [ (it["lbl"].destroy() if isinstance(it.get("lbl"), tk.Widget) else None) for it in created ])

    # ------------------- Dezente Bottom-Right Particles -------------------
    def start_bottom_right_particles(self):
        if self._br_particles_started: return
        self._br_particles_started = True
        self.br_particles = []
        width = self.winfo_width() or 1000
        height = self.winfo_height() or 750
        for _ in range(12):
            size = random.randint(8,18)
            color = random.choice(["#2a9d8f","#264653","#8ecae6","#e9c46a"])
            lbl = tk.Label(self, bg=color, bd=0)
            x = random.randint(int(width*0.6), int(width*0.95))
            y = random.randint(int(height*0.6), int(height*0.95))
            lbl.place(x=x, y=y, width=size, height=size)
            dx = random.uniform(-0.5, -0.1); dy = random.uniform(-0.5, -0.1)
            self.br_particles.append([lbl, x, y, dx, dy, size])

        def move():
            w = self.winfo_width() or 1000; h = self.winfo_height() or 750
            for p in self.br_particles:
                p[1] += p[3]; p[2] += p[4]
                if p[2] < int(h*0.5) or p[1] < int(w*0.55):
                    p[2] = random.randint(int(h*0.6), int(h*0.95))
                    p[1] = random.randint(int(w*0.6), int(w*0.95))
                try:
                    p[0].place(x=p[1], y=p[2])
                except Exception:
                    pass
            self.after(200, move)
        move()

    # ------------------- Statistik -------------------
    def update_statistik(self):
        if self.gesamt > 0:
            prozent = round((self.richtige / self.gesamt) * 100, 1)
            dauer = round(time.time() - self.startzeit) if self.startzeit else 0
            self.stat_label.configure(text=f"{self.richtige}/{self.gesamt} richtig ({prozent}%) | ⏱️ {dauer}s")
            self.streak_label.configure(text=f"Aktuelle Streak: {self.streak} | Max Streak: {self.max_streak}")

    def zeige_statistik(self):
        f = self.frames["statistik"]
        for w in f.winfo_children(): w.destroy()

        lbl = ctk.CTkLabel(f, text="📊 Statistik & Heatmap", font=ctk.CTkFont(size=22, weight="bold"))
        lbl.pack(pady=12)

        if not os.path.exists(self.pfad_statistik):
            ctk.CTkLabel(f, text="Noch keine Statistik vorhanden.").pack(pady=20)
            return

        frame_table = ctk.CTkFrame(f)
        frame_table.pack(fill="x", padx=10, pady=8)
        tree = ttk.Treeview(frame_table, columns=("Richtige","Gesamt","Prozent","Dauer","Level","Datum"), show="headings")
        for col in ("Richtige","Gesamt","Prozent","Dauer","Level","Datum"):
            tree.heading(col, text=col)
            tree.column(col, anchor="center", width=140)
        tree.pack(fill="x", expand=True)

        try:
            with open(self.pfad_statistik, encoding="utf-8") as fs:
                reader = csv.DictReader(fs)
                for row in reader:
                    tree.insert("", "end", values=(row.get("Richtige",""), row.get("Gesamt",""), row.get("Prozent",""),
                                                   row.get("Dauer (s)",""), row.get("Level",""), row.get("Datum","")))
        except Exception as e:
            messagebox.showerror("Fehler", f"Statistik konnte nicht gelesen werden:\n{e}")
            return

        # Heatmap
        frame_chart = ctk.CTkFrame(f)
        frame_chart.pack(fill="both", expand=True, padx=10, pady=10)
        daten_richtig = {}; daten_falsch = {}
        now = datetime.datetime.now()
        aktuell_monat = now.strftime("%Y-%m")
        for tag in range(1,32):
            key = f"{aktuell_monat}-{tag:02}"
            daten_richtig[tag] = self.heatmap.get(key, {}).get("richtig", 0)
            daten_falsch[tag] = self.heatmap.get(key, {}).get("falsch", 0)
        if any(daten_richtig.values()) or any(daten_falsch.values()):
            fig, ax = plt.subplots(figsize=(8,3))
            tage = list(range(1,32))
            ax.bar(tage, [daten_richtig[t] for t in tage], color="green")
            ax.bar(tage, [daten_falsch[t] for t in tage],
                   bottom=[daten_richtig[t] for t in tage], color="red")
            ax.set_title(f"Heatmap ({aktuell_monat})")
            fig.tight_layout()
            canvas = FigureCanvasTkAgg(fig, master=frame_chart); canvas.draw(); canvas.get_tk_widget().pack(fill="both", expand=True)
        else:
            ctk.CTkLabel(frame_chart, text="Noch keine Heatmap-Daten für diesen Monat.").pack(pady=20)

    # ------------------- Vokabel-Editor (Inline edit, kein neues Fenster) -------------------
    def zeige_vokabel_editor(self):
        f = self.frames["vokabeln"]
        for w in f.winfo_children(): w.destroy()

        ctk.CTkLabel(f, text="📝 Vokabel-Editor", font=ctk.CTkFont(size=22, weight="bold")).pack(pady=10)
        frame_search = ctk.CTkFrame(f); frame_search.pack(fill="x", padx=10, pady=(0,6))
        ctk.CTkLabel(frame_search, text="🔍").pack(side="left", padx=(6,4))
        entry_search = ctk.CTkEntry(frame_search, placeholder_text="Suche Indonesisch oder Deutsch...", width=420)
        entry_search.pack(side="left", padx=6)
        entry_search.bind("<KeyRelease>", lambda e: filter_tree())

        frame_table = ctk.CTkFrame(f); frame_table.pack(fill="both", expand=True, padx=10, pady=10)
        tree = ttk.Treeview(frame_table, columns=("indonesisch","deutsch"), show="headings", selectmode="browse")
        tree.heading("indonesisch", text="Indonesisch ⬍")
        tree.heading("deutsch", text="Deutsch ⬍")
        tree.column("indonesisch", width=420, anchor="w")
        tree.column("deutsch", width=420, anchor="w")
        vsb = ttk.Scrollbar(frame_table, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        tree.pack(fill="both", expand=True, side="left")

        def reload_tree(vlist):
            tree.delete(*tree.get_children())
            for v in vlist:
                tree.insert("", "end", values=(v["indonesisch"], v["deutsch"]))

        reload_tree(self.vokabeln)

        # Mausrad support
        def _on_mousewheel(event):
            if hasattr(event, "num") and event.num in (4,5):
                if event.num == 4: tree.yview_scroll(-1, "units")
                else: tree.yview_scroll(1, "units")
            else:
                tree.yview_scroll(int(-1*(event.delta/120)), "units")
            return "break"
        tree.bind("<MouseWheel>", _on_mousewheel); tree.bind("<Button-4>", _on_mousewheel); tree.bind("<Button-5>", _on_mousewheel)

        # Live search
        def filter_tree():
            q = entry_search.get().strip().lower()
            if not q:
                reload_tree(self.vokabeln); return
            gef = [v for v in self.vokabeln if q in v["indonesisch"].lower() or q in v["deutsch"].lower()]
            reload_tree(gef)

        # Sorting
        sort_state = {"indonesisch": True, "deutsch": True}
        def sort_col(col):
            asc = sort_state[col]
            self.vokabeln.sort(key=lambda v: v[col].lower(), reverse=not asc)
            sort_state[col] = not asc
            reload_tree(self.vokabeln)
            speichere_vokabeln(self.pfad_vokabeln, self.vokabeln)
        tree.heading("indonesisch", text="Indonesisch ⬍", command=lambda: sort_col("indonesisch"))
        tree.heading("deutsch", text="Deutsch ⬍", command=lambda: sort_col("deutsch"))

        # Inline editor area
        frame_input = ctk.CTkFrame(f); frame_input.pack(fill="x", padx=10, pady=(0,10))
        lbl_i = ctk.CTkLabel(frame_input, text="Indonesisch:")
        lbl_i.grid(row=0, column=0, padx=6, pady=8, sticky="w")
        entry_i = ctk.CTkEntry(frame_input, width=360)
        entry_i.grid(row=1, column=0, padx=6, pady=(0,8))
        lbl_d = ctk.CTkLabel(frame_input, text="Deutsch:")
        lbl_d.grid(row=0, column=1, padx=6, pady=8, sticky="w")
        entry_d = ctk.CTkEntry(frame_input, width=360)
        entry_d.grid(row=1, column=1, padx=6, pady=(0,8))

        # Buttons: Add, Edit Selected, Delete
        frame_btns = ctk.CTkFrame(frame_input, fg_color="transparent")
        frame_btns.grid(row=1, column=2, padx=10)

        def add_vocab():
            indo = entry_i.get().strip(); de = entry_d.get().strip()
            if not indo or not de:
                messagebox.showwarning("Fehler", "Bitte beide Felder ausfüllen.")
                return
            self.vokabeln.append({"indonesisch": indo, "deutsch": de})
            reload_tree(self.vokabeln)
            speichere_vokabeln(self.pfad_vokabeln, self.vokabeln)
            entry_i.delete(0, "end"); entry_d.delete(0, "end")

        def select_for_edit():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Hinweis","Bitte zuerst eine Vokabel wählen.")
                return
            indo, de = tree.item(sel[0], "values")
            entry_i.delete(0, "end"); entry_i.insert(0, indo)
            entry_d.delete(0, "end"); entry_d.insert(0, de)

        def save_edit():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Hinweis","Bitte zuerst eine Vokabel wählen, die bearbeitet werden soll.")
                return
            indo_neu = entry_i.get().strip(); de_neu = entry_d.get().strip()
            if not indo_neu or not de_neu:
                messagebox.showwarning("Fehler", "Bitte beide Felder ausfüllen.")
                return
            # replace in list
            idx = None
            sel_vals = tree.item(sel[0], "values")
            for i,v in enumerate(self.vokabeln):
                if v["indonesisch"] == sel_vals[0] and v["deutsch"] == sel_vals[1]:
                    idx = i; break
            if idx is not None:
                self.vokabeln[idx] = {"indonesisch": indo_neu, "deutsch": de_neu}
                reload_tree(self.vokabeln)
                speichere_vokabeln(self.pfad_vokabeln, self.vokabeln)
                entry_i.delete(0, "end"); entry_d.delete(0, "end")
                messagebox.showinfo("Gespeichert", "Vokabel aktualisiert.")
            else:
                messagebox.showerror("Fehler", "Ausgewählte Vokabel konnte nicht gefunden werden.")

        def delete_vocab():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Hinweis","Bitte zuerst eine Vokabel wählen.")
                return
            indo, de = tree.item(sel[0], "values")
            confirm = messagebox.askyesno("Löschen bestätigen", f"Möchtest du '{indo} – {de}' wirklich löschen?")
            if not confirm: return
            self.vokabeln = [v for v in self.vokabeln if not (v["indonesisch"] == indo and v["deutsch"] == de)]
            reload_tree(self.vokabeln)
            speichere_vokabeln(self.pfad_vokabeln, self.vokabeln)

        ctk.CTkButton(frame_btns, text="➕ Hinzufügen", command=add_vocab, width=120).grid(row=0, column=0, pady=4)
        ctk.CTkButton(frame_btns, text="✏️ Auswählen", command=select_for_edit, width=120).grid(row=1, column=0, pady=4)
        ctk.CTkButton(frame_btns, text="💾 Speichern", command=save_edit, width=120).grid(row=2, column=0, pady=4)
        ctk.CTkButton(frame_btns, text="🗑️ Löschen", command=delete_vocab, width=120, fg_color="#e53935").grid(row=3, column=0, pady=4)

        # double click to populate fields
        def on_double(e):
            select_for_edit()
        tree.bind("<Double-1>", on_double)

    # ------------------- Ende (Speichern Statistik & Ende-Dialog) -------------------
    def zeige_endfenster(self):
        dauer = round(time.time() - self.startzeit) if self.startzeit else 0
        if self.gesamt > 0:
            speichere_statistik(self.pfad_statistik, self.richtige, self.gesamt, dauer, self.level)
        messagebox.showinfo("Training beendet",
                            f"Du hast {self.richtige} von {self.gesamt} richtig!\nDauer: {dauer} Sekunden\nLevel: {self.level}\nMax Streak: {self.max_streak}")
        self.ergebnis_label.configure(text="Session beendet. Drücke Start für neue Runde.", text_color="gray")

# ------------------- Start -------------------
if __name__ == "__main__":
    app = VokabelTrainer()
    app.mainloop()
