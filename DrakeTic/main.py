import tkinter as tk
from tkinter import ttk, messagebox, font
import random
import os
import json
import time
import math

# Import modul-modul terpisah
from exceptions.custom_exceptions import ValidationException, SeatNotAvailableException, InsufficientSaldoException
from models.user import User
from models.film import Film
from models.jadwal import JadwalTayang
from models.pesanan import Pesanan, PesananIndividu, PesananGrup
from services.recommendation import RecommendationEngine

# ============================================================
#  PALET WARNA — Dark Cinema Premium Theme
# ============================================================
C = {
    "bg":        "#0D0F1A",   # background utama (sangat gelap)
    "panel":     "#13162B",   # panel/card
    "surface":   "#1C2040",   # surface sedikit lebih terang
    "border":    "#2A2F52",   # garis tepi
    "accent":    "#E8B84B",   # emas sinema
    "accent2":   "#6C63FF",   # ungu neon
    "green":     "#2ECC71",
    "red":       "#E74C3C",
    "orange":    "#F39C12",
    "text":      "#EAE8FF",   # teks utama
    "subtext":   "#7A7FA8",   # teks sekunder
    "hover":     "#252A50",
    "selected":  "#2C3060",
    "seat_free": "#2ECC71",
    "seat_taken":"#E74C3C",
    "seat_grp":  "#E8B84B",
    "seat_me":   "#6C63FF",
    "entry_bg":  "#1A1E38",
    "btn_accent":"#E8B84B",
    "btn_text":  "#0D0F1A",
}

GENRE_COLORS = {
    "Action":  "#E74C3C",
    "Sci-Fi":  "#6C63FF",
    "Romance": "#E91E8C",
    "Horror":  "#FF6B35",
}

def genre_color(genre):
    for k, v in GENRE_COLORS.items():
        if k.lower() in genre.lower():
            return v
    return C["accent2"]

# ============================================================
#  WIDGET HELPERS
# ============================================================
def flat_btn(parent, text, command=None, bg=None, fg=None,
             font_size=10, bold=True, pad_x=18, pad_y=8,
             cursor="hand2", radius=None, width=None):
    """Tombol datar bergaya modern."""
    bg  = bg  or C["accent"]
    fg  = fg  or C["btn_text"]
    fnt = ("Segoe UI", font_size, "bold" if bold else "normal")
    kw  = dict(text=text, command=command, bg=bg, fg=fg,
               font=fnt, relief="flat", bd=0,
               padx=pad_x, pady=pad_y, cursor=cursor,
               activebackground=C["surface"],
               activeforeground=C["text"])
    if width:
        kw["width"] = width
    btn = tk.Button(parent, **kw)

    def on_enter(e):
        btn.config(bg=C["hover"], fg=C["text"])
    def on_leave(e):
        btn.config(bg=bg, fg=fg)

    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    return btn

def lbl(parent, text="", fg=None, size=10, bold=False,
        bg=None, anchor="w", wraplength=0):
    """Label standar bertemakan gelap."""
    fnt = ("Segoe UI", size, "bold" if bold else "normal")
    kw  = dict(text=text, fg=fg or C["text"], font=fnt,
               bg=bg or C["panel"], anchor=anchor)
    if wraplength:
        kw["wraplength"] = wraplength
    return tk.Label(parent, **kw)

def sep(parent, bg=None):
    """Garis pemisah horizontal."""
    return tk.Frame(parent, bg=bg or C["border"], height=1)

def card(parent, bg=None, pad=10):
    """Frame bergaya kartu dengan latar gelap."""
    f = tk.Frame(parent, bg=bg or C["panel"],
                 highlightbackground=C["border"],
                 highlightthickness=1)
    return f

def styled_entry(parent, width=22, show=None):
    """Entry modern dengan border dan background gelap."""
    kw = dict(bg=C["entry_bg"], fg=C["text"],
              insertbackground=C["accent"],
              relief="flat", bd=0, font=("Segoe UI", 10),
              width=width,
              highlightbackground=C["border"],
              highlightthickness=1,
              highlightcolor=C["accent"])
    if show:
        kw["show"] = show
    e = tk.Entry(parent, **kw)
    return e

def styled_combo(parent, values=None, width=20):
    """Combobox dikustom dengan style."""
    cb = ttk.Combobox(parent, values=values or [], width=width, state="readonly")
    return cb

