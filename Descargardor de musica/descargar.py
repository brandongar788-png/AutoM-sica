import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os, shutil, re, threading, time, json, subprocess
from pathlib import Path

# ─────────────────────────── PALETA DE COLORES ───────────────────────────
BG        = "#0d0d1a"
BG2       = "#13132b"
BG3       = "#1a1a35"
CARD      = "#1e1e3f"
ACCENT    = "#7c3aed"
ACCENT2   = "#a855f7"
GREEN     = "#22c55e"
RED       = "#ef4444"
ORANGE    = "#f97316"
TEXT      = "#e2e8f0"
TEXT_DIM  = "#94a3b8"
BORDER    = "#2d2d5e"
WHITE     = "#ffffff"

GENRES = ["Rock", "Pop", "Electronic", "Reggaeton", "Hip-Hop",
          "Acoustic", "Jazz", "Classical", "Ambient", "R&B"]

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


# ─────────────────────────── WIDGETS PERSONALIZADOS ──────────────────────
class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command=None, width=180, height=40,
                 radius=12, bg_color=ACCENT, hover_color=ACCENT2,
                 text_color=WHITE, font_size=10, **kw):
        super().__init__(parent, width=width, height=height,
                         bg=parent["bg"] if "bg" in parent.keys() else BG,
                         highlightthickness=0, **kw)
        self._text = text
        self._cmd  = command
        self._btn_radius    = radius
        self._bg   = bg_color
        self._hov  = hover_color
        self._tc   = text_color
        self._fs   = font_size
        self._btn_width    = width
        self._btn_height    = height
        self._draw(bg_color)
        self.bind("<Enter>",    lambda e: self._draw(hover_color))
        self.bind("<Leave>",    lambda e: self._draw(bg_color))
        self.bind("<Button-1>", lambda e: command() if command else None)

    def _draw(self, color):
        self.delete("all")
        r, w, h = self._btn_radius, self._btn_width, self._btn_height
        self.create_arc(0,   0,   2*r, 2*r, start=90,  extent=90,  fill=color, outline=color)
        self.create_arc(w-2*r, 0, w, 2*r,   start=0,   extent=90,  fill=color, outline=color)
        self.create_arc(0, h-2*r, 2*r, h,   start=180, extent=90,  fill=color, outline=color)
        self.create_arc(w-2*r,h-2*r,w,h,   start=270, extent=90,  fill=color, outline=color)
        self.create_rectangle(r, 0, w-r, h,  fill=color, outline=color)
        self.create_rectangle(0, r, w, h-r,  fill=color, outline=color)
        self.create_text(w//2, h//2, text=self._text,
                         fill=self._tc, font=("Segoe UI", self._fs, "bold"))

    def set_text(self, t):
        self._text = t
        self._draw(self._bg)

    def set_state(self, enabled=True):
        color = self._bg if enabled else "#3a3a6e"
        self._draw(color)
        self._cmd = self._cmd if enabled else None


class StorageBar(tk.Canvas):
    def __init__(self, parent, **kw):
        super().__init__(parent, height=22, bg=BG3, highlightthickness=0, **kw)
        self._pct = 0
        self.bind("<Configure>", lambda e: self._draw())

    def set(self, used_pct):
        self._pct = max(0, min(100, used_pct))
        self._draw()

    def _draw(self):
        self.delete("all")
        w = self.winfo_width() or 300
        h = 22
        # Fondo
        self.create_rounded_rect(0, 4, w, h-4, 9, fill=BORDER, outline="")
        # Llenado
        fill_w = int((w-2) * self._pct / 100)
        color = GREEN if self._pct < 60 else (ORANGE if self._pct < 85 else RED)
        if fill_w > 18:
            self.create_rounded_rect(1, 5, fill_w, h-5, 8, fill=color, outline="")
        self.create_text(w//2, h//2, text=f"{self._pct:.1f}% usado",
                         fill=WHITE, font=("Segoe UI", 8, "bold"))

    def create_rounded_rect(self, x1, y1, x2, y2, r, **kw):
        self.create_arc(x1,y1,x1+2*r,y1+2*r, start=90,  extent=90,  **kw)
        self.create_arc(x2-2*r,y1,x2,y1+2*r, start=0,   extent=90,  **kw)
        self.create_arc(x1,y2-2*r,x1+2*r,y2, start=180, extent=90,  **kw)
        self.create_arc(x2-2*r,y2-2*r,x2,y2, start=270, extent=90,  **kw)
        self.create_rectangle(x1+r,y1,x2-r,y2, **kw)
        self.create_rectangle(x1,y1+r,x2,y2-r, **kw)