# ============================================================
#  APLIKASI UTAMA
# ============================================================
class DrakeTicApp:
    def __init__(self, root):
        self.root = root
        self.root.title("DrakeTic — Cinema Smart Booking")
        self.root.geometry("1100x700")
        self.root.resizable(True, True)
        self.root.configure(bg=C["bg"])
        self.root.minsize(900, 600)

        # ── ttk style global ──
        self._apply_ttk_style()

        # ── Storage ──
        self.storage_dir = "storage"
        self.file_path   = os.path.join(self.storage_dir, "films.json")
        if not os.path.exists(self.storage_dir):
            os.makedirs(self.storage_dir)

        # ── Data ──
        self.db_film = []
        self.load_films_from_storage()

        self.db_user = [
            User("USR01", "Daffa",   150000.0, ["Action", "Sci-Fi"]),
            User("USR02", "Ebigeil", 45000.0,  ["Sci-Fi", "Romance"]),
            User("USR03", "Arbia",   200000.0, ["Action", "Horror"]),
        ]

        film_aktif = self.db_film[1] if len(self.db_film) > 1 else self.db_film[0]
        self.jadwal_aktif        = JadwalTayang("JDW01", "19:00 WIB", film_aktif)
        self.engine              = RecommendationEngine(self.db_film)
        self.pesanan_grup_aktif  = None
        self._current_page       = None
        self._seat_buttons       = {}

        # ── Layout ──
        self._build_layout()
        self._show_page("crud")

    # ─────────────────────────────────────────────────────────
    #  TTK STYLE
    # ─────────────────────────────────────────────────────────
    def _apply_ttk_style(self):
        s = ttk.Style()
        s.theme_use("clam")

        s.configure(".",
                    background=C["panel"],
                    foreground=C["text"],
                    fieldbackground=C["entry_bg"],
                    troughcolor=C["surface"],
                    bordercolor=C["border"],
                    darkcolor=C["bg"],
                    lightcolor=C["surface"],
                    selectbackground=C["accent2"],
                    selectforeground=C["text"],
                    font=("Segoe UI", 10))

        s.configure("Treeview",
                    background=C["surface"],
                    fieldbackground=C["surface"],
                    foreground=C["text"],
                    rowheight=32,
                    borderwidth=0)
        s.configure("Treeview.Heading",
                    background=C["bg"],
                    foreground=C["accent"],
                    font=("Segoe UI", 10, "bold"),
                    relief="flat")
        s.map("Treeview",
              background=[("selected", C["selected"])],
              foreground=[("selected", C["text"])])

        s.configure("TCombobox",
                    fieldbackground=C["entry_bg"],
                    background=C["surface"],
                    foreground=C["text"],
                    arrowcolor=C["accent"],
                    selectbackground=C["accent2"],
                    selectforeground=C["text"])
        s.map("TCombobox",
              fieldbackground=[("readonly", C["entry_bg"])],
              selectbackground=[("readonly", C["accent2"])],
              selectforeground=[("readonly", C["text"])])

        s.configure("TScrollbar",
                    background=C["surface"],
                    troughcolor=C["bg"],
                    arrowcolor=C["subtext"],
                    bordercolor=C["bg"])

    # ─────────────────────────────────────────────────────────
    #  LAYOUT SKELETON
    # ─────────────────────────────────────────────────────────
    def _build_layout(self):
        # === SIDEBAR ===
        self.sidebar = tk.Frame(self.root, bg=C["panel"], width=200)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Logo
        logo_f = tk.Frame(self.sidebar, bg=C["panel"])
        logo_f.pack(fill="x", pady=(20, 10), padx=12)
        tk.Label(logo_f, text="🎬", font=("Segoe UI", 26),
                 bg=C["panel"], fg=C["accent"]).pack(side="left")
        tk.Label(logo_f, text="DrakeTic", font=("Segoe UI", 16, "bold"),
                 bg=C["panel"], fg=C["accent"]).pack(side="left", padx=6)

        sep(self.sidebar, C["border"]).pack(fill="x", padx=12, pady=4)

        # Nav items
        self._nav_btns = {}
        nav_items = [
            ("crud",        "🎞  Manajemen Film"),
            ("booking",     "🎟  Pemesanan Tiket"),
            ("matchmaking", "⚡  Social Matchmaking"),
        ]
        nav_frame = tk.Frame(self.sidebar, bg=C["panel"])
        nav_frame.pack(fill="x", pady=10)

        for key, label in nav_items:
            btn = tk.Button(
                nav_frame, text=label, anchor="w",
                font=("Segoe UI", 10), bg=C["panel"],
                fg=C["subtext"], relief="flat", bd=0,
                padx=18, pady=12, cursor="hand2",
                activebackground=C["hover"],
                activeforeground=C["text"],
                command=lambda k=key: self._show_page(k)
            )
            btn.pack(fill="x")
            self._nav_btns[key] = btn

        # Saldo panel di bawah sidebar
        sep(self.sidebar, C["border"]).pack(fill="x", padx=12, pady=4)
        self.saldo_frame = tk.Frame(self.sidebar, bg=C["panel"])
        self.saldo_frame.pack(fill="x", padx=12, pady=10, side="bottom")
        lbl(self.saldo_frame, "DOMPET PENGGUNA", C["subtext"], 8, True,
            C["panel"]).pack(anchor="w", pady=(0, 6))
        self.saldo_labels = {}
        for u in self.db_user:
            row = tk.Frame(self.saldo_frame, bg=C["panel"])
            row.pack(fill="x", pady=2)
            tk.Label(row, text="●", font=("Segoe UI", 8),
                     bg=C["panel"], fg=C["accent"]).pack(side="left")
            tk.Label(row, text=u.nama, font=("Segoe UI", 9, "bold"),
                     bg=C["panel"], fg=C["text"]).pack(side="left", padx=4)
            sl = tk.Label(row, text=Pesanan.format_rupiah(u.saldo),
                          font=("Segoe UI", 9),
                          bg=C["panel"], fg=C["green"])
            sl.pack(side="right")
            self.saldo_labels[u.nama] = sl

        # === MAIN CONTENT ===
        self.content = tk.Frame(self.root, bg=C["bg"])
        self.content.pack(side="left", fill="both", expand=True)

        # Header strip
        self.header = tk.Frame(self.content, bg=C["panel"], height=52)
        self.header.pack(fill="x")
        self.header.pack_propagate(False)
        self.header_title = tk.Label(
            self.header, text="", font=("Segoe UI", 14, "bold"),
            bg=C["panel"], fg=C["text"], padx=20)
        self.header_title.pack(side="left", fill="y")
        self.header_sub = tk.Label(
            self.header, text="", font=("Segoe UI", 9),
            bg=C["panel"], fg=C["subtext"], padx=4)
        self.header_sub.pack(side="left", fill="y")

        # Page container
        self.page_container = tk.Frame(self.content, bg=C["bg"])
        self.page_container.pack(fill="both", expand=True)

        # Pre-build pages
        self._pages = {}
        self._build_crud_page()
        self._build_booking_page()
        self._build_matchmaking_page()

    # ─────────────────────────────────────────────────────────
    #  PAGE SWITCHING
    # ─────────────────────────────────────────────────────────
    def _show_page(self, key):
        if self._current_page == key:
            return
        self._current_page = key

        # Highlight nav
        titles = {
            "crud":        ("Manajemen Film",      "CRUD Admin — tambah, edit, hapus film"),
            "booking":     ("Pemesanan Tiket",      "Booking kursi & patungan grup"),
            "matchmaking": ("Social Matchmaking",   "Rekomendasi & kecocokan preferensi"),
        }
        for k, btn in self._nav_btns.items():
            if k == key:
                btn.config(bg=C["selected"], fg=C["accent"],
                           font=("Segoe UI", 10, "bold"))
            else:
                btn.config(bg=C["panel"], fg=C["subtext"],
                           font=("Segoe UI", 10))

        t, s = titles.get(key, ("", ""))
        self.header_title.config(text=t)
        self.header_sub.config(text=s)

        for k, page in self._pages.items():
            page.pack_forget()
        self._pages[key].pack(fill="both", expand=True)

        # Refresh dinamis
        if key == "crud":
            self.refresh_tree_film()
        elif key == "booking":
            self._refresh_seat_map()
            self.update_saldo_display()

    # ─────────────────────────────────────────────────────────
    #  PERSISTENSI
    # ─────────────────────────────────────────────────────────
    def load_films_from_storage(self):
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.db_film = [Film(d["id"], d["judul"], d["genre"], d["rating"])
                                    for d in data]
                return
            except Exception as e:
                print(f"Error load: {e}")
        self.load_default_films()
        self.save_films_to_storage()

    def load_default_films(self):
        self.db_film = [
            Film("FLM01", "The Batman",     "Action",  8.5),
            Film("FLM02", "Interstellar",   "Sci-Fi",  8.9),
            Film("FLM03", "La La Land",     "Romance", 8.2),
            Film("FLM04", "The Conjuring",  "Horror",  7.5),
        ]

    def save_films_to_storage(self):
        try:
            data = [{"id": f.idFilm, "judul": f.judul,
                     "genre": f.genre, "rating": f.rating}
                    for f in self.db_film]
            with open(self.file_path, "w", encoding="utf-8") as fp:
                json.dump(data, fp, indent=4)
        except Exception as e:
            messagebox.showerror("Error Storage", str(e))

    # ─────────────────────────────────────────────────────────
    #  HALAMAN CRUD
    # ─────────────────────────────────────────────────────────
    def _build_crud_page(self):
        page = tk.Frame(self.page_container, bg=C["bg"])
        self._pages["crud"] = page

        # ── Dua kolom ──
        left  = tk.Frame(page, bg=C["bg"])
        right = tk.Frame(page, bg=C["bg"])
        left.pack(side="left", fill="both", expand=True, padx=(16,8), pady=16)
        right.pack(side="left", fill="y", padx=(0,16), pady=16)

        # ─ Tabel film ─
        lbl(left, "DAFTAR FILM TERDAFTAR", C["subtext"], 8, True,
            C["bg"]).pack(anchor="w", pady=(0,8))

        tree_frame = card(left, C["panel"])
        tree_frame.pack(fill="both", expand=True)

        cols = ("ID", "Judul", "Genre", "Rating")
        self.tree_film = ttk.Treeview(tree_frame, columns=cols,
                                       show="headings", selectmode="browse")
        widths = {"ID": 70, "Judul": 180, "Genre": 100, "Rating": 70}
        for c in cols:
            self.tree_film.heading(c, text=c)
            self.tree_film.column(c, width=widths[c], anchor="center")

        vsb = ttk.Scrollbar(tree_frame, orient="vertical",
                            command=self.tree_film.yview)
        self.tree_film.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.tree_film.pack(fill="both", expand=True, padx=2, pady=2)
        self.tree_film.bind("<ButtonRelease-1>", self.on_tree_select)
        self.refresh_tree_film()

        # ─ Panel form kanan ─
        form_card = card(right, C["panel"])
        form_card.pack(fill="both", expand=True)
        form_card.config(width=280)

        lbl(form_card, "📋  FORMULIR DATA FILM", C["accent"], 10, True,
            C["panel"]).pack(anchor="w", padx=14, pady=(14,4))
        sep(form_card).pack(fill="x", padx=14, pady=6)

        fields = [
            ("ID Film",  "ent_id"),
            ("Judul",    "ent_judul"),
            ("Genre",    "ent_genre"),
            ("Rating",   "ent_rating"),
        ]
        for label_text, attr in fields:
            row = tk.Frame(form_card, bg=C["panel"])
            row.pack(fill="x", padx=14, pady=5)
            tk.Label(row, text=label_text,
                     font=("Segoe UI", 9, "bold"),
                     bg=C["panel"], fg=C["subtext"],
                     width=8, anchor="w").pack(side="left")
            entry = styled_entry(row, width=18)
            entry.pack(side="left", padx=(4, 0), ipady=6)
            setattr(self, attr, entry)

        sep(form_card).pack(fill="x", padx=14, pady=10)

        btn_cfg = [
            ("➕  Tambah",   self.crud_create,  C["green"],  C["bg"]),
            ("✏️  Perbarui", self.crud_update,  C["accent2"], C["text"]),
            ("🗑  Hapus",    self.crud_delete,  C["red"],    C["text"]),
            ("↺  Bersihkan",self.clear_crud_entries, C["surface"], C["subtext"]),
        ]
        for txt, cmd, bg_, fg_ in btn_cfg:
            b = flat_btn(form_card, txt, cmd, bg=bg_, fg=fg_,
                         font_size=9, pad_x=14, pad_y=8)
            b.pack(fill="x", padx=14, pady=3)

        # Preview kartu film
        sep(form_card).pack(fill="x", padx=14, pady=6)
        lbl(form_card, "PREVIEW KARTU FILM", C["subtext"], 8, True,
            C["panel"]).pack(anchor="w", padx=14, pady=(0,4))
        self.preview_card_frame = tk.Frame(form_card, bg=C["panel"])
        self.preview_card_frame.pack(fill="x", padx=14, pady=4)
        self._draw_film_preview(None)

    def _draw_film_preview(self, film_obj):
        for w in self.preview_card_frame.winfo_children():
            w.destroy()
        if film_obj is None:
            tk.Label(self.preview_card_frame, text="Pilih film dari tabel...",
                     font=("Segoe UI", 9, "italic"),
                     bg=C["panel"], fg=C["subtext"]).pack()
            return
        gc = genre_color(film_obj.genre)
        card_inner = tk.Frame(self.preview_card_frame, bg=C["surface"],
                              highlightbackground=gc, highlightthickness=2)
        card_inner.pack(fill="x", pady=2)
        # Color strip
        tk.Frame(card_inner, bg=gc, height=4).pack(fill="x")
        body = tk.Frame(card_inner, bg=C["surface"])
        body.pack(fill="x", padx=10, pady=8)
        tk.Label(body, text=film_obj.judul,
                 font=("Segoe UI", 11, "bold"),
                 bg=C["surface"], fg=C["text"]).pack(anchor="w")
        row = tk.Frame(body, bg=C["surface"])
        row.pack(anchor="w", pady=4)
        tk.Label(row, text=film_obj.genre,
                 font=("Segoe UI", 8, "bold"),
                 bg=gc, fg="white",
                 padx=6, pady=2).pack(side="left")
        tk.Label(row, text=f"  ⭐ {film_obj.rating}/10",
                 font=("Segoe UI", 9),
                 bg=C["surface"], fg=C["accent"]).pack(side="left", padx=8)

    def refresh_tree_film(self):
        for row in self.tree_film.get_children():
            self.tree_film.delete(row)
        for i, f in enumerate(self.db_film):
            tag = "even" if i % 2 == 0 else "odd"
            self.tree_film.insert("", "end",
                                   values=(f.idFilm, f.judul, f.genre, f.rating),
                                   tags=(tag,))
        self.tree_film.tag_configure("even", background=C["surface"])
        self.tree_film.tag_configure("odd",  background=C["panel"])

    def on_tree_select(self, event):
        selected = self.tree_film.focus()
        if not selected:
            return
        values = self.tree_film.item(selected, "values")
        self.clear_crud_entries()
        self.ent_id.insert(0, values[0])
        self.ent_id.config(state="disabled")
        self.ent_judul.insert(0, values[1])
        self.ent_genre.insert(0, values[2])
        self.ent_rating.insert(0, values[3])
        # Preview
        film_obj = next((f for f in self.db_film if f.idFilm == values[0]), None)
        self._draw_film_preview(film_obj)

    def crud_create(self):
        try:
            id_f = self.ent_id.get().strip()
            jdl  = self.ent_judul.get().strip()
            gnr  = self.ent_genre.get().strip()
            rtg_s= self.ent_rating.get().strip()
            if not all([id_f, jdl, gnr, rtg_s]):
                raise ValidationException("Semua form wajib diisi!")
            try:
                rtg = float(rtg_s)
            except ValueError:
                raise ValidationException("Rating harus berupa angka desimal!")
            if any(f.idFilm == id_f for f in self.db_film):
                raise ValidationException(f"ID '{id_f}' sudah terdaftar!")
            self.db_film.append(Film(id_f, jdl, gnr, rtg))
            self.save_films_to_storage()
            self.refresh_tree_film()
            self.clear_crud_entries()
            self._show_toast(f"✅ Film '{jdl}' berhasil ditambahkan!")
        except ValidationException as e:
            messagebox.showerror("Validasi Gagal", str(e))

    def crud_update(self):
        try:
            id_f = self.ent_id.get().strip()
            if not id_f:
                raise ValidationException("Pilih film dari tabel!")
            for f in self.db_film:
                if f.idFilm == id_f:
                    f.judul  = self.ent_judul.get().strip()
                    f.genre  = self.ent_genre.get().strip()
                    f.rating = float(self.ent_rating.get().strip())
                    break
            self.save_films_to_storage()
            self.refresh_tree_film()
            self.clear_crud_entries()
            self._show_toast("✅ Data film berhasil diperbarui!")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def crud_delete(self):
        id_f = self.ent_id.get().strip()
        if not id_f:
            return
        film_name = next((f.judul for f in self.db_film if f.idFilm == id_f), id_f)
        confirm = messagebox.askyesno("Konfirmasi Hapus",
                                      f"Hapus film '{film_name}'?\nTindakan ini tidak bisa dibatalkan.")
        if not confirm:
            return
        self.db_film = [f for f in self.db_film if f.idFilm != id_f]
        self.save_films_to_storage()
        self.refresh_tree_film()
        self.clear_crud_entries()
        self._show_toast(f"🗑 Film '{film_name}' dihapus dari sistem.")

    def clear_crud_entries(self):
        self.ent_id.config(state="normal")
        for e in [self.ent_id, self.ent_judul, self.ent_genre, self.ent_rating]:
            e.delete(0, tk.END)
        self._draw_film_preview(None)

    # ─────────────────────────────────────────────────────────
    #  HALAMAN BOOKING
    # ─────────────────────────────────────────────────────────
    def _build_booking_page(self):
        page = tk.Frame(self.page_container, bg=C["bg"])
        self._pages["booking"] = page

        # ── Kolom kiri: seat map + info ──
        left = tk.Frame(page, bg=C["bg"])
        left.pack(side="left", fill="both", expand=True, padx=(16,8), pady=16)

        # Film info strip
        info_card = card(left, C["panel"])
        info_card.pack(fill="x", pady=(0,12))
        info_inner = tk.Frame(info_card, bg=C["panel"])
        info_inner.pack(fill="x", padx=14, pady=10)

        self.lbl_booking_film = tk.Label(
            info_inner,
            text=f"🎬  {self.jadwal_aktif.film.judul}",
            font=("Segoe UI", 13, "bold"),
            bg=C["panel"], fg=C["accent"])
        self.lbl_booking_film.pack(anchor="w")

        meta_row = tk.Frame(info_inner, bg=C["panel"])
        meta_row.pack(anchor="w", pady=4)
        self.lbl_booking_meta = tk.Label(
            meta_row,
            text=f"Genre: {self.jadwal_aktif.film.genre}  |  "
                 f"Rating ⭐ {self.jadwal_aktif.film.rating}  |  "
                 f"Jam: {self.jadwal_aktif._waktuTayang}",
            font=("Segoe UI", 9),
            bg=C["panel"], fg=C["subtext"])
        self.lbl_booking_meta.pack(side="left")

        # Seat map
        seat_card = card(left, C["panel"])
        seat_card.pack(fill="both", expand=True)

        lbl(seat_card, "🪑  PETA KURSI", C["accent"], 10, True,
            C["panel"]).pack(anchor="w", padx=14, pady=(12,6))

        # Legenda
        legend = tk.Frame(seat_card, bg=C["panel"])
        legend.pack(anchor="w", padx=14, pady=(0,8))
        for color, label in [
            (C["seat_free"],  "Tersedia"),
            (C["seat_taken"], "Terisi"),
            (C["seat_grp"],   "Grup"),
            (C["seat_me"],    "Dipilih"),
        ]:
            dot = tk.Frame(legend, bg=color, width=14, height=14)
            dot.pack(side="left")
            tk.Label(legend, text=f" {label}  ",
                     font=("Segoe UI", 8),
                     bg=C["panel"], fg=C["subtext"]).pack(side="left")

        # Screen label
        screen = tk.Frame(seat_card, bg=C["accent"], height=4)
        screen.pack(fill="x", padx=40, pady=(0,4))
        tk.Label(seat_card, text="— LAYAR —",
                 font=("Segoe UI", 8), bg=C["panel"],
                 fg=C["subtext"]).pack()

        self.seat_map_frame = tk.Frame(seat_card, bg=C["panel"])
        self.seat_map_frame.pack(pady=10)
        self._refresh_seat_map()

        # ── Kolom kanan: kontrol ──
        right = tk.Frame(page, bg=C["bg"])
        right.pack(side="left", fill="y", padx=(0,16), pady=16)

        # Panel pilihan
        ctrl_card = card(right, C["panel"])
        ctrl_card.pack(fill="x")
        ctrl_card.config(width=280)

        lbl(ctrl_card, "🎟  BELI TIKET", C["accent"], 10, True,
            C["panel"]).pack(anchor="w", padx=14, pady=(14,4))
        sep(ctrl_card).pack(fill="x", padx=14, pady=6)

        # User selector
        tk.Label(ctrl_card, text="Pengguna",
                 font=("Segoe UI", 9, "bold"),
                 bg=C["panel"], fg=C["subtext"]).pack(anchor="w", padx=14, pady=(4,2))
        self.cb_users = styled_combo(ctrl_card,
                                     values=[u.nama for u in self.db_user], width=24)
        self.cb_users.pack(anchor="w", padx=14, pady=(0,8))
        self.cb_users.current(0)
        self.cb_users.bind("<<ComboboxSelected>>", self._on_user_change)

        # User saldo mini
        self.lbl_user_mini = tk.Label(ctrl_card, text="",
                                       font=("Segoe UI", 9),
                                       bg=C["panel"], fg=C["green"])
        self.lbl_user_mini.pack(anchor="w", padx=14, pady=(0,8))
        self._update_user_mini()

        # Kursi selector
        tk.Label(ctrl_card, text="Kursi",
                 font=("Segoe UI", 9, "bold"),
                 bg=C["panel"], fg=C["subtext"]).pack(anchor="w", padx=14, pady=(4,2))
        self.cb_kursi = styled_combo(ctrl_card,
                                     values=self.jadwal_aktif.tampilkanKursiKosong(),
                                     width=24)
        self.cb_kursi.pack(anchor="w", padx=14, pady=(0,12))
        if self.jadwal_aktif.tampilkanKursiKosong():
            self.cb_kursi.current(0)
        self.cb_kursi.bind("<<ComboboxSelected>>", self._on_seat_combo_change)

        sep(ctrl_card).pack(fill="x", padx=14, pady=6)

        flat_btn(ctrl_card, "🎟  Pesan Tiket Individu",
                 self.order_individu,
                 bg=C["accent"], fg=C["btn_text"],
                 font_size=10, pad_y=10).pack(fill="x", padx=14, pady=4)

        flat_btn(ctrl_card, "👥  Buka Room Group Booking",
                 self.init_group_booking,
                 bg=C["accent2"], fg="white",
                 font_size=10, pad_y=10).pack(fill="x", padx=14, pady=4)

        # Group monitor
        sep(ctrl_card).pack(fill="x", padx=14, pady=8)
        lbl(ctrl_card, "👥  MONITOR GRUP", C["subtext"], 8, True,
            C["panel"]).pack(anchor="w", padx=14, pady=(0,6))

        self.group_monitor = tk.Frame(ctrl_card, bg=C["panel"])
        self.group_monitor.pack(fill="x", padx=14)

        self.lbl_room_id = tk.Label(self.group_monitor, text="Belum ada sesi grup aktif.",
                                     font=("Segoe UI", 9, "italic"),
                                     bg=C["panel"], fg=C["subtext"],
                                     wraplength=240, justify="left")
        self.lbl_room_id.pack(anchor="w")

        self.member_rows_frame = tk.Frame(ctrl_card, bg=C["panel"])
        self.member_rows_frame.pack(fill="x", padx=14, pady=4)

        self.btn_pay_split = flat_btn(
            ctrl_card, "💳  Simulasi Bayar Patungan",
            self.simulasi_bayar_grup,
            bg=C["orange"], fg=C["bg"],
            font_size=10, pad_y=10)
        self.btn_pay_split.pack(fill="x", padx=14, pady=4)
        self.btn_pay_split.config(state="disabled")

    def _on_user_change(self, event=None):
        self._update_user_mini()

    def _update_user_mini(self):
        idx = self.cb_users.current()
        if idx < 0:
            return
        u = self.db_user[idx]
        self.lbl_user_mini.config(
            text=f"Saldo: {Pesanan.format_rupiah(u.saldo)}")

    def _on_seat_combo_change(self, event=None):
        self._refresh_seat_map()

    def _refresh_seat_map(self):
        selected_seat = self.cb_kursi.get() if hasattr(self, "cb_kursi") else None

        for w in self.seat_map_frame.winfo_children():
            w.destroy()
        self._seat_buttons = {}

        rows_label = ["A", "B", "C"]
        cols_num   = list(range(1, 6))

        # Kursi yang ada di grup aktif
        grup_seats = set()
        if self.pesanan_grup_aktif:
            for kursi in self.pesanan_grup_aktif.listAnggota.values():
                grup_seats.add(kursi.nomorKursi)

        for baris in rows_label:
            row_f = tk.Frame(self.seat_map_frame, bg=C["panel"])
            row_f.pack(pady=4)
            tk.Label(row_f, text=baris,
                     font=("Segoe UI", 9, "bold"),
                     bg=C["panel"], fg=C["subtext"], width=2).pack(side="left", padx=4)
            for col in cols_num:
                seat_id = f"{baris}{col}"
                kursi_obj = next(
                    (k for k in self.jadwal_aktif._daftarKursi
                     if k.nomorKursi == seat_id), None)
                if kursi_obj is None:
                    continue

                if not kursi_obj.isAvailable:
                    bg_ = C["seat_taken"]
                    fg_ = "white"
                    cursor_ = "arrow"
                    cmd_ = None
                elif seat_id in grup_seats:
                    bg_ = C["seat_grp"]
                    fg_ = C["bg"]
                    cursor_ = "arrow"
                    cmd_ = None
                elif seat_id == selected_seat:
                    bg_ = C["seat_me"]
                    fg_ = "white"
                    cursor_ = "hand2"
                    cmd_ = lambda s=seat_id: self._select_seat(s)
                else:
                    bg_ = C["seat_free"]
                    fg_ = C["bg"]
                    cursor_ = "hand2"
                    cmd_ = lambda s=seat_id: self._select_seat(s)

                b = tk.Button(row_f, text=seat_id,
                              font=("Segoe UI", 8, "bold"),
                              bg=bg_, fg=fg_,
                              relief="flat", bd=0,
                              width=4, height=2,
                              cursor=cursor_,
                              command=cmd_,
                              activebackground=C["hover"],
                              activeforeground=C["text"])
                b.pack(side="left", padx=3)
                self._seat_buttons[seat_id] = b

    def _select_seat(self, seat_id):
        """Klik kursi dari peta → sinkronkan ke combobox."""
        kosong = self.jadwal_aktif.tampilkanKursiKosong()
        if seat_id in kosong:
            self.cb_kursi.config(values=kosong)
            self.cb_kursi.set(seat_id)
            self._refresh_seat_map()

    def update_saldo_display(self):
        for u in self.db_user:
            if u.nama in self.saldo_labels:
                self.saldo_labels[u.nama].config(
                    text=Pesanan.format_rupiah(u.saldo))
        self._update_user_mini()

    def order_individu(self):
        try:
            user_obj  = self.db_user[self.cb_users.current()]
            no_kursi  = self.cb_kursi.get()
            if not no_kursi:
                raise ValidationException("Pilih kursi terlebih dahulu!")

            kursi_obj = self.jadwal_aktif.bookingKursi(no_kursi)
            nota      = PesananIndividu(
                f"IND-{random.randint(1000,9999)}",
                self.jadwal_aktif, kursi_obj, user_obj)

            if user_obj.saldo < nota.hitungTotal():
                kursi_obj.setAvailable(True)
                raise InsufficientSaldoException("Saldo tidak mencukupi!")

            user_obj.saldo -= nota.hitungTotal()
            nota.konfirmasiPembayaran()

            kosong = self.jadwal_aktif.tampilkanKursiKosong()
            self.cb_kursi.config(values=kosong)
            if kosong:
                self.cb_kursi.current(0)
            else:
                self.cb_kursi.set("")
            self.update_saldo_display()
            self._refresh_seat_map()
            self._show_toast(
                f"🎟 Tiket {no_kursi} berhasil dipesan oleh {user_obj.nama}!")
        except Exception as e:
            messagebox.showerror("Gagal", str(e))

    def init_group_booking(self):
        kursi_kosong = self.jadwal_aktif.tampilkanKursiKosong()
        if len(kursi_kosong) < len(self.db_user):
            messagebox.showerror("Kursi Tidak Cukup",
                                 f"Butuh {len(self.db_user)} kursi, tersisa {len(kursi_kosong)}.")
            return

        self.pesanan_grup_aktif = PesananGrup(
            f"GRP-{random.randint(1000,9999)}", self.jadwal_aktif)
        for i, u in enumerate(self.db_user):
            k_obj = self.jadwal_aktif.bookingKursi(kursi_kosong[i])
            self.pesanan_grup_aktif.tambahAnggota(u, k_obj)

        kosong = self.jadwal_aktif.tampilkanKursiKosong()
        self.cb_kursi.config(values=kosong)
        if kosong:
            self.cb_kursi.current(0)
        else:
            self.cb_kursi.set("")

        self.btn_pay_split.config(state="normal")
        self.refresh_group_room_ui()
        self._refresh_seat_map()
        self._show_toast(
            f"👥 Room Grup [{self.pesanan_grup_aktif.idPesanan}] berhasil dibuat!")

    def refresh_group_room_ui(self):
        if not self.pesanan_grup_aktif:
            return

        self.lbl_room_id.config(
            text=f"Room ID: {self.pesanan_grup_aktif.idPesanan}\n"
                 f"Total: {Pesanan.format_rupiah(self.pesanan_grup_aktif.hitungTotal())}",
            fg=C["accent"], font=("Segoe UI", 9, "bold"))

        for w in self.member_rows_frame.winfo_children():
            w.destroy()

        for user, kursi in self.pesanan_grup_aktif.listAnggota.items():
            lunas = self.pesanan_grup_aktif.statusPembayaranAnggota[user]
            row = tk.Frame(self.member_rows_frame, bg=C["surface"],
                           highlightbackground=C["border"],
                           highlightthickness=1)
            row.pack(fill="x", pady=2)
            status_color = C["green"] if lunas else C["red"]
            status_text  = "✅ LUNAS" if lunas else "⏳ BELUM"
            tk.Label(row, text=f"  {user.nama}",
                     font=("Segoe UI", 9), bg=C["surface"],
                     fg=C["text"]).pack(side="left", pady=6)
            tk.Label(row, text=kursi.nomorKursi,
                     font=("Segoe UI", 9, "bold"), bg=C["surface"],
                     fg=C["subtext"]).pack(side="left", padx=6)
            tk.Label(row, text=status_text,
                     font=("Segoe UI", 8, "bold"), bg=C["surface"],
                     fg=status_color).pack(side="right", padx=8)

    def simulasi_bayar_grup(self):
        if not self.pesanan_grup_aktif:
            return
        target = next(
            (u for u, lunas in self.pesanan_grup_aktif.statusPembayaranAnggota.items()
             if not lunas), None)

        if target:
            try:
                self.pesanan_grup_aktif.bayarBagian(target)
                self._show_toast(f"💳 {target.nama} berhasil bayar bagian!")
            except InsufficientSaldoException:
                messagebox.showwarning(
                    "Auto TopUp",
                    f"Saldo {target.nama} kurang, sistem Auto TopUp Rp 50.000")
                target.topUp(50000.0)
                self.pesanan_grup_aktif.bayarBagian(target)
                self._show_toast(
                    f"🔄 Auto TopUp + Bayar bagian {target.nama} berhasil!")

        self.refresh_group_room_ui()
        self.update_saldo_display()
        self._refresh_seat_map()

        if self.pesanan_grup_aktif.cekSemuaLunas():
            self.pesanan_grup_aktif.konfirmasiPembayaran()
            messagebox.showinfo(
                "🎉 LUNAS!",
                "Semua anggota grup telah membayar!\n"
                "Tiket rombongan berhasil diterbitkan.")
            self.btn_pay_split.config(state="disabled")

    # ─────────────────────────────────────────────────────────
    #  HALAMAN MATCHMAKING
    # ─────────────────────────────────────────────────────────
    def _build_matchmaking_page(self):
        page = tk.Frame(self.page_container, bg=C["bg"])
        self._pages["matchmaking"] = page

        # Header kartu
        hero = card(page, C["panel"])
        hero.pack(fill="x", padx=16, pady=(16, 8))
        hero_inner = tk.Frame(hero, bg=C["panel"])
        hero_inner.pack(fill="x", padx=20, pady=14)

        tk.Label(hero_inner, text="⚡  Social Matchmaking Engine",
                 font=("Segoe UI", 14, "bold"),
                 bg=C["panel"], fg=C["accent2"]).pack(anchor="w")
        tk.Label(hero_inner,
                 text="Temukan kecocokan genre antara pengguna, atau dapatkan rekomendasi personal.",
                 font=("Segoe UI", 9),
                 bg=C["panel"], fg=C["subtext"]).pack(anchor="w", pady=4)

        # Kontrol
        ctrl = card(page, C["panel"])
        ctrl.pack(fill="x", padx=16, pady=(0, 8))
        ctrl_inner = tk.Frame(ctrl, bg=C["panel"])
        ctrl_inner.pack(fill="x", padx=20, pady=14)

        cols_f = tk.Frame(ctrl_inner, bg=C["panel"])
        cols_f.pack(fill="x")

        # User 1
        u1_f = tk.Frame(cols_f, bg=C["panel"])
        u1_f.pack(side="left", padx=(0, 20))
        tk.Label(u1_f, text="PENGGUNA 1",
                 font=("Segoe UI", 8, "bold"),
                 bg=C["panel"], fg=C["subtext"]).pack(anchor="w", pady=(0,4))
        self.cb_match1 = styled_combo(u1_f,
                                       values=[u.nama for u in self.db_user], width=22)
        self.cb_match1.pack()
        self.cb_match1.current(0)
        self.cb_match1.bind("<<ComboboxSelected>>", self._show_user_pref_tags)

        self.pref_tags1 = tk.Label(u1_f, text="", font=("Segoe UI", 8),
                                    bg=C["panel"], fg=C["accent2"])
        self.pref_tags1.pack(anchor="w", pady=4)

        # VS badge
        tk.Label(cols_f, text="VS", font=("Segoe UI", 18, "bold"),
                 bg=C["panel"], fg=C["border"],
                 width=4).pack(side="left", padx=10)

        # User 2
        u2_f = tk.Frame(cols_f, bg=C["panel"])
        u2_f.pack(side="left", padx=(0, 20))
        tk.Label(u2_f, text="PENGGUNA 2 (opsional)",
                 font=("Segoe UI", 8, "bold"),
                 bg=C["panel"], fg=C["subtext"]).pack(anchor="w", pady=(0,4))
        self.cb_match2 = styled_combo(
            u2_f,
            values=["— Rekomendasi Personal —"] + [u.nama for u in self.db_user],
            width=26)
        self.cb_match2.pack()
        self.cb_match2.current(0)
        self.cb_match2.bind("<<ComboboxSelected>>", self._show_user_pref_tags)

        self.pref_tags2 = tk.Label(u2_f, text="", font=("Segoe UI", 8),
                                    bg=C["panel"], fg=C["green"])
        self.pref_tags2.pack(anchor="w", pady=4)

        self._show_user_pref_tags()

        flat_btn(ctrl_inner, "⚡  Jalankan Matchmaking",
                 self.proses_matchmaking,
                 bg=C["accent2"], fg="white",
                 font_size=11, pad_y=12).pack(pady=(12, 0))

        # Hasil
        result_card = card(page, C["panel"])
        result_card.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        lbl(result_card, "📊  HASIL REKOMENDASI", C["subtext"], 8, True,
            C["panel"]).pack(anchor="w", padx=16, pady=(12, 6))
        sep(result_card).pack(fill="x", padx=16, pady=0)

        self.result_scroll_frame = tk.Frame(result_card, bg=C["panel"])
        self.result_scroll_frame.pack(fill="both", expand=True, padx=16, pady=10)

        self.result_placeholder = tk.Label(
            self.result_scroll_frame,
            text="Tekan ⚡ Jalankan Matchmaking untuk melihat hasil.",
            font=("Segoe UI", 10, "italic"),
            bg=C["panel"], fg=C["subtext"])
        self.result_placeholder.pack(pady=20)

    def _show_user_pref_tags(self, event=None):
        idx1 = self.cb_match1.current()
        if idx1 >= 0:
            u1 = self.db_user[idx1]
            self.pref_tags1.config(
                text="Genre: " + ", ".join(u1.getPreferensi()))

        idx2 = self.cb_match2.current()
        if idx2 > 0:
            u2 = self.db_user[idx2 - 1]
            self.pref_tags2.config(
                text="Genre: " + ", ".join(u2.getPreferensi()))
        else:
            self.pref_tags2.config(text="Mode: Rekomendasi Personal")

    def proses_matchmaking(self):
        user1 = self.db_user[self.cb_match1.current()]
        u2_idx = self.cb_match2.current()

        if u2_idx == 0:
            rekomendasi = self.engine.getRekomendasi(user1)
            mode_text   = f"Personal Recommendation untuk {user1.nama}"
            mode_color  = C["accent"]
        else:
            user2       = self.db_user[u2_idx - 1]
            rekomendasi = self.engine.getRekomendasi(user1, user2)
            mode_text   = f"Social Match: {user1.nama}  ×  {user2.nama}"
            mode_color  = C["accent2"]

        # Bersihkan hasil lama
        for w in self.result_scroll_frame.winfo_children():
            w.destroy()

        # Mode label
        tk.Label(self.result_scroll_frame, text=f"Mode: {mode_text}",
                 font=("Segoe UI", 10, "bold"),
                 bg=C["panel"], fg=mode_color).pack(anchor="w", pady=(0, 8))

        if not rekomendasi:
            tk.Label(self.result_scroll_frame,
                     text="Tidak ada rekomendasi yang cocok.",
                     font=("Segoe UI", 9, "italic"),
                     bg=C["panel"], fg=C["subtext"]).pack(anchor="w")
            return

        # Kartu-kartu hasil
        for i, film in enumerate(rekomendasi, 1):
            gc = genre_color(film.genre)
            film_card = tk.Frame(
                self.result_scroll_frame, bg=C["surface"],
                highlightbackground=gc, highlightthickness=1)
            film_card.pack(fill="x", pady=4)

            tk.Frame(film_card, bg=gc, width=4).pack(side="left", fill="y")
            body = tk.Frame(film_card, bg=C["surface"])
            body.pack(side="left", fill="x", expand=True, padx=10, pady=10)

            top_row = tk.Frame(body, bg=C["surface"])
            top_row.pack(fill="x")
            tk.Label(top_row, text=f"#{i}",
                     font=("Segoe UI", 10, "bold"),
                     bg=C["surface"], fg=C["subtext"]).pack(side="left")
            tk.Label(top_row, text=f"  {film.judul}",
                     font=("Segoe UI", 11, "bold"),
                     bg=C["surface"], fg=C["text"]).pack(side="left")

            meta_row = tk.Frame(body, bg=C["surface"])
            meta_row.pack(fill="x", pady=(4, 0))
            tk.Label(meta_row, text=film.genre,
                     font=("Segoe UI", 8, "bold"),
                     bg=gc, fg="white",
                     padx=6, pady=2).pack(side="left")
            tk.Label(meta_row, text=f"  ⭐ {film.rating}/10",
                     font=("Segoe UI", 9),
                     bg=C["surface"], fg=C["accent"]).pack(side="left", padx=8)

    # ─────────────────────────────────────────────────────────
    #  TOAST NOTIFICATION
    # ─────────────────────────────────────────────────────────
    def _show_toast(self, message, duration=2800):
        """Notifikasi kecil yang muncul lalu menghilang otomatis."""
        toast = tk.Toplevel(self.root)
        toast.overrideredirect(True)
        toast.attributes("-topmost", True)
        toast.configure(bg=C["surface"])

        # Posisi: pojok kanan bawah layar
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        tw, th = 380, 52
        x = sw - tw - 20
        y = sh - th - 60
        toast.geometry(f"{tw}x{th}+{x}+{y}")

        tk.Frame(toast, bg=C["accent2"], width=4).pack(side="left", fill="y")
        tk.Label(toast, text=message,
                 font=("Segoe UI", 9),
                 bg=C["surface"], fg=C["text"],
                 wraplength=330, justify="left",
                 padx=12, pady=8).pack(side="left", fill="both", expand=True)

        def fade_out():
            try:
                toast.destroy()
            except Exception:
                pass

        toast.after(duration, fade_out)


# ============================================================
#  SPLASH SCREEN
# ============================================================
class SplashScreen:
    """
    Layar pembuka sinematik dengan:
    - Latar navy blue gelap
    - Clapperboard emas digambar via Canvas
    - Partikel emas meledak dari pusat
    - Debu emas mengambang
    - Ripple / denyut lingkaran
    - Teks 'TAP TO CONTINUE' bercahaya
    - Transisi ke DrakeTicApp saat diklik
    """

    # ── Palet splash ──
    BG          = "#04091A"    # navy blue sangat gelap
    GOLD        = "#E8B84B"
    GOLD_LIGHT  = "#FFD980"
    GOLD_DIM    = "#A07820"
    GLOW_BLUE   = "#1A3A7A"
    WHITE       = "#FFFFFF"
    CYAN_GLOW   = "#4FC3F7"

    def __init__(self, root, on_finish):
        self.root      = root
        self.on_finish = on_finish
        self.W         = 900
        self.H         = 620
        self.cx        = self.W // 2
        self.cy        = self.H // 2 - 30

        self._particles  = []   # ledakan emas
        self._dust       = []   # debu mengambang
        self._ripples    = []   # lingkaran denyut
        self._anim_id    = None
        self._tap_alpha  = 0
        self._tap_dir    = 1
        self._frame      = 0
        self._done       = False

        # ── Canvas fullscreen ──
        self.canvas = tk.Canvas(
            root, width=self.W, height=self.H,
            bg=self.BG, highlightthickness=0, cursor="hand2")
        self.canvas.pack(fill="both", expand=True)

        self._draw_bg_grid()
        self._draw_bg_film_strips()
        self._spawn_particles(200)
        self._spawn_dust(60)
        self._spawn_ripple()
        self._draw_clapperboard()
        self._draw_title()
        self._draw_tap_text()
        self._draw_film_ui_blur()

        # Bind klik / tap
        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<Return>",   self._on_click)

        # Mulai animasi loop
        self._animate()

    # ──────────────────────────────────────
    # BACKGROUND DEKORATIF
    # ──────────────────────────────────────
    def _draw_bg_grid(self):
        """Grid garis tipis neon sangat halus di latar."""
        for x in range(0, self.W + 1, 60):
            self.canvas.create_line(
                x, 0, x, self.H,
                fill="#0A1A3A", width=1, tags="bg_grid")
        for y in range(0, self.H + 1, 60):
            self.canvas.create_line(
                0, y, self.W, y,
                fill="#0A1A3A", width=1, tags="bg_grid")

    def _draw_bg_film_strips(self):
        """Pita film dekoratif kiri-kanan."""
        for side_x, anchor in [(0, "nw"), (self.W - 30, "ne")]:
            # pita utama
            self.canvas.create_rectangle(
                side_x, 0, side_x + 30, self.H,
                fill="#080D1E", outline="#111830", tags="strip")
            # lubang-lubang pita
            for y in range(20, self.H, 55):
                self.canvas.create_rectangle(
                    side_x + 5, y, side_x + 25, y + 35,
                    fill="#04091A", outline="#1A2550", tags="strip")

    def _draw_film_ui_blur(self):
        """Poster/ikon UI neon samar di latar — simulasi background blur."""
        items = [
            # (x, y, w, h, fill, text)
            (120, 80,  100, 140, "#0A1530", "ACTION"),
            (760, 90,  100, 140, "#0A1530", "SCI-FI"),
            (90,  430, 80,  100, "#0A1530", "★ 8.9"),
            (790, 420, 80,  100, "#0A1530", "★ 8.5"),
        ]
        for x, y, w, h, fill, text in items:
            self.canvas.create_rectangle(
                x, y, x + w, y + h,
                fill=fill, outline="#1A2A50",
                width=1, tags="bg_ui")
            self.canvas.create_text(
                x + w // 2, y + h // 2,
                text=text, fill="#1E3560",
                font=("Segoe UI", 8, "bold"), tags="bg_ui")
        # Ikon neon mini
        neon_icons = [
            (200, 520, "🎬", "#0E2040"),
            (350, 540, "🎭", "#0E2040"),
            (560, 535, "🎞", "#0E2040"),
            (700, 520, "⭐", "#0E2040"),
        ]
        for x, y, icon, col in neon_icons:
            self.canvas.create_text(
                x, y, text=icon, fill=col,
                font=("Segoe UI", 18), tags="bg_ui")

    # ──────────────────────────────────────
    # CLAPPERBOARD
    # ──────────────────────────────────────
    def _draw_clapperboard(self):
        cx, cy = self.cx, self.cy
        # -- Glow ring luar
        for r, alpha in [(92, "#0D1E50"), (78, "#1A3470"), (66, "#0E2860")]:
            self.canvas.create_oval(
                cx - r, cy - r, cx + r, cy + r,
                fill=alpha, outline="", tags="clap_glow")

        # -- Badan utama (kotak hitam emas)
        bx1, by1, bx2, by2 = cx - 48, cy - 32, cx + 48, cy + 40
        self.canvas.create_rectangle(
            bx1, by1, bx2, by2,
            fill="#111111", outline=self.GOLD, width=2, tags="clap")

        # -- Garis strip clapperboard (hitam-putih diagonal)
        strip_h = 18
        self.canvas.create_rectangle(
            bx1, by1 - strip_h, bx2, by1,
            fill="#111111", outline=self.GOLD, width=2, tags="clap")
        # Segitiga hitam-putih di strip
        stripe_w = 16
        num = int((bx2 - bx1) / stripe_w) + 2
        colors = [self.WHITE, "#111111"]
        for i in range(num):
            x_start = bx1 + i * stripe_w
            col = colors[i % 2]
            pts = [
                x_start,           by1 - strip_h,
                x_start + stripe_w, by1 - strip_h,
                x_start,           by1,
            ]
            self.canvas.create_polygon(pts, fill=col, outline="", tags="clap")

        # -- Engsel kiri
        self.canvas.create_rectangle(
            bx1 - 4, by1 - strip_h - 2, bx1 + 6, by1 - 2,
            fill=self.GOLD, outline=self.GOLD_DIM, width=1, tags="clap")

        # -- Teks di badan clapperboard
        self.canvas.create_text(
            cx, cy + 4,
            text="SCENE 01", fill=self.GOLD_LIGHT,
            font=("Courier New", 9, "bold"), tags="clap")
        self.canvas.create_text(
            cx, cy + 18,
            text="TAKE 01", fill=self.GOLD_DIM,
            font=("Courier New", 8), tags="clap")

        # -- Bintang dekoratif
        for angle, r in [(0, 70), (72, 70), (144, 70), (216, 70), (288, 70)]:
            rad = math.radians(angle)
            sx = cx + r * math.cos(rad)
            sy = cy + r * math.sin(rad)
            self.canvas.create_text(
                sx, sy, text="✦", fill=self.GOLD_DIM,
                font=("Segoe UI", 7), tags="clap_star")

    # ──────────────────────────────────────
    # JUDUL
    # ──────────────────────────────────────
    def _draw_title(self):
        tx = self.cx
        ty = self.cy + 80
        # Shadow
        self.canvas.create_text(
            tx + 3, ty + 3, text="DrakeTic",
            fill="#000000", font=("Segoe UI", 38, "bold"),
            tags="title_shadow")
        # Glow layer
        for off, col in [(2, "#5A3A00"), (1, "#A07820")]:
            self.canvas.create_text(
                tx + off, ty + off, text="DrakeTic",
                fill=col, font=("Segoe UI", 38, "bold"),
                tags="title_glow")
        # Teks utama emas
        self.title_id = self.canvas.create_text(
            tx, ty, text="DrakeTic",
            fill=self.GOLD_LIGHT,
            font=("Segoe UI", 38, "bold"),
            tags="title")
        # Subtitle
        self.canvas.create_text(
            tx, ty + 44,
            text="Cinema Smart Booking System",
            fill=self.GOLD_DIM,
            font=("Segoe UI", 10),
            tags="subtitle")

    # ──────────────────────────────────────
    # TAP TO CONTINUE
    # ──────────────────────────────────────
    def _draw_tap_text(self):
        tx = self.cx
        ty = self.cy + 165
        # Ripple circles (akan dianimasikan)
        self._ripple_ids = []
        for _ in range(3):
            rid = self.canvas.create_oval(
                tx - 4, ty + 22, tx + 4, ty + 30,
                outline=self.GOLD, width=1,
                tags="ripple")
            self._ripple_ids.append(rid)

        # TAP TO CONTINUE teks
        self.tap_shadow = self.canvas.create_text(
            tx + 1, ty + 1,
            text="TAP TO CONTINUE",
            fill="#000000",
            font=("Segoe UI", 11, "bold"),
            tags="tap")
        self.tap_glow = self.canvas.create_text(
            tx, ty,
            text="TAP TO CONTINUE",
            fill=self.GOLD_DIM,
            font=("Segoe UI", 11, "bold"),
            tags="tap")
        self.tap_id = self.canvas.create_text(
            tx, ty,
            text="TAP TO CONTINUE",
            fill=self.GOLD_LIGHT,
            font=("Segoe UI", 11, "bold"),
            tags="tap")

    # ──────────────────────────────────────
    # PARTIKEL LEDAKAN
    # ──────────────────────────────────────
    def _spawn_particles(self, count=200):
        cx, cy = self.cx, self.cy
        for _ in range(count):
            angle  = random.uniform(0, 2 * math.pi)
            speed  = random.uniform(0.8, 5.5)
            size   = random.uniform(1.5, 5.0)
            life   = random.randint(40, 120)
            delay  = random.randint(0, 60)   # staggered spawn
            colors = [self.GOLD, self.GOLD_LIGHT, self.GOLD_DIM, "#FFF0A0", "#FFD700"]
            col    = random.choice(colors)
            vx     = math.cos(angle) * speed
            vy     = math.sin(angle) * speed
            # Inisiasi di pusat, ukuran kecil, tersembunyi dulu
            oid = self.canvas.create_oval(
                cx - size, cy - size,
                cx + size, cy + size,
                fill=col, outline="", tags="particle")
            self._particles.append({
                "id": oid, "x": float(cx), "y": float(cy),
                "vx": vx, "vy": vy, "size": size,
                "life": life, "max_life": life,
                "col": col, "delay": delay,
                "gravity": random.uniform(0.02, 0.08)
            })

    def _spawn_dust(self, count=60):
        """Debu emas mengambang acak di seluruh kanvas."""
        for _ in range(count):
            x    = random.uniform(40, self.W - 40)
            y    = random.uniform(40, self.H - 40)
            size = random.uniform(0.8, 2.5)
            col  = random.choice([self.GOLD, self.GOLD_LIGHT, "#FFD700", "#FFF5CC"])
            vx   = random.uniform(-0.3, 0.3)
            vy   = random.uniform(-0.4, -0.1)  # mengambang ke atas
            life = random.randint(60, 180)
            oid  = self.canvas.create_oval(
                x - size, y - size, x + size, y + size,
                fill=col, outline="", tags="dust")
            self._dust.append({
                "id": oid, "x": x, "y": y,
                "vx": vx, "vy": vy, "size": size,
                "life": life, "max_life": life, "col": col
            })

    def _spawn_ripple(self):
        """Tambah entri ripple baru."""
        cx = self.cx
        cy = self.cy + 165 + 26   # di bawah teks TAP
        self._ripples.append({"x": cx, "y": cy, "r": 4, "life": 60, "max_life": 60})

    # ──────────────────────────────────────
    # ANIMATION LOOP
    # ──────────────────────────────────────
    def _animate(self):
        if self._done:
            return
        self._frame += 1
        self._update_particles()
        self._update_dust()
        self._update_ripples()
        self._update_tap_glow()
        self._update_title_pulse()

        # Spawn ripple baru setiap 60 frame
        if self._frame % 60 == 0:
            self._spawn_ripple()

        # Re-spawn partikel yang sudah mati setiap 80 frame
        if self._frame % 80 == 0:
            dead = [p for p in self._particles if p["life"] <= 0]
            for p in dead[:20]:
                cx, cy = self.cx, self.cy
                angle  = random.uniform(0, 2 * math.pi)
                speed  = random.uniform(0.8, 4.5)
                p["x"]    = float(cx)
                p["y"]    = float(cy)
                p["vx"]   = math.cos(angle) * speed
                p["vy"]   = math.sin(angle) * speed
                p["life"]     = p["max_life"]
                p["delay"]= random.randint(0, 40)
                self.canvas.coords(p["id"], cx - p["size"], cy - p["size"],
                                   cx + p["size"], cy + p["size"])

        self._anim_id = self.canvas.after(16, self._animate)  # ~60 fps

    def _update_particles(self):
        for p in self._particles:
            if p["delay"] > 0:
                p["delay"] -= 1
                continue
            if p["life"] <= 0:
                continue
            p["x"]  += p["vx"]
            p["y"]  += p["vy"]
            p["vy"] += p["gravity"]   # gravitasi
            p["vx"] *= 0.98           # hambatan udara
            p["life"] -= 1

            # Opacity simulasi via warna fade (ukuran mengecil)
            ratio = p["life"] / p["max_life"]
            s = p["size"] * ratio
            if s < 0.3:
                s = 0.3
            self.canvas.coords(
                p["id"],
                p["x"] - s, p["y"] - s,
                p["x"] + s, p["y"] + s)

            # Warnai ulang saat memudar
            if ratio < 0.3:
                self.canvas.itemconfig(p["id"], fill=self.GOLD_DIM)
            elif ratio < 0.6:
                self.canvas.itemconfig(p["id"], fill=self.GOLD)
            else:
                self.canvas.itemconfig(p["id"], fill=p["col"])

    def _update_dust(self):
        for d in self._dust:
            d["life"] -= 1
            if d["life"] <= 0:
                # Re-spawn di bawah
                d["x"]    = random.uniform(40, self.W - 40)
                d["y"]    = random.uniform(self.H - 60, self.H - 20)
                d["life"] = d["max_life"]
                d["vy"]   = random.uniform(-0.4, -0.1)
            d["x"] += d["vx"]
            d["y"] += d["vy"]
            s = d["size"]
            self.canvas.coords(
                d["id"],
                d["x"] - s, d["y"] - s,
                d["x"] + s, d["y"] + s)

    def _update_ripples(self):
        for r in self._ripples[:]:
            r["life"] -= 1
            r["r"]    += 2.5
            if r["life"] <= 0:
                self._ripples.remove(r)
                continue
            ratio   = r["life"] / r["max_life"]
            width   = max(1, int(ratio * 2))
            # Warna makin pudar
            intensity = int(ratio * 180)
            col = "#%02X%02X%02X" % (min(232, intensity + 52),
                                      min(184, intensity + 20),
                                      min(75, intensity // 3))
            try:
                rid = self.canvas.create_oval(
                    r["x"] - r["r"], r["y"] - r["r"] * 0.4,
                    r["x"] + r["r"], r["y"] + r["r"] * 0.4,
                    outline=col, width=width,
                    fill="", tags="ripple_anim")
                self.canvas.after(280, lambda i=rid: self._safe_delete(i))
            except Exception:
                pass

    def _safe_delete(self, item_id):
        try:
            self.canvas.delete(item_id)
        except Exception:
            pass

    def _update_tap_glow(self):
        """Buat teks TAP TO CONTINUE berdenyut."""
        self._tap_alpha += 0.07 * self._tap_dir
        if self._tap_alpha >= 1.0:
            self._tap_alpha = 1.0
            self._tap_dir = -1
        elif self._tap_alpha <= 0.2:
            self._tap_alpha = 0.2
            self._tap_dir = 1
        # Interpolasi warna emas terang ↔ redup
        t = self._tap_alpha
        r = int(232 * t + 80 * (1 - t))
        g = int(184 * t + 60 * (1 - t))
        b = int(75  * t + 20 * (1 - t))
        col = "#%02X%02X%02X" % (r, g, b)
        try:
            self.canvas.itemconfig(self.tap_id, fill=col)
        except Exception:
            pass

    def _update_title_pulse(self):
        """Judul DrakeTic sedikit berdenyut skala — simulasi dengan warna."""
        t = (math.sin(self._frame * 0.05) + 1) / 2   # 0..1
        r = int(255 * t + 200 * (1 - t))
        g = int(217 * t + 160 * (1 - t))
        b = int(128 * t + 80  * (1 - t))
        col = "#%02X%02X%02X" % (r, g, b)
        try:
            self.canvas.itemconfig(self.title_id, fill=col)
        except Exception:
            pass

    # ──────────────────────────────────────
    # TRANSISI
    # ──────────────────────────────────────
    def _on_click(self, event=None):
        if self._done:
            return
        self._done = True
        if self._anim_id:
            try:
                self.canvas.after_cancel(self._anim_id)
            except Exception:
                pass
        self._fade_out(255)

    def _fade_out(self, alpha):
        """Simulasi fade-out via overlay rectangle yang makin hitam."""
        alpha -= 18
        if alpha <= 0:
            self.canvas.destroy()
            self.on_finish()
            return
        # Overlay gelap
        overlay = self.canvas.create_rectangle(
            0, 0, self.W, self.H,
            fill="black",
            stipple="gray50" if alpha < 128 else "gray25",
            tags="fade_overlay")
        self.canvas.after(20, lambda: (
            self.canvas.delete(overlay),
            self._fade_out(alpha)
        ))


# ============================================================
#  ENTRY POINT
# ============================================================
def launch_main_app(root):
    """Dipanggil setelah splash selesai — bersihkan dan bangun app utama."""
    # Resize ke dimensi app utama
    root.geometry("1100x700")
    root.title("DrakeTic — Cinema Smart Booking")
    try:
        root.iconbitmap("")
    except Exception:
        pass
    DrakeTicApp(root)


if __name__ == "__main__":
    root = tk.Tk()
    root.title("DrakeTic")
    root.geometry("900x620")
    root.resizable(False, False)
    root.configure(bg="#04091A")
    try:
        root.iconbitmap("")
    except Exception:
        pass

    # Pusatkan jendela di layar
    root.update_idletasks()
    sw = root.winfo_screenwidth()
    sh = root.winfo_screenheight()
    x  = (sw - 900) // 2
    y  = (sh - 620) // 2
    root.geometry(f"900x620+{x}+{y}")

    splash = SplashScreen(root, on_finish=lambda: launch_main_app(root))
    root.mainloop()