# ─────────────────────────── APP PRINCIPAL ───────────────────────────────
class MusicDownloaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🎵 Music Downloader Pro")
        self.root.geometry("900x720")
        self.root.minsize(800, 640)
        self.root.configure(bg=BG)

        self.download_path  = tk.StringVar(value=str(Path.home() / "Downloads/FreeMusic"))
        self.scan_path      = tk.StringVar(value=str(Path.home() / "Downloads/FreeMusic"))
        self.artist_var     = tk.StringVar()
        self.quantity_var   = tk.StringVar(value="5")
        self.selected_genre = tk.StringVar(value="Rock")
        self.custom_genre   = tk.StringVar()
        self.is_downloading = False
        self.existing_files: set[str] = set()

        self._build_ui()
        self._refresh_storage()
        self._scan_existing()

    # ── UI ──────────────────────────────────────────────────────────────
    def _build_ui(self):
        # Título
        hdr = tk.Frame(self.root, bg=BG2, pady=14)
        hdr.pack(fill=tk.X)
        tk.Label(hdr, text="🎵  Music Downloader Pro",
                 font=("Segoe UI", 20, "bold"), bg=BG2, fg=ACCENT2).pack()
        tk.Label(hdr, text="Descarga música gratuita · Evita duplicados · Creative Commons",
                 font=("Segoe UI", 9), bg=BG2, fg=TEXT_DIM).pack()

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill=tk.BOTH, expand=True, padx=18, pady=14)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        # ── Panel Izquierdo con scroll ──
        left_outer = tk.Frame(body, bg=CARD)
        left_outer.grid(row=0, column=0, sticky="nsew", padx=(0,10))
        left_outer.rowconfigure(0, weight=1)
        left_outer.columnconfigure(0, weight=1)

        left_canvas = tk.Canvas(left_outer, bg=CARD, highlightthickness=0)
        left_scroll = tk.Scrollbar(left_outer, orient="vertical", command=left_canvas.yview,
                                   bg=CARD, troughcolor=BG3, activebackground=ACCENT)
        left_canvas.configure(yscrollcommand=left_scroll.set)
        left_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        left_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        left = tk.Frame(left_canvas, bg=CARD, padx=16, pady=16)
        left_win = left_canvas.create_window((0, 0), window=left, anchor="nw")

        def _on_left_configure(e):
            left_canvas.configure(scrollregion=left_canvas.bbox("all"))
        def _on_canvas_resize(e):
            left_canvas.itemconfig(left_win, width=e.width)
        left.bind("<Configure>", _on_left_configure)
        left_canvas.bind("<Configure>", _on_canvas_resize)

        def _on_mousewheel(e):
            left_canvas.yview_scroll(int(-1*(e.delta/120)), "units")
        left_canvas.bind_all("<MouseWheel>", _on_mousewheel)

        self._section(left, "📁 CARPETA DE DESCARGA")
        path_row = tk.Frame(left, bg=CARD)
        path_row.pack(fill=tk.X, pady=(4,2))
        self._entry(path_row, self.download_path).pack(side=tk.LEFT, fill=tk.X, expand=True)
        RoundedButton(path_row, "📂", command=self._browse,
                      width=36, height=28, radius=8, bg_color="#2d2d5e",
                      hover_color=ACCENT).pack(side=tk.LEFT, padx=(4,0))

        # Storage
        self._section(left, "💾 ALMACENAMIENTO")
        self.storage_bar = StorageBar(left)
        self.storage_bar.pack(fill=tk.X, pady=(4,2))
        self.storage_lbl = tk.Label(left, text="Calculando...", bg=CARD,
                                    fg=TEXT_DIM, font=("Segoe UI", 8))
        self.storage_lbl.pack(anchor="w")

        # Music ya existente
        self._section(left, "🎶 ESCANEAR CARPETA / MEMORIA")
        scan_row = tk.Frame(left, bg=CARD)
        scan_row.pack(fill=tk.X, pady=(4,2))
        self._entry(scan_row, self.scan_path).pack(side=tk.LEFT, fill=tk.X, expand=True)
        RoundedButton(scan_row, "📂", command=self._browse_scan,
                      width=36, height=28, radius=8, bg_color="#2d2d5e",
                      hover_color=ACCENT).pack(side=tk.LEFT, padx=(4,0))
        self.exist_lbl = tk.Label(left, text="Sin datos", bg=CARD,
                                  fg=TEXT_DIM, font=("Segoe UI", 9), wraplength=220, justify="left")
        self.exist_lbl.pack(anchor="w", pady=(2,0))
        RoundedButton(left, "🔄 Escanear Ahora", command=self._scan_existing,
                      width=160, height=30, radius=10, bg_color="#2d2d5e",
                      hover_color=ACCENT, font_size=9).pack(pady=(6,0))

        # Género
        self._section(left, "🎼 GÉNERO")
        gf = tk.Frame(left, bg=CARD)
        gf.pack(fill=tk.X, pady=(4,0))
        for i, g in enumerate(GENRES):
            btn = tk.Label(gf, text=g, bg=BG3, fg=TEXT_DIM,
                           font=("Segoe UI", 8), padx=8, pady=4,
                           cursor="hand2", relief="flat")
            btn.grid(row=i//2, column=i%2, padx=3, pady=2, sticky="ew")
            btn.bind("<Button-1>", lambda e, g=g, b=btn: self._select_genre(g, b))
            if g == self.selected_genre.get():
                btn.config(bg=ACCENT, fg=WHITE)
            self.__dict__[f"genre_btn_{g}"] = btn
        gf.columnconfigure(0, weight=1)
        gf.columnconfigure(1, weight=1)
        # Campo género personalizado
        tk.Label(left, text="✏️ O escribe tu propio género:",
                 bg=CARD, fg=TEXT_DIM, font=("Segoe UI", 8)).pack(anchor="w", pady=(6,1))
        custom_entry = self._entry(left, self.custom_genre)
        custom_entry.pack(fill=tk.X)
        custom_entry.bind("<FocusIn>", lambda e: self._deselect_genre_chips())
        custom_entry.bind("<KeyRelease>", lambda e: self._on_custom_genre_type())

        # Artista + Cantidad
        self._section(left, "🎤 ARTISTA (opcional)")
        self._entry(left, self.artist_var, placeholder="ej: Bad Bunny").pack(fill=tk.X, pady=(4,0))

        self._section(left, "🔢 CANTIDAD")
        qty_row = tk.Frame(left, bg=CARD)
        qty_row.pack(fill=tk.X, pady=(4,0))
        for q in ["3","5","10","15","20"]:
            b = tk.Label(qty_row, text=q, bg=BG3, fg=TEXT_DIM,
                         font=("Segoe UI", 9, "bold"), padx=10, pady=3,
                         cursor="hand2")
            b.pack(side=tk.LEFT, padx=2)
            b.bind("<Button-1>", lambda e, q=q, b=b: self._select_qty(q, b))
            if q == self.quantity_var.get():
                b.config(bg=ACCENT, fg=WHITE)
            self.__dict__[f"qty_btn_{q}"] = b

        # Botón descargar
        tk.Frame(left, bg=CARD, height=12).pack()
        self.dl_btn = RoundedButton(left, "🚀  DESCARGAR AHORA",
                                    command=self._start_download,
                                    width=220, height=44, radius=14,
                                    bg_color=ACCENT, hover_color=ACCENT2,
                                    font_size=11)
        self.dl_btn.pack(pady=4)

        # ── Panel Derecho ──
        right = tk.Frame(body, bg=CARD, padx=16, pady=16)
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(3, weight=1)

        self._section(right, "📊 PROGRESO")
        self.status_lbl = tk.Label(right, text="Listo para descargar",
                                   bg=CARD, fg=TEXT_DIM, font=("Segoe UI", 9))
        self.status_lbl.pack(anchor="w", pady=(2,4))

        # Barra progreso custom
        self.prog_frame = tk.Frame(right, bg=BORDER, height=16)
        self.prog_frame.pack(fill=tk.X, pady=(0,10))
        self.prog_fill = tk.Frame(self.prog_frame, bg=ACCENT, height=16)
        self.prog_fill.place(x=0, y=0, relheight=1, relwidth=0)
        self.prog_pct = tk.Label(self.prog_frame, text="0%", bg=ACCENT,
                                 fg=WHITE, font=("Segoe UI", 7, "bold"))
        self.prog_pct.place(relx=0.5, rely=0.5, anchor="center")
        self._prog_val = 0.0

        self._section(right, "📋 LOG DE ACTIVIDAD")
        log_frame = tk.Frame(right, bg=BG3, pady=2)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(4,0))
        log_frame.rowconfigure(0, weight=1)
        log_frame.columnconfigure(0, weight=1)

        self.log_box = tk.Text(log_frame, bg=BG3, fg=TEXT, font=("Consolas", 9),
                               wrap=tk.WORD, state="disabled", insertbackground=TEXT,
                               selectbackground=ACCENT, relief="flat", padx=8, pady=8)
        self.log_box.grid(row=0, column=0, sticky="nsew")
        sb = tk.Scrollbar(log_frame, command=self.log_box.yview, bg=BG3,
                          troughcolor=BG3, activebackground=ACCENT)
        sb.grid(row=0, column=1, sticky="ns")
        self.log_box.config(yscrollcommand=sb.set)

        # Tags de color para el log
        self.log_box.tag_config("ok",  foreground=GREEN)
        self.log_box.tag_config("err", foreground=RED)
        self.log_box.tag_config("inf", foreground=ACCENT2)
        self.log_box.tag_config("dim", foreground=TEXT_DIM)

        # Stats bar abajo
        stats = tk.Frame(right, bg=BG2, pady=6)
        stats.pack(fill=tk.X, pady=(10,0))
        self.stat_found  = self._stat_pill(stats, "🔍 Encontradas", "0")
        self.stat_dl     = self._stat_pill(stats, "⬇️  Descargadas", "0")
        self.stat_skip   = self._stat_pill(stats, "⏭️  Omitidas", "0")
        self.stat_err    = self._stat_pill(stats, "❌ Errores", "0")
        self._counts = {"found":0, "dl":0, "skip":0, "err":0}

    # ── Helpers UI ──────────────────────────────────────────────────────
    def _section(self, parent, text):
        f = tk.Frame(parent, bg=BORDER, height=1)
        f.pack(fill=tk.X, pady=(10,2))
        tk.Label(parent, text=text, bg=parent["bg"], fg=ACCENT2,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")

    def _entry(self, parent, var, placeholder=""):
        e = tk.Entry(parent, textvariable=var, bg=BG3, fg=TEXT,
                     insertbackground=TEXT, relief="flat",
                     font=("Segoe UI", 9), highlightthickness=1,
                     highlightbackground=BORDER, highlightcolor=ACCENT)
        return e

    def _stat_pill(self, parent, label, val):
        f = tk.Frame(parent, bg=BG3, padx=10, pady=4)
        f.pack(side=tk.LEFT, padx=4)
        tk.Label(f, text=label, bg=BG3, fg=TEXT_DIM,
                 font=("Segoe UI", 8)).pack()
        lbl = tk.Label(f, text=val, bg=BG3, fg=WHITE,
                       font=("Segoe UI", 13, "bold"))
        lbl.pack()
        return lbl

    def _select_genre(self, genre, btn):
        for g in GENRES:
            b = self.__dict__.get(f"genre_btn_{g}")
            if b: b.config(bg=BG3, fg=TEXT_DIM)
        btn.config(bg=ACCENT, fg=WHITE)
        self.selected_genre.set(genre)
        self.custom_genre.set("")  # Limpiar campo personalizado

    def _deselect_genre_chips(self):
        for g in GENRES:
            b = self.__dict__.get(f"genre_btn_{g}")
            if b: b.config(bg=BG3, fg=TEXT_DIM)
        self.selected_genre.set("")

    def _on_custom_genre_type(self):
        val = self.custom_genre.get().strip()
        if val:
            self.selected_genre.set(val)

    def _select_qty(self, qty, btn):
        for q in ["3","5","10","15","20"]:
            b = self.__dict__.get(f"qty_btn_{q}")
            if b: b.config(bg=BG3, fg=TEXT_DIM)
        btn.config(bg=ACCENT, fg=WHITE)
        self.quantity_var.set(qty)

    def _browse(self):
        folder = filedialog.askdirectory(initialdir=self.download_path.get())
        if folder:
            self.download_path.set(folder)
            self._refresh_storage()
            self._scan_existing()

    def _browse_scan(self):
        folder = filedialog.askdirectory(initialdir=self.scan_path.get())
        if folder:
            self.scan_path.set(folder)
            self._scan_existing()

    # ── Almacenamiento ──────────────────────────────────────────────────
    def _refresh_storage(self):
        try:
            path = self.download_path.get()
            os.makedirs(path, exist_ok=True)
            total, used, free = shutil.disk_usage(path)
            pct = (used / total) * 100
            free_gb = free / (1024**3)
            total_gb = total / (1024**3)
            self.storage_bar.set(pct)
            color = GREEN if free_gb > 2 else (ORANGE if free_gb > 0.5 else RED)
            self.storage_lbl.config(
                text=f"{free_gb:.1f} GB libres de {total_gb:.1f} GB",
                fg=color)
        except Exception as e:
            self.storage_lbl.config(text=f"Error: {e}", fg=RED)

    # ── Escaneo de archivos existentes ──────────────────────────────────
    def _scan_existing(self):
        path = self.scan_path.get().strip()
        self.existing_files = set()
        self.existing_artists = {}
        if not path:
            self.exist_lbl.config(text="⚠️ Ingresa una carpeta para escanear", fg=ORANGE)
            return
        try:
            if not os.path.exists(path):
                self.exist_lbl.config(text=f"❌ Ruta no encontrada: {path}", fg=RED)
                return
            count = 0
            self.exist_lbl.config(text="🔍 Escaneando...", fg=TEXT_DIM)
            self.root.update_idletasks()
            for root_dir, dirs, files in os.walk(path):
                for f in files:
                    if f.lower().endswith((".mp3",".wav",".ogg",".flac",".m4a")):
                        norm = re.sub(r'[^a-z0-9]', '', f.lower().split('.')[0])
                        self.existing_files.add(norm)
                        count += 1
                        # Usar nombre de subcarpeta como artista
                        artist_folder = os.path.basename(root_dir)
                        self.existing_artists[artist_folder] = \
                            self.existing_artists.get(artist_folder, 0) + 1
            color = GREEN if count == 0 else ACCENT2
            if count == 0:
                summary = "✅ Carpeta vacía — todo se descargará"
            else:
                top = sorted(self.existing_artists.items(), key=lambda x: -x[1])[:4]
                artists_str = "  ".join([f"{a}({n})" for a,n in top])
                if len(self.existing_artists) > 4:
                    artists_str += f" +{len(self.existing_artists)-4} más"
                summary = f"🎵 {count} canciones · {len(self.existing_artists)} carpetas\n{artists_str}\n⚠️ No se volverán a descargar"
            self.exist_lbl.config(text=summary, fg=color)
            self._log(f"📂 Escaneado '{path}': {count} canciones en {len(self.existing_artists)} carpetas", "inf")
        except Exception as e:
            self.exist_lbl.config(text=f"Error al escanear: {e}", fg=RED)

    def _is_duplicate(self, title: str) -> bool:
        key = re.sub(r'[^a-z0-9]', '', title.lower())
        
        # 1. Búsqueda exacta
        if key[:40] in self.existing_files:
            return True
            
        # 2. Búsqueda por similitud (evitar variaciones de la misma canción)
        # Solo comprobamos si la longitud de la clave es razonable para evitar falsos positivos
        if len(key) > 10:
            for existing in self.existing_files:
                if len(existing) > 10:
                    # Si una clave contiene a la otra, probablemente es la misma canción
                    if key in existing or existing in key:
                        return True
                    # Si los primeros 15 caracteres coinciden, suele ser la misma
                    if key[:15] == existing[:15]:
                        return True
        return False

    # ── Logging ─────────────────────────────────────────────────────────
    def _log(self, msg, tag=""):
        ts = time.strftime("%H:%M:%S")
        self.log_box.config(state="normal")
        self.log_box.insert(tk.END, f"[{ts}] {msg}\n", tag)
        self.log_box.see(tk.END)
        self.log_box.config(state="disabled")
        self.root.update_idletasks()

    def _set_progress(self, val, max_val):
        pct = val / max_val if max_val else 0
        self._prog_val = pct
        self.prog_fill.place(relwidth=pct)
        self.prog_pct.config(text=f"{int(pct*100)}%")
        self.root.update_idletasks()

    def _update_stat(self, key):
        self._counts[key] += 1
        mapping = {"found": self.stat_found, "dl": self.stat_dl,
                   "skip": self.stat_skip, "err": self.stat_err}
        mapping[key].config(text=str(self._counts[key]))

    # ── Descarga con yt-dlp ────────────────────────────────────────────────
    def _start_download(self):
        if self.is_downloading:
            return
        try:
            qty = int(self.quantity_var.get())
        except:
            messagebox.showerror("Error", "Cantidad inválida"); return
        if not self.selected_genre.get():
            messagebox.showerror("Error", "Selecciona un género"); return

        self._counts = {"found":0, "dl":0, "skip":0, "err":0}
        for lbl in [self.stat_found, self.stat_dl, self.stat_skip, self.stat_err]:
            lbl.config(text="0")

        self._scan_existing()
        self.is_downloading = True
        self.dl_btn.set_text("⏳  Buscando...")
        self._set_progress(0, 1)
        threading.Thread(target=self._download_thread, args=(qty,), daemon=True).start()

    def _download_thread(self, quantity):
        genre  = self.selected_genre.get()
        artist = self.artist_var.get().strip()
        folder = self.download_path.get()
        os.makedirs(folder, exist_ok=True)

        script_dir = os.path.dirname(os.path.abspath(__file__))
        cookie_path = os.path.join(script_dir, 'cookies.txt')

        if not os.path.exists(cookie_path):
            self._log("⚠️ Advertencia: No se encontró el archivo 'cookies.txt'.", "err")
            self._log("👉 Instala la extensión 'Get cookies.txt LOCALLY' en tu navegador,", "dim")
            self._log("👉 Entra a YouTube, exporta las cookies y guárdalas como", "dim")
            self._log("👉 'cookies.txt' en esta misma carpeta.", "dim")

        query = f"{artist} {genre}".strip() if artist else f"{genre} cancion"
        query += " official audio"
        self._log(f"🎯 Buscando: '{query}'  |  Cantidad: {quantity}", "inf")
        self._log(f"📁 Destino: {folder}", "inf")

        # Buscar videos en YouTube con yt-dlp
        self._log("🔍 Buscando canciones en YouTube...", "inf")
        search_qty = quantity + 10
        try:
            import yt_dlp
            search_opts = {
                'quiet': True, 'no_warnings': True,
                'extract_flat': 'in_playlist',
                'skip_download': True,
                'cookiefile': cookie_path,
                'default_search': f'ytsearch{search_qty}',
            }
            with yt_dlp.YoutubeDL(search_opts) as ydl:
                result = ydl.extract_info(query, download=False)
            entries = result.get('entries', []) if result else []
            # Filtrar entradas vacías
            entries = [e for e in entries if e and e.get('id')]
        except Exception as e:
            self._log(f"❌ Error buscando: {e}", "err")
            self._finish(); return

        if not entries:
            self._log("❌ No se encontraron resultados. Intenta otra búsqueda.", "err")
            self._finish(); return

        self._counts["found"] = len(entries)
        self.stat_found.config(text=str(len(entries)))
        self._log(f"✅ {len(entries)} resultados encontrados", "ok")

        downloaded = 0
        for entry in entries:
            if downloaded >= quantity:
                break
            title = entry.get('title', 'Sin título')
            url   = entry.get('url') or entry.get('id', '')
            if not url:
                continue
            if not url.startswith('http'):
                url = f"https://www.youtube.com/watch?v={url}"

            duration = entry.get('duration')
            if duration and duration > 330:  # > 5.5 minutos
                self._log(f"⏭️  Saltando mix (>5m): {title[:40]}", "dim")
                self._update_stat("skip")
                continue

            self.status_lbl.config(text=f"Procesando: {title[:45]}...")

            if self._is_duplicate(title):
                self._log(f"⏭️  Ya existe: {title[:50]}", "dim")
                self._update_stat("skip")
                continue

            ok = self._download_with_ytdlp(url, title, folder)
            if ok:
                downloaded += 1
                self._update_stat("dl")
                norm = re.sub(r'[^a-z0-9]', '', title.lower())
                self.existing_files.add(norm)
            else:
                self._update_stat("err")
            self._set_progress(downloaded, quantity)

        self._log(f"🎉 ¡COMPLETADO! {downloaded} canciones en {folder}", "ok")
        self._finish()

    def _download_with_ytdlp(self, url, title, folder):
        self._log(f"⬇️  {title[:55]}", "inf")
        try:
            import yt_dlp
            script_dir = os.path.dirname(os.path.abspath(__file__))
            cookie_path = os.path.join(script_dir, 'cookies.txt')
            outtmpl = os.path.join(folder, '%(title)s.%(ext)s')
            opts = {
                'format': '140/m4a/bestaudio[ext=m4a]',
                'outtmpl': outtmpl,
                'quiet': True, 'no_warnings': True,
                'noplaylist': True,
                'socket_timeout': 30,
                'cookiefile': cookie_path,
                'restrictfilenames': True,
            }
            # Si tiene FFmpeg, convertir a mp3
            try:
                subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
                opts['postprocessors'] = [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }]
            except:
                pass  # Sin FFmpeg, descargar audio directo (m4a/webm)

            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            self._log(f"   ✅ Descargado: {title[:50]}", "ok")
            return True
        except Exception as e:
            self._log(f"   ❌ {str(e)[:60]}", "err")
            return False

    def _finish(self):
        self.is_downloading = False
        self.dl_btn.set_text("🚀  DESCARGAR AHORA")
        self.status_lbl.config(text="✅ Listo")
        self._refresh_storage()
        self._scan_existing()


# ─────────────────────────── MAIN ────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    root.configure(bg=BG)
    try:
        root.iconbitmap(default="")
    except:
        pass
    app = MusicDownloaderApp(root)
    root.mainloop()