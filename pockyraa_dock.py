#!/usr/bin/env python3
"""
PockyRaa-Dock v1.0 — Floating Action Button (FAB) Cakar -> Kapsul Bar GTK 3 + Cairo.
Sesuai skema ekosistem PockyRaa v1.0:
"""

import warnings
import array
import ast
import json
import math
import traceback
import operator
import os
import random
import re
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.parse
from pathlib import Path


# ============================================================
# 0. AUTO-DETACH DARI TERMINAL
# ============================================================
def detach_from_terminal_if_needed():
    """Melepaskan proses dock dari terminal agar tidak ikut tertutup."""
    if "--foreground" in sys.argv:
        return
    if os.environ.get("POCKYRAA_DOCK_DETACHED") == "1":
        return
    if sys.stdout.isatty() or sys.stdin.isatty() or "--daemon" in sys.argv:
        env = os.environ.copy()
        env["POCKYRAA_DOCK_DETACHED"] = "1"
        args = [sys.executable, os.path.abspath(__file__)] + [
            a for a in sys.argv[1:] if a != "--daemon"
        ]
        subprocess.Popen(
            args,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env,
            start_new_session=True,
            close_fds=True,
        )
        print("PockyRaa-Dock (FAB) berjalan di latar belakang.")
        sys.exit(0)


detach_from_terminal_if_needed()

# Mulai dari folder rumah, agar terminal dan aplikasi yang diluncurkan tidak mewarisi folder pemanggil.
os.chdir(os.path.expanduser("~"))
signal.signal(signal.SIGHUP, signal.SIG_IGN)

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Gdk, GLib, Gio, GdkPixbuf, Pango, PangoCairo
import cairo


# ============================================================
# 1. KONSTANTA, PATH & TEMA EKOSISTEM POCKYRAA
# ============================================================
HOME = Path.home()
STATE_DIR = HOME / ".local" / "state" / "pockyraa"
CACHE_DIR = HOME / ".cache" / "pockyraa"
PREFS_FILE = STATE_DIR / "prefs.txt"
DOCK_CONFIG_FILE = STATE_DIR / "dock_config.json"
QUICK_HISTORY_FILE = STATE_DIR / "quick_history.json"
FAV_FILE = CACHE_DIR / "dock.txt"

FONT_FAMILY = "Nunito"

THEMES = {
    "poko": {
        "bg": (0.071, 0.061, 0.073),
        "sf": (0.114, 0.098, 0.114),
        "sf2": (0.165, 0.145, 0.165),
        "ln": (0.949, 0.663, 0.722),
        "tx": (0.973, 0.945, 0.953),
        "tx2": (0.788, 0.737, 0.761),
        "tx3": (0.659, 0.596, 0.624),
        "ac": (0.949, 0.663, 0.722),
        "onac": (0.227, 0.059, 0.110),
        "warn": (0.945, 0.827, 0.612),
    },
    "mint": {
        "bg": (0.071, 0.110, 0.090),
        "sf": (0.102, 0.149, 0.122),
        "sf2": (0.137, 0.192, 0.157),
        "ln": (0.694, 0.925, 0.769),
        "tx": (0.945, 0.984, 0.953),
        "tx2": (0.710, 0.851, 0.761),
        "ac": (0.376, 0.847, 0.569),
        "onac": (0.051, 0.094, 0.071),
        "warn": (0.945, 0.620, 0.310),
    },
    "shadow": {
        "bg": (0.035, 0.035, 0.043),
        "sf": (0.082, 0.082, 0.098),
        "sf2": (0.125, 0.125, 0.149),
        "ln": (0.450, 0.450, 0.550),
        "tx": (0.957, 0.957, 0.965),
        "tx2": (0.631, 0.631, 0.675),
        "ac": (0.541, 0.769, 1.000),
        "onac": (0.035, 0.035, 0.043),
        "warn": (0.945, 0.620, 0.310),
    },
    "gosh": {
        "bg": (0.984, 0.984, 0.992),
        "sf": (0.937, 0.937, 0.953),
        "sf2": (0.886, 0.886, 0.910),
        "ln": (0.550, 0.550, 0.620),
        "tx": (0.075, 0.075, 0.090),
        "tx2": (0.345, 0.345, 0.386),
        "ac": (0.180, 0.439, 0.890),
        "onac": (1.0, 1.0, 1.0),
        "warn": (0.890, 0.439, 0.180),
    },
    "pastel": {
        "bg": (0.345, 0.137, 0.196),
        "sf": (0.412, 0.180, 0.251),
        "sf2": (0.494, 0.227, 0.310),
        "ln": (1.0, 0.839, 0.871),
        "tx": (1.0, 0.933, 0.945),
        "tx2": (0.945, 0.769, 0.804),
        "ac": (1.0, 0.776, 0.820),
        "onac": (0.290, 0.090, 0.153),
        "warn": (0.945, 0.780, 0.310),
    },
    "neon": {
        "bg": (0.027, 0.020, 0.059),
        "sf": (0.067, 0.051, 0.122),
        "sf2": (0.106, 0.082, 0.200),
        "ln": (0.176, 1.0, 0.769),
        "tx": (0.918, 1.0, 0.973),
        "tx2": (0.561, 0.941, 0.839),
        "ac": (0.282, 1.0, 0.745),
        "onac": (0.027, 0.020, 0.059),
        "warn": (1.0, 0.745, 0.282),
    },
}

# Isi dock.txt bawaan versi lama. Kalau file favorit masih persis seperti ini,
# dianggap belum pernah dikustomisasi dan dikosongkan (tombol bawaan sudah menutupinya).
LEGACY_DEFAULT_FAVORITES = [
    ("Files", "folder", "thunar &"),
    ("Browser", "globe", "x-www-browser &"),
    ("Terminal", "term", "x-terminal-emulator &"),
    ("Editor", "doc", "xed &"),
    ("Settings", "gear", "xfce4-settings-manager &"),
]

# Tombol bawaan di dalam kapsul (user bisa hide/show di Setting)
BUILTIN_BUTTONS = [
    {"id": "home", "label": "Home", "icon": "home"},
    {"id": "recent", "label": "Recent", "icon": "recent"},
    {"id": "favorite", "label": "Favorite", "icon": "star"},
    {"id": "search", "label": "Search", "icon": "search"},
    {"id": "files", "label": "Files", "icon": "folder"},
    {"id": "browser", "label": "Browser", "icon": "globe"},
    {"id": "terminal", "label": "Terminal", "icon": "term"},
    {"id": "quick", "label": "Quick Command", "icon": "bolt"},
    {"id": "setting", "label": "Setting", "icon": "gear"},
]

DEFAULT_CONFIG = {
    "x": None,                 # None = otomatis pojok kanan bawah
    "y": None,
    "direction": "auto",       # auto | right | left | up | down
    "fab_size": 54,            # 40 | 46 | 54
    "theme_override": "sync",  # sync | mint | shadow | gosh | pastel | neon
    "bar_pins": True,          # tampilkan app yang di-pin langsung di kapsul
    "bar_pins_max": 5,         # jumlah pin maksimum di kapsul (sisanya di flyout Favorite)
    "mascot": True,            # mata PoKo + gelembung chat saat hover
    "search_mode": "computer", # computer | browser
    "visible": {b["id"]: True for b in BUILTIN_BUTTONS},
}

NIGHT_START_HOUR = 20   # 20:00
NIGHT_END_HOUR = 5      # sampai 05:00

# Pesan gelembung (satu-satunya tempat emoji). {jam} = jam realtime (HH:MM).
NIGHT_MESSAGES = [
    "PoKo ngantuk nih, Boss",
    "Udah malem, Bos... Gw ngantuk",
    "SERIOUSLY?! JAM {jam} WOY!!",
    "Zzz... bentar lagi tidur ya, Bos",
    "Mata PoKo tinggal 5 watt nih...",
    "Besok lanjut lagi yuk, Bos...",
    "Hoaaam~ masih mau ngoding aja?",
    "Kopinya mana, Bos? Gw nyerah...",
    "Jam {jam}... PoKo udah mau ambruk",
    "Dock-nya jangan dibangunin dong...",
]
NIGHT_LATE_MESSAGES = [      # khusus 00:00 - 04:59
    "Jam {jam} masih melek? PoKo salut sekaligus pusing",
    "Bos, itu bukan jam kerja, itu jam tidur!",
]
DAY_MESSAGES = [
    "PoKo lagi On-Fire nih 🔥",
    "Kita mau ngapain hari ini, Bos?",
    "Aing PoKooooo...",
    "Gas ngoding, Bos! 🔥",
    "Mau buka apa nih, Bos?",
    "Tenang Bos, PoKo yang jagain dock",
    "Ada tugas? PoKo siap bakar! 🔥",
    "Semangat banget hari ini!",
    "Meong? Eh... maksudnya siap, Bos!",
    "Jangan lupa minum air, Bos!",
]
MORNING_MESSAGES = [         # 05:00 - 10:59
    "Pagi, Bos! Sarapan dulu gak?",
    "Pagi-pagi udah On-Fire nih 🔥",
]
NOON_MESSAGES = [            # 11:00 - 14:59
    "Udah makan siang belum, Bos?",
    "Siang-siang gini enaknya... ngoding! 🔥",
]
EVENING_MESSAGES = [         # 15:00 - 19:59
    "Sore, Bos. Dikit lagi kelar nih 🔥",
    "Udah sore, jangan lupa istirahat ya",
]

SEARCH_ROOTS = [str(HOME), "/media", "/mnt", "/run/media", "/srv", "/opt"]
NOISE_DIR_NAMES = {"node_modules", "__pycache__", "site-packages", ".git", ".cache", "venv", ".venv"}

SHELL_WM_CLASSES = {
    "xfce4-panel", "xfdesktop", "plank", "tint2", "polybar", "cairo-dock", "desktop_window",
    "nemo-desktop", "gnome-panel", "mate-panel", "budgie-panel", "lxpanel", "wingpanel",
    "latte-dock", "pockyraa-dock",
}
SKIP_WIN_TYPES = {
    "DOCK", "DESKTOP", "SPLASH", "TOOLTIP", "NOTIFICATION", "POPUP_MENU",
    "DROPDOWN_MENU", "COMBO", "DND", "MENU",
}


# ============================================================
# 2. UTILITAS SISTEM, KONFIGURASI & FAVORIT
# ============================================================
def run_cmd(cmd: str, timeout: float = 1.2) -> str:
    """Menjalankan perintah shell secara sinkron dan mengembalikan stdout."""
    try:
        return subprocess.check_output(
            ["bash", "-c", cmd],
            stderr=subprocess.DEVNULL,
            timeout=timeout,
            text=True,
        ).strip()
    except Exception:
        return ""


def spawn_detached(cmd: str):
    """Menjalankan perintah aplikasi secara terpisah di latar belakang."""
    try:
        subprocess.Popen(
            ["bash", "-c", cmd],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
            close_fds=True,
        )
    except Exception:
        pass


def open_path(path: str):
    """Membuka file/folder dengan aplikasi bawaan sistem (xdg-open)."""
    spawn_detached(f"xdg-open {shlex.quote(path)}")


def open_url(url: str):
    """Membuka URL di browser default."""
    spawn_detached(f"xdg-open {shlex.quote(url)} || x-www-browser {shlex.quote(url)}")


def google_url(query: str) -> str:
    """Membuat URL pencarian Google dari kata kunci."""
    return "https://www.google.com/search?q=" + urllib.parse.quote_plus(query)


def looks_like_url(text: str) -> bool:
    """Heuristik sederhana: apakah input lebih cocok dibuka sebagai alamat web."""
    s = text.strip()
    if not s or " " in s:
        return False
    if re.match(r"^[a-z][a-z0-9+.\-]*://\S+$", s, re.I):
        return True
    return bool(re.match(r"^(www\.)?([a-z0-9\-]+\.)+[a-z]{2,}(:\d+)?(/\S*)?$", s, re.I))


def is_night(hour: int) -> bool:
    """True jika jam termasuk 'malam' PoKo: 20:00 sampai 05:00."""
    return hour >= NIGHT_START_HOUR or hour < NIGHT_END_HOUR


def load_pockyraa_theme() -> str:
    """Membaca tema aktif dari prefs.txt milik PockyRaa."""
    if PREFS_FILE.exists():
        try:
            for line in PREFS_FILE.read_text(encoding="utf-8").splitlines():
                if line.startswith("theme="):
                    val = line.split("=", 1)[1].strip()
                    if val in THEMES:
                        return val
        except Exception:
            pass
    return "poko"


def load_config() -> dict:
    """Memuat konfigurasi dari dock_config.json dengan fallback & validasi aman."""
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    if DOCK_CONFIG_FILE.exists():
        try:
            raw = json.loads(DOCK_CONFIG_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for k in ("x", "y", "direction", "fab_size", "theme_override",
                          "bar_pins", "bar_pins_max", "mascot", "search_mode"):
                    if k in raw:
                        cfg[k] = raw[k]
                if isinstance(raw.get("visible"), dict):
                    cfg["visible"].update({k: bool(v) for k, v in raw["visible"].items()})
        except Exception:
            pass
    if cfg["direction"] not in ("auto", "left", "right", "up", "down"):
        cfg["direction"] = "auto"
    if cfg["search_mode"] not in ("computer", "browser"):
        cfg["search_mode"] = "computer"
    try:
        cfg["fab_size"] = int(cfg["fab_size"])
        cfg["bar_pins_max"] = max(1, min(12, int(cfg["bar_pins_max"])))
    except Exception:
        cfg["fab_size"], cfg["bar_pins_max"] = 46, 5
    return cfg


def save_config(cfg: dict):
    """Menyimpan konfigurasi ke dock_config.json."""
    try:
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        DOCK_CONFIG_FILE.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    except Exception:
        pass


def _clean_field(s) -> str:
    """Membersihkan field agar aman disimpan di format 'label|icon|cmd'."""
    return str(s).replace("|", "/").replace("\n", " ").replace("\r", " ").strip()


def load_favorites() -> list:
    """Memuat daftar pin dari ~/.cache/pockyraa/dock.txt (format: label|icon|perintah)."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    items = []
    if FAV_FILE.exists():
        try:
            for line in FAV_FILE.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split("|", 2)
                if len(parts) == 3 and parts[2].strip():
                    items.append({
                        "label": parts[0].strip() or "App",
                        "icon": parts[1].strip() or "app",
                        "cmd": parts[2].strip(),
                    })
        except Exception:
            pass
        legacy = [(i["label"], i["icon"].lower(), i["cmd"]) for i in items]
        if legacy == [(l, i, c) for l, i, c in LEGACY_DEFAULT_FAVORITES]:
            try:
                shutil.copy2(FAV_FILE, str(FAV_FILE) + ".bak")
            except Exception:
                pass
            items = []
            save_favorites(items)
    else:
        save_favorites(items)
    return items


def save_favorites(items: list):
    """Menyimpan daftar pin ke dock.txt (tetap kompatibel dengan format lama)."""
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        lines = ["# PockyRaa-Dock favorit/pin. Format: Label|ikon|perintah"]
        lines += [f"{_clean_field(i['label'])}|{_clean_field(i['icon'])}|{_clean_field(i['cmd'])}"
                  for i in items]
        FAV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except Exception:
        pass


def launch_command(cmd: str):
    """Menjalankan perintah pin. Perintah 'gtk-launch <id>' ditangani langsung lewat Gio."""
    try:
        parts = shlex.split(cmd.rstrip("& ").strip())
    except ValueError:
        parts = []
    if len(parts) == 2 and parts[0] == "gtk-launch":
        try:
            info = Gio.DesktopAppInfo.new(parts[1] + ".desktop") or Gio.DesktopAppInfo.new(parts[1])
            if info is not None and info.launch([], None):
                return
        except Exception:
            pass
    spawn_detached(cmd)


def toggle_show_desktop():
    """Meminimize/mengembalikan semua jendela via EWMH (wmctrl / xdotool)."""
    st = run_cmd("xprop -root _NET_SHOWING_DESKTOP 2>/dev/null")
    if "= 1" in st:
        spawn_detached("wmctrl -k off 2>/dev/null || xdotool key --clearmodifiers super+d")
    else:
        spawn_detached("wmctrl -k on 2>/dev/null || xdotool key --clearmodifiers super+d")


TERMINAL_RUNNERS = [
    ("xfce4-terminal", ["-x"]),
    ("gnome-terminal", ["--"]),
    ("mate-terminal", ["-x"]),
    ("konsole", ["-e"]),
    ("kitty", []),
    ("alacritty", ["-e"]),
    ("tilix", ["-e"]),
    ("terminator", ["-x"]),
    ("xterm", ["-e"]),
    ("x-terminal-emulator", ["-e"]),
]


def run_in_terminal(cmd: str) -> bool:
    """Menjalankan perintah di jendela terminal yang tetap terbuka sampai Enter ditekan."""
    script = cmd + '\necho\nread -r -p "[Selesai] Tekan Enter untuk menutup... " _'
    for term, args in TERMINAL_RUNNERS:
        if shutil.which(term):
            try:
                subprocess.Popen(
                    [term] + args + ["bash", "-c", script],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    stdin=subprocess.DEVNULL, start_new_session=True, close_fds=True,
                )
                return True
            except Exception:
                continue
    return False


# ============================================================
# 3. INDEKS APLIKASI TERPASANG (.desktop via Gio)
# ============================================================
def gicon_to_name(gicon) -> str:
    """Mengubah Gio.Icon menjadi nama ikon tema / path file agar bisa disimpan ke dock.txt."""
    try:
        if isinstance(gicon, Gio.ThemedIcon):
            names = gicon.get_names()
            for nm in names:
                if theme_has_icon(nm):
                    return nm
            if names:
                return names[0]
        if isinstance(gicon, Gio.FileIcon):
            path = gicon.get_file().get_path()
            if path:
                return path
    except Exception:
        pass
    return "app"


def _exec_key(cmdline: str) -> list:
    """Mengambil kunci nama eksekusi dari baris Exec (mendukung flatpak/env)."""
    keys = []
    try:
        toks = shlex.split(cmdline)
    except ValueError:
        toks = cmdline.split()
    if not toks:
        return keys
    if os.path.basename(toks[0]) == "flatpak":
        for tk in toks[1:]:
            if tk.startswith("-") or tk in ("run",) or "=" in tk and not "." in tk:
                continue
            if "." in tk and not tk.startswith("@"):
                keys.append(tk.lower())
                keys.append(tk.split(".")[-1].lower())
                break
        return keys
    for tk in toks:
        if tk == "env" or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tk):
            continue
        if tk.startswith("-"):
            continue
        keys.append(os.path.basename(tk).lower())
        break
    return keys


class AppIndex:
    """Indeks aplikasi terpasang untuk Search, pemetaan jendela -> aplikasi, dan ikon."""

    def __init__(self):
        self.apps = []
        self.keymap = {}
        self.built_at = 0.0

    def build(self):
        """Membaca semua .desktop yang tampil di menu & menyiapkan peta pencocokan."""
        apps, seen = [], set()
        try:
            infos = Gio.AppInfo.get_all()
        except Exception:
            infos = []
        for ai in infos:
            try:
                if not ai.should_show():
                    continue
                name = ai.get_display_name() or ai.get_name() or ""
                did = ai.get_id() or ""
                if not name or did in seen:
                    continue
                seen.add(did)
                try:
                    generic = ai.get_generic_name() or ""
                except Exception:
                    generic = ""
                try:
                    kws = " ".join(ai.get_keywords() or [])
                except Exception:
                    kws = ""
                try:
                    wmc = ai.get_startup_wm_class() or ""
                except Exception:
                    wmc = ""
                cmdline = ai.get_commandline() or ""
                gicon = ai.get_icon()
                apps.append({
                    "id": did,
                    "id_noext": did[:-8] if did.endswith(".desktop") else did,
                    "name": name,
                    "generic": generic,
                    "keywords": kws,
                    "wmclass": wmc,
                    "exec": cmdline,
                    "exec_keys": _exec_key(cmdline),
                    "icon": gicon,
                    "icon_name": gicon_to_name(gicon) if gicon is not None else "app",
                    "info": ai,
                })
            except Exception:
                continue
        apps.sort(key=lambda a: a["name"].lower())
        keymap = {}
        for a in apps:                       # prioritas 1: StartupWMClass
            if a["wmclass"]:
                keymap.setdefault(a["wmclass"].lower(), a)
        for a in apps:                       # prioritas 2: id desktop
            low = a["id_noext"].lower()
            keymap.setdefault(low, a)
            keymap.setdefault(low.split(".")[-1], a)
        for a in apps:                       # prioritas 3: nama executable
            for k in a["exec_keys"]:
                keymap.setdefault(k, a)
        for a in apps:                       # prioritas 4: nama tampilan
            keymap.setdefault(a["name"].lower(), a)
        self.apps, self.keymap, self.built_at = apps, keymap, time.monotonic()

    def ensure_fresh(self, max_age: float = 300.0):
        """Membangun ulang indeks bila belum ada / sudah lama."""
        if not self.apps or time.monotonic() - self.built_at > max_age:
            self.build()

    def match(self, *keys):
        """Mencocokkan WM_CLASS / instance jendela ke entri aplikasi."""
        for k in keys:
            k = (k or "").lower().strip()
            if k and k in self.keymap:
                return self.keymap[k]
            if k:
                k2 = k.replace(" ", "-")
                if k2 in self.keymap:
                    return self.keymap[k2]
        return None

    def launch(self, app: dict):
        """Meluncurkan aplikasi lewat Gio (menangani kode %u/%F, Terminal=true, dll)."""
        try:
            if app["info"].launch([], None):
                return
        except Exception:
            pass
        spawn_detached(re.sub(r"%[a-zA-Z]", "", app["exec"]) + " &")


def pin_spec_from_app(app: dict) -> dict:
    """Membuat entri pin dari aplikasi terpasang."""
    if shutil.which("gtk-launch") and app["id_noext"]:
        cmd = f"gtk-launch {shlex.quote(app['id_noext'])}"
    else:
        cmd = re.sub(r"\s*(%[a-zA-Z]|@@u|@@)", "", app["exec"]).strip() + " &"
    return {"label": _clean_field(app["name"]), "icon": app["icon_name"], "cmd": cmd}


def pin_spec_from_path(path: str, is_dir: bool) -> dict:
    """Membuat entri pin untuk file/folder (dibuka dengan xdg-open)."""
    icon = "folder"
    if not is_dir:
        try:
            ctype = Gio.content_type_guess(path, None)[0]
            icon = gicon_to_name(Gio.content_type_get_icon(ctype))
        except Exception:
            icon = "doc"
    return {
        "label": _clean_field(os.path.basename(path.rstrip("/")) or path),
        "icon": icon,
        "cmd": f"xdg-open {shlex.quote(path)}",
    }


# ============================================================
# 4. CACHE IKON (TEMA IKON SISTEM -> CAIRO SURFACE)
# ============================================================
_ICON_CACHE = {}
_ICON_THEME = None   # tema aktif (diisi saat CSS dipasang) untuk ikon SVG di widget GTK


def icon_surface(spec, size: int):
    """Memuat ikon (nama tema / path / Gio.Icon) jadi cairo surface berukuran 'size'. None jika gagal."""
    try:
        key = (spec if isinstance(spec, str) else (spec.to_string() or repr(spec)), size)
    except Exception:
        return None
    if key in _ICON_CACHE:
        return _ICON_CACHE[key] or None
    surf = None
    try:
        theme = Gtk.IconTheme.get_default()
        pb = None
        if isinstance(spec, str):
            if spec.startswith("/"):
                if os.path.isfile(spec):
                    pb = GdkPixbuf.Pixbuf.new_from_file_at_size(spec, size, size)
            elif spec:
                pb = theme.load_icon(spec, size, Gtk.IconLookupFlags.FORCE_SIZE)
        else:
            info = theme.lookup_by_gicon(spec, size, Gtk.IconLookupFlags.FORCE_SIZE)
            if info is not None:
                pb = info.load_icon()
        if pb is not None:
            surf = Gdk.cairo_surface_create_from_pixbuf(pb, 1, None)
    except Exception:
        surf = None
    if len(_ICON_CACHE) > 500:
        _ICON_CACHE.clear()
    _ICON_CACHE[key] = surf if surf else False
    return surf


def theme_has_icon(name: str) -> bool:
    """True jika tema ikon sistem punya ikon dengan nama tersebut."""
    try:
        return bool(name) and Gtk.IconTheme.get_default().has_icon(name)
    except Exception:
        return False


def make_image(spec, px: int):
    """Gtk.Image dari nama ikon tema / path / Gio.Icon / cairo surface / 'svg:<nama>' (ikon SVG custom)."""
    if isinstance(spec, str) and spec.startswith("svg:"):
        return svg_badge_image(spec[4:], px)
    img = Gtk.Image()
    try:
        if isinstance(spec, cairo.Surface):
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, px, px)
            c = cairo.Context(surf)
            sc = min(px / spec.get_width(), px / spec.get_height())
            c.translate((px - spec.get_width() * sc) / 2.0, (px - spec.get_height() * sc) / 2.0)
            c.scale(sc, sc)
            c.set_source_surface(spec, 0, 0)
            c.paint()
            img.set_from_surface(surf)
            return img
        if isinstance(spec, str):
            if spec.startswith("/") and os.path.isfile(spec):
                img.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_size(spec, px, px))
            else:
                img.set_from_icon_name(spec or "application-x-executable", Gtk.IconSize.DND)
        elif spec is not None:
            img.set_from_gicon(spec, Gtk.IconSize.DND)
        else:
            img.set_from_icon_name("application-x-executable", Gtk.IconSize.DND)
    except Exception:
        img.set_from_icon_name("application-x-executable", Gtk.IconSize.DND)
    img.set_pixel_size(px)
    return img


# ============================================================
# 5. LAYANAN JENDELA AKTIF (xprop/EWMH, aman di thread)
# ============================================================
_WM_ICON_CACHE = {}
_PROP_RE = re.compile(r"^([A-Za-z0-9_]+)(?:\([^)]*\))?\s*(?:=|:)\s*(.*)$")


def _xprop(args, timeout: float = 1.5) -> str:
    """Menjalankan xprop dengan locale UTF-8 agar judul jendela terbaca benar."""
    env = os.environ.copy()
    env["LC_ALL"] = "C.UTF-8"
    try:
        r = subprocess.run(
            ["xprop"] + list(args), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=timeout, text=True, errors="replace", env=env,
        )
        return r.stdout
    except Exception:
        return ""


def parse_xprop(text: str) -> dict:
    """Mem-parse output xprop menjadi dict {PROPERTI: nilai-mentah}."""
    props, cur = {}, None
    for line in text.splitlines():
        if line[:1] in (" ", "\t"):
            if cur:
                props[cur] += " " + line.strip()
            continue
        m = _PROP_RE.match(line)
        if m:
            cur = m.group(1)
            props[cur] = m.group(2).strip()
    return props


def _pv(props: dict, key: str):
    """Nilai properti xprop, atau None bila tidak ada ('not found')."""
    v = props.get(key)
    if v is None:
        return None
    if v.lower().startswith("not found") or v.lower().startswith("no such"):
        return None
    return v


def _unquote(v) -> str:
    v = (v or "").strip()
    if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
        v = v[1:-1]
    return v.replace('\\"', '"')


def _hex_ids(v) -> list:
    return re.findall(r"0x[0-9a-fA-F]+", v or "")


def _best_wm_icon_surface(nums: list):
    """Memilih ikon terbaik dari data _NET_WM_ICON (ARGB non-premultiplied) -> cairo surface."""
    icons, i = [], 0
    while i + 2 <= len(nums):
        w, h = nums[i], nums[i + 1]
        n = w * h
        if w <= 0 or h <= 0 or w > 512 or h > 512 or i + 2 + n > len(nums):
            break
        icons.append((w, h, i + 2))
        i += 2 + n
    if not icons:
        return None
    big = [ic for ic in icons if ic[0] >= 32]
    w, h, off = min(big, key=lambda ic: ic[0]) if big else max(icons, key=lambda ic: ic[0])
    buf = array.array("I")
    for p in nums[off:off + w * h]:
        a = (p >> 24) & 255
        if a == 255:
            buf.append(p & 0xFFFFFFFF)
        elif a == 0:
            buf.append(0)
        else:
            r = ((p >> 16) & 255) * a // 255
            g = ((p >> 8) & 255) * a // 255
            b = (p & 255) * a // 255
            buf.append((a << 24) | (r << 16) | (g << 8) | b)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    surf.flush()
    data = surf.get_data()
    raw = buf.tobytes()
    data[0:len(raw)] = raw
    surf.mark_dirty()
    return surf


def fetch_wm_icon(wid: str, xid: int, cls: str):
    """Mengambil ikon bawaan jendela (_NET_WM_ICON) sebagai cadangan; hasil di-cache."""
    key = (xid, cls)
    if key in _WM_ICON_CACHE:
        return _WM_ICON_CACHE[key]
    surf = None
    out = _xprop(["-id", wid, "_NET_WM_ICON"], timeout=2.5)
    m = re.search(r"_NET_WM_ICON\([^)]*\)\s*=\s*(.*)", out, re.S)
    if m:
        try:
            surf = _best_wm_icon_surface([int(x) for x in re.findall(r"\d+", m.group(1))])
        except Exception:
            surf = None
    if len(_WM_ICON_CACHE) > 200:
        _WM_ICON_CACHE.clear()
    _WM_ICON_CACHE[key] = surf
    return surf


def _fetch_windows_xprop(own_pid: int):
    """Daftar jendela via EWMH (_NET_CLIENT_LIST_STACKING) + xprop. None jika WM tak mendukung."""
    root = parse_xprop(_xprop(["-root", "_NET_CLIENT_LIST_STACKING", "_NET_CLIENT_LIST",
                               "_NET_ACTIVE_WINDOW"]))
    ids = _hex_ids(_pv(root, "_NET_CLIENT_LIST_STACKING")) or _hex_ids(_pv(root, "_NET_CLIENT_LIST"))
    if not ids:
        return None
    act = _hex_ids(_pv(root, "_NET_ACTIVE_WINDOW"))
    active_xid = int(act[0], 16) if act else 0
    wins = []
    for wid in reversed(ids):               # teratas di stacking = paling baru dipakai
        if len(wins) >= 16:
            break
        props = parse_xprop(_xprop([
            "-id", wid, "_NET_WM_NAME", "WM_NAME", "WM_CLASS", "_NET_WM_WINDOW_TYPE",
            "_NET_WM_STATE", "_NET_WM_PID",
        ], timeout=1.2))
        if not props:
            continue
        types = set(re.findall(r"_NET_WM_WINDOW_TYPE_(\w+)", _pv(props, "_NET_WM_WINDOW_TYPE") or ""))
        states = set(re.findall(r"_NET_WM_STATE_(\w+)", _pv(props, "_NET_WM_STATE") or ""))
        if types & SKIP_WIN_TYPES or "SKIP_TASKBAR" in states:
            continue
        pid_m = re.search(r"\d+", _pv(props, "_NET_WM_PID") or "")
        pid = int(pid_m.group(0)) if pid_m else 0
        if pid and pid == own_pid:
            continue
        cls_parts = re.findall(r'"([^"]*)"', _pv(props, "WM_CLASS") or "")
        inst = cls_parts[0] if cls_parts else ""
        cls = cls_parts[1] if len(cls_parts) > 1 else inst
        if cls.lower() in SHELL_WM_CLASSES or inst.lower() in SHELL_WM_CLASSES:
            continue
        title = _unquote(_pv(props, "_NET_WM_NAME") or _pv(props, "WM_NAME") or "")
        xid = int(wid, 16)
        wins.append({
            "id": wid, "xid": xid, "class": cls, "instance": inst, "title": title.strip(),
            "pid": pid, "minimized": "HIDDEN" in states, "active": xid == active_xid,
        })
    for w in wins:                           # ikon cadangan dari jendela sendiri
        fetch_wm_icon(w["id"], w["xid"], w["class"])
    wins.sort(key=lambda w: 0 if w["active"] else 1)   # sort stabil: yang aktif paling depan
    return wins


def _fetch_windows_wmctrl(own_pid: int):
    """Cadangan: daftar jendela via 'wmctrl -lpx' (judul kosong tetap terbaca)."""
    out = run_cmd("wmctrl -lpx 2>/dev/null", timeout=1.5)
    wins = []
    act = _hex_ids(_pv(parse_xprop(_xprop(["-root", "_NET_ACTIVE_WINDOW"])), "_NET_ACTIVE_WINDOW"))
    active_xid = int(act[0], 16) if act else 0
    for line in out.splitlines():
        parts = line.split(None, 5)
        if len(parts) < 5:
            continue
        wid, desk, pid_s, wmcls, _host = parts[:5]
        title = parts[5].strip() if len(parts) > 5 else ""
        pid = int(pid_s) if pid_s.isdigit() else 0
        inst, _, cls = wmcls.partition(".")
        cls = cls or inst
        if (pid and pid == own_pid) or cls.lower() in SHELL_WM_CLASSES or inst.lower() in SHELL_WM_CLASSES:
            continue
        if desk == "-1" and not title:
            continue
        try:
            xid = int(wid, 16)
        except ValueError:
            continue
        wins.append({"id": wid, "xid": xid, "class": cls, "instance": inst, "title": title,
                     "pid": pid, "minimized": False, "active": xid == active_xid})
    wins.reverse()
    wins.sort(key=lambda w: 0 if w["active"] else 1)
    return wins[:16]


def fetch_windows(own_pid: int):
    """Mengambil daftar jendela. None = alat (xprop/wmctrl) tidak tersedia."""
    if shutil.which("xprop"):
        wins = _fetch_windows_xprop(own_pid)
        if wins is not None:
            return wins
    if shutil.which("wmctrl"):
        return _fetch_windows_wmctrl(own_pid)
    return None


class WindowService:
    """Mengambil daftar jendela di thread terpisah agar UI tidak pernah membeku."""

    def __init__(self, appindex: AppIndex):
        self.appindex = appindex
        self.wins = []
        self.busy = False
        self.error = ""
        self.loaded = False
        self.updated = 0.0

    def refresh_async(self, on_done=None):
        """Memulai pengambilan daftar jendela di latar belakang."""
        if self.busy:
            return
        self.busy = True
        pid = os.getpid()

        def work():
            try:
                res = fetch_windows(pid)
            except Exception:
                res = []
            GLib.idle_add(self._done, res, on_done)

        threading.Thread(target=work, daemon=True).start()

    def _done(self, result, on_done):
        self.busy = False
        if result is None:
            self.error, self.wins = "tools", []
        else:
            self.error = ""
            for w in result:
                self._enrich(w)
            self.wins = result
        self.loaded = True
        self.updated = time.monotonic()
        if on_done:
            on_done()
        return False

    def _enrich(self, w: dict):
        app = self.appindex.match(w["class"], w["instance"])
        w["app"] = app
        w["app_name"] = app["name"] if app else (w["class"][:1].upper() + w["class"][1:] if w["class"] else "Aplikasi")
        if not w["title"]:
            w["title"] = w["app_name"]

    def refresh_blocking_if_empty(self):
        """Dipakai sekali saat butuh data langsung (mis. Search tanpa cache)."""
        if not self.loaded and not self.busy:
            res = fetch_windows(os.getpid())
            self._done(res if res is not None else None, None)


def resolve_window_icon(w: dict):
    """Menentukan sumber ikon terbaik untuk jendela: ikon aplikasi > tema > ikon jendela > None."""
    if "_icon" in w:
        return w["_icon"]
    spec = None
    app = w.get("app")
    if app is not None and app.get("icon") is not None:
        if icon_surface(app["icon"], 32) is not None:
            spec = app["icon"]
    if spec is None:
        for nm in (w["class"], w["instance"], w["class"].lower(), w["instance"].lower(),
                   w["class"].lower().replace(" ", "-")):
            if nm and theme_has_icon(nm):
                spec = nm
                break
    if spec is None:
        spec = _WM_ICON_CACHE.get((w["xid"], w["class"]))
    w["_icon"] = spec
    return spec


def guess_icon(wm_class: str) -> str:
    """Ikon vektor cadangan berdasarkan nama class jendela."""
    c = wm_class.lower()
    if any(k in c for k in ("term", "alacritty", "kitty", "konsole")):
        return "term"
    if any(k in c for k in ("firefox", "chrom", "brave", "edge", "browser", "navigator")):
        return "globe"
    if any(k in c for k in ("thunar", "nautilus", "dolphin", "files", "nemo", "pcmanfm")):
        return "folder"
    if any(k in c for k in ("code", "xed", "mousepad", "vim", "editor", "kate", "gedit")):
        return "doc"
    if "setting" in c:
        return "gear"
    return "app"


def focus_window(wid: str):
    """Memfokuskan jendela (juga membuka dari minimize)."""
    q = shlex.quote(wid)
    spawn_detached(f"wmctrl -i -a {q} 2>/dev/null || xdotool windowactivate {q} 2>/dev/null")


def close_window(wid: str):
    """Menutup jendela dengan sopan lewat EWMH."""
    spawn_detached(f"wmctrl -i -c {shlex.quote(wid)} 2>/dev/null")


def pin_spec_from_window(w: dict) -> dict:
    """Membuat entri pin dari jendela yang sedang berjalan."""
    app = w.get("app")
    if app is not None:
        return pin_spec_from_app(app)
    cmd = ""
    try:
        raw = Path(f"/proc/{w['pid']}/cmdline").read_bytes().split(b"\0")
        argv = [a.decode("utf-8", "replace") for a in raw if a]
        if argv:
            cmd = " ".join(shlex.quote(a) for a in argv) + " &"
    except Exception:
        pass
    if not cmd:
        cmd = (w["instance"] or w["class"]).lower() + " &"
    icon = w["class"].lower() if theme_has_icon(w["class"].lower()) else guess_icon(w["class"])
    return {"label": _clean_field(w["app_name"]), "icon": icon, "cmd": cmd}


# ============================================================
# 6. PENCARIAN FILE / FOLDER / KALKULATOR
# ============================================================
def match_score(q: str, text: str):
    """Skor kecocokan (kecil = lebih baik). q sudah lowercase. None jika tak cocok."""
    t = text.lower()
    if t == q:
        return 0
    if t.startswith(q):
        return 1
    if re.search(r"(?:^|[\s._\-/])" + re.escape(q), t):
        return 2
    if q in t:
        return 3
    toks = q.split()
    if len(toks) > 1 and all(tk in t for tk in toks):
        return 4
    return None


def _run_capture(argv, timeout: float, holder: dict = None) -> str:
    """Menjalankan proses dengan batas waktu; output parsial tetap diambil bila timeout."""
    try:
        proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                stdin=subprocess.DEVNULL, text=True, errors="replace")
    except Exception:
        return ""
    if holder is not None:
        holder["proc"] = proc
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, _ = proc.communicate()
    except Exception:
        out = ""
    return out or ""


def search_files(query: str, holder: dict, max_files: int = 24, max_dirs: int = 10):
    """Mencari file & folder: plocate/locate (cepat) + fd/find (segar). Mengembalikan (dirs, files)."""
    q = re.sub(r"[*?\[\]\\]", "", query.strip())
    if len(q) < 2:
        return [], []
    q_low = q.lower()
    roots = [r for r in SEARCH_ROOTS if os.path.isdir(r)]
    allow_hidden = q.startswith(".")
    cands, seen = [], set()

    def add(path: str):
        path = path.strip()
        if not path or path in seen:
            return
        name = os.path.basename(path.rstrip("/"))
        if q_low not in name.lower():
            return
        parts = path.split("/")
        if any(p in NOISE_DIR_NAMES for p in parts):
            return
        if not allow_hidden and any(p.startswith(".") and p not in ("", ".", "..") for p in parts):
            return
        seen.add(path)
        cands.append(path)

    loc = shutil.which("plocate") or shutil.which("locate")
    if loc:
        for root in roots:
            out = _run_capture([loc, "-i", "-l", "1500", "--", f"{root.rstrip('/')}/*{q}*"], 1.5, holder)
            for ln in out.splitlines():
                add(ln)
    if len(cands) < max_files:
        fd = shutil.which("fd") or shutil.which("fdfind")
        if fd:
            argv = [fd, "-F", "-i", "-a", "--no-ignore", "-d", "8", "-E", "node_modules",
                    "-E", "__pycache__", "-E", "site-packages"]
            if allow_hidden:
                argv.append("-H")
            out = _run_capture(argv + ["--", q] + roots, 2.5, holder)
            for ln in out.splitlines()[:1500]:
                add(ln)
        else:
            esc = re.sub(r"([*?\[\]\\])", r"\\\1", q)
            for root in roots:
                argv = ["find", root, "-maxdepth", "7", "(", "-name", ".*", "-o", "-name", "node_modules",
                        "-o", "-name", "__pycache__", "-o", "-name", "site-packages", ")", "-prune",
                        "-o", "-iname", f"*{esc}*", "-print"]
                if allow_hidden:
                    argv = ["find", root, "-maxdepth", "7", "-iname", f"*{esc}*", "-print"]
                out = _run_capture(argv, 2.0, holder)
                for ln in out.splitlines()[:800]:
                    add(ln)

    def rank(p: str):
        name = os.path.basename(p.rstrip("/")).lower()
        sc = match_score(q_low, name)
        sc = 5 if sc is None else sc
        return (sc, p.count("/"), len(name), name)

    cands.sort(key=rank)
    dirs, files = [], []
    for p in cands[:160]:
        if os.path.isdir(p):
            if len(dirs) < max_dirs:
                dirs.append(p)
        elif os.path.exists(p):
            if len(files) < max_files:
                files.append(p)
        if len(dirs) >= max_dirs and len(files) >= max_files:
            break
    return dirs, files


_CALC_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
    ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def _calc_eval(node):
    if isinstance(node, ast.Expression):
        return _calc_eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _CALC_OPS:
        a, b = _calc_eval(node.left), _calc_eval(node.right)
        if isinstance(node.op, ast.Pow) and (abs(b) > 200 or abs(a) > 1e9):
            raise ValueError("pow too large")
        return _CALC_OPS[type(node.op)](a, b)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _CALC_OPS:
        return _CALC_OPS[type(node.op)](_calc_eval(node.operand))
    raise ValueError("unsupported")


def safe_calc(text: str):
    """Menghitung ekspresi matematika sederhana dengan aman. Mengembalikan string hasil atau None."""
    s = text.strip()
    if not re.fullmatch(r"[\d\s+\-*/().,%^xX]+", s) or not re.search(r"\d", s) or not re.search(r"[+\-*/%^xX]", s.lstrip("-+")):
        return None
    expr = s.replace(",", ".").replace("^", "**").replace("x", "*").replace("X", "*")
    expr = re.sub(r"(\d+(?:\.\d+)?)\s*%", r"(\1/100)", expr)
    try:
        val = _calc_eval(ast.parse(expr, mode="eval"))
    except Exception:
        return None
    if isinstance(val, float):
        if math.isnan(val) or math.isinf(val):
            return None
        if val == int(val) and abs(val) < 1e15:
            return str(int(val))
        return f"{val:.10g}"
    return str(val)


# ============================================================
# 7. HELPER GAMBAR CAIRO, IKON VEKTOR, API & MATA POKO
# ============================================================
def set_color(cr: cairo.Context, rgb, alpha: float = 1.0):
    """Mengatur warna sumber Cairo dari tuple RGB dan alpha."""
    cr.set_source_rgba(rgb[0], rgb[1], rgb[2], alpha)


def rounded_rect(cr: cairo.Context, x: float, y: float, w: float, h: float, r: float):
    """Membentuk path persegi panjang bersudut membulat."""
    if w <= 0 or h <= 0:
        return
    r = min(r, w / 2.0, h / 2.0)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2.0, 0.0)
    cr.arc(x + w - r, y + h - r, r, 0.0, math.pi / 2.0)
    cr.arc(x + r, y + h - r, r, math.pi / 2.0, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def ellipse_path(cr: cairo.Context, cx: float, cy: float, rx: float, ry: float, rot: float = 0.0):
    """Membentuk path elips (opsional diputar) tanpa mengubah lebar garis."""
    cr.save()
    cr.translate(cx, cy)
    cr.rotate(rot)
    cr.scale(max(rx, 0.01), max(ry, 0.01))
    cr.new_sub_path()
    cr.arc(0, 0, 1.0, 0, 2 * math.pi)
    cr.restore()


def draw_text(cr: cairo.Context, text: str, x: float, y: float, size: float = 10,
              color=(1, 1, 1), alpha: float = 1.0, bold: bool = False, align: str = "left"):
    """Menggambar teks Cairo dengan dukungan perataan."""
    weight = cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL
    cr.select_font_face(FONT_FAMILY, cairo.FONT_SLANT_NORMAL, weight)
    cr.set_font_size(size)
    ext = cr.text_extents(str(text))
    if align == "center":
        x -= ext.x_advance / 2.0
    elif align == "right":
        x -= ext.x_advance
    set_color(cr, color, alpha)
    cr.move_to(x, y)
    cr.show_text(str(text))
    return ext.x_advance


def text_width(cr: cairo.Context, text: str, size: float, bold: bool = False) -> float:
    """Mengukur lebar teks (advance) dengan font dock."""
    cr.select_font_face(FONT_FAMILY, cairo.FONT_SLANT_NORMAL,
                        cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    cr.set_font_size(size)
    return cr.text_extents(str(text)).x_advance


def ellipsize(cr, text: str, size: float, max_w: float, bold: bool = False) -> str:
    """Memotong teks dengan '...' agar muat dalam lebar tertentu."""
    if text_width(cr, text, size, bold) <= max_w:
        return text
    while len(text) > 1 and text_width(cr, text + "...", size, bold) > max_w:
        text = text[:-1]
    return text + "..."


# ------------------------------------------------------------
# 7a. MESIN SVG MINI: path data SVG -> path Cairo (ringan, tanpa file gambar / font emoji)
# ------------------------------------------------------------
_SVG_TOKEN = re.compile(r"[MmLlHhVvCcSsQqZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
_SVG_ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "Z": 0}
_SVG_PARSE_CACHE = {}


def svg_parse(d: str) -> list:
    """Mem-parse path data SVG (M L H V C S Q Z, absolut & relatif) menjadi operasi absolut."""
    if d in _SVG_PARSE_CACHE:
        return _SVG_PARSE_CACHE[d]
    toks = _SVG_TOKEN.findall(d)
    ops, i = [], 0
    cx = cy = sx = sy = 0.0
    lcx = lcy = None       # kontrol terakhir (untuk S)
    cmd = ""
    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]
            i += 1
            if cmd in "Zz":
                ops.append(("Z",))
                cx, cy = sx, sy
                lcx = lcy = None
                continue
        up = cmd.upper()
        n = _SVG_ARGS.get(up)
        if n is None or i + n > len(toks):
            break
        a = [float(x) for x in toks[i:i + n]]
        i += n
        rel = cmd.islower()
        if up == "M":
            x, y = (cx + a[0], cy + a[1]) if rel else (a[0], a[1])
            ops.append(("M", x, y))
            cx, cy, sx, sy = x, y, x, y
            cmd = "l" if rel else "L"
            lcx = lcy = None
        elif up == "L":
            x, y = (cx + a[0], cy + a[1]) if rel else (a[0], a[1])
            ops.append(("L", x, y))
            cx, cy = x, y
            lcx = lcy = None
        elif up == "H":
            x = cx + a[0] if rel else a[0]
            ops.append(("L", x, cy))
            cx = x
            lcx = lcy = None
        elif up == "V":
            y = cy + a[0] if rel else a[0]
            ops.append(("L", cx, y))
            cy = y
            lcx = lcy = None
        elif up == "C":
            o = (cx, cy) if rel else (0.0, 0.0)
            x1, y1, x2, y2, x, y = a[0] + o[0], a[1] + o[1], a[2] + o[0], a[3] + o[1], a[4] + o[0], a[5] + o[1]
            ops.append(("C", x1, y1, x2, y2, x, y))
            lcx, lcy, cx, cy = x2, y2, x, y
        elif up == "S":
            o = (cx, cy) if rel else (0.0, 0.0)
            x1, y1 = (2 * cx - lcx, 2 * cy - lcy) if lcx is not None else (cx, cy)
            x2, y2, x, y = a[0] + o[0], a[1] + o[1], a[2] + o[0], a[3] + o[1]
            ops.append(("C", x1, y1, x2, y2, x, y))
            lcx, lcy, cx, cy = x2, y2, x, y
        elif up == "Q":
            o = (cx, cy) if rel else (0.0, 0.0)
            qx, qy, x, y = a[0] + o[0], a[1] + o[1], a[2] + o[0], a[3] + o[1]
            ops.append(("C", cx + 2.0 / 3.0 * (qx - cx), cy + 2.0 / 3.0 * (qy - cy),
                        x + 2.0 / 3.0 * (qx - x), y + 2.0 / 3.0 * (qy - y), x, y))
            lcx = lcy = None
            cx, cy = x, y
    _SVG_PARSE_CACHE[d] = ops
    return ops


def svg_path(cr, d: str):
    """Menambahkan path data SVG ke konteks Cairo (belum di-fill / stroke)."""
    for op in svg_parse(d):
        k = op[0]
        if k == "M":
            cr.move_to(op[1], op[2])
        elif k == "L":
            cr.line_to(op[1], op[2])
        elif k == "C":
            cr.curve_to(*op[1:])
        else:
            cr.close_path()


_K = 0.5523


def svg_ellipse(cx, cy, rx, ry, rot=0.0) -> str:
    """Membuat path data SVG untuk elips (4 kurva bezier), opsional diputar."""
    pts = [(1, 0), (1, _K), (_K, 1), (0, 1), (-_K, 1), (-1, _K), (-1, 0), (-1, -_K), (-_K, -1),
           (0, -1), (_K, -1), (1, -_K), (1, 0)]
    cs, sn = math.cos(rot), math.sin(rot)

    def tr(p):
        x, y = p[0] * rx, p[1] * ry
        return f"{cx + x * cs - y * sn:.2f} {cy + x * sn + y * cs:.2f}"

    d = f"M{tr(pts[0])}"
    for i in range(1, 13, 3):
        d += f"C{tr(pts[i])} {tr(pts[i + 1])} {tr(pts[i + 2])}"
    return d + "Z"


def svg_rrect(x, y, w, h, r) -> str:
    """Path data SVG persegi panjang bersudut membulat."""
    k = r * (1 - _K)
    return (f"M{x + r:.2f} {y:.2f}H{x + w - r:.2f}C{x + w - k:.2f} {y:.2f} {x + w:.2f} {y + k:.2f} {x + w:.2f} {y + r:.2f}"
            f"V{y + h - r:.2f}C{x + w:.2f} {y + h - k:.2f} {x + w - k:.2f} {y + h:.2f} {x + w - r:.2f} {y + h:.2f}"
            f"H{x + r:.2f}C{x + k:.2f} {y + h:.2f} {x:.2f} {y + h - k:.2f} {x:.2f} {y + h - r:.2f}"
            f"V{y + r:.2f}C{x:.2f} {y + k:.2f} {x + k:.2f} {y:.2f} {x + r:.2f} {y:.2f}Z")


def _star_d() -> str:
    pts = []
    for i in range(10):
        ang = -math.pi / 2.0 + i * (math.pi / 5.0)
        rad = 9.4 if i % 2 == 0 else 4.2
        pts.append(f"{12 + math.cos(ang) * rad:.2f} {12 + math.sin(ang) * rad:.2f}")
    return "M" + "L".join(pts) + "Z"


def _gear_d() -> str:
    d = ""
    for i in range(8):
        a = i * math.pi / 4.0
        d += f"M{12 + math.cos(a) * 7.0:.2f} {12 + math.sin(a) * 7.0:.2f}L{12 + math.cos(a) * 10.2:.2f} {12 + math.sin(a) * 10.2:.2f}"
    return d


# Ikon 24x24: daftar (path, mode). Mode: s = garis warna utama, a = garis aksen, f = isi utama, fa = isi aksen.
SVG_ICONS = {
    "paw": [
        (svg_ellipse(12, 17.4, 5.4, 4.0), "f"), (svg_ellipse(8.4, 15.4, 2.7, 2.5), "f"),
        (svg_ellipse(15.6, 15.4, 2.7, 2.5), "f"),
        (svg_ellipse(8.0, 5.4, 2.3, 3.2, -0.15), "f"), (svg_ellipse(16.0, 5.4, 2.3, 3.2, 0.15), "f"),
        (svg_ellipse(2.9, 10.4, 2.0, 2.9, -0.45), "f"), (svg_ellipse(21.1, 10.4, 2.0, 2.9, 0.45), "f"),
    ],
    "home": [("M3 12L12 4L21 12M6 10.5V20H18V10.5", "s")],
    "recent": [(svg_rrect(3.2, 4.5, 11.5, 9.5, 2.2), "s"), (svg_rrect(9.3, 10, 11.5, 9.5, 2.2), "a")],
    "star": [(_star_d(), "s")],
    "folder": [("M3 7H10L12 9.6H21V19H3Z", "s")],
    "globe": [(svg_ellipse(12, 12, 9, 9), "s"), ("M3 12H21", "s"), (svg_ellipse(12, 12, 4.3, 9), "s")],
    "term": [(svg_rrect(3, 5, 18, 14, 3), "s"), ("M7.5 10L11 12.5L7.5 15M13 15.5H17", "a")],
    "doc": [(svg_rrect(5, 3, 14, 18, 2.6), "s"), ("M8.6 9H15.4M8.6 13H15.4M8.6 17H12.6", "s")],
    "gear": [(svg_ellipse(12, 12, 4.2, 4.2), "s"), (_gear_d(), "s")],
    "search": [(svg_ellipse(10.5, 10.5, 6.4, 6.4), "s"), ("M15.4 15.4L21 21", "a")],
    "bolt": [("M13.2 2.5L5 13.6H11.6L10.6 21.5L19 10.2H12.6Z", "s")],
    "computer": [(svg_rrect(3, 4, 18, 12, 2.2), "s"), ("M12 16V19.6M8 20H16", "a")],
    "calc": [(svg_rrect(5, 3, 14, 18, 2.6), "s"), (svg_rrect(8, 6, 8, 3.6, 1.0), "a"),
             ("M9 13.4H9.01M12 13.4H12.01M15 13.4H15.01M9 17H9.01M12 17H12.01M15 17H15.01", "s")],
    "plus": [("M12 5V19M5 12H19", "s")],
    "close": [("M6 6L18 18M18 6L6 18", "s")],
    "check": [("M5 12.5L10 17.5L19 7", "s")],
    "app": [(svg_rrect(4, 4, 16, 16, 4.5), "s"), (svg_ellipse(12, 12, 2.6, 2.6), "fa")],
}
_ZZZ_PATH = "M3 4H11L3 13H11"      # huruf 'z' vektor untuk efek ngantuk


def draw_icon(cr: cairo.Context, name: str, cx: float, cy: float, size: float, fg, ac, alpha: float = 1.0):
    """Menggambar ikon SVG custom (viewBox 24) berpusat di (cx, cy) dengan lebar ~ size."""
    spec = SVG_ICONS.get(name) or SVG_ICONS["app"]
    sc = size * 0.80 / 24.0
    cr.save()
    cr.translate(cx, cy)
    cr.scale(sc, sc)
    cr.translate(-12, -12)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.set_line_width(max(1.5, size * 0.105) / sc)
    for d, mode in spec:
        svg_path(cr, d)
        set_color(cr, ac if "a" in mode else fg, alpha)
        if mode.startswith("f"):
            cr.fill()
        else:
            cr.stroke()
    cr.restore()


# ------------------------------------------------------------
# 7b. API SVG & MATA ROBOT KUCING PEMALAS
# ------------------------------------------------------------
FLAME_OUTER = ("M0 .5C-.343 .5 -.383 .12 -.198 -.14C-.145 -.26 -.026 -.30 0 -.5"
               "C.066 -.28 .383 -.12 .343 .16C.33 .38 .198 .5 0 .5Z")


def draw_flame(cr, cx, cy, h, now, alpha=1.0, seed=0.0):
    """Api SVG beranimasi (miring-bergoyang & berkedip) berpusat di (cx, cy), setinggi h."""
    flick = 1.0 + 0.07 * math.sin(now * 13.0 + seed) + 0.035 * math.sin(now * 7.1 + seed * 2.0)
    shear = (math.sin(now * 9.0 + seed) * 0.10 + math.sin(now * 5.3 + seed * 2.0) * 0.06)
    cr.save()
    cr.translate(cx, cy + h * (1.0 - flick) * 0.5)
    cr.scale(h * flick, h * flick)
    cr.transform(cairo.Matrix(1, 0, -shear, 1, 0.5 * shear, 0))
    g = cairo.LinearGradient(0, -0.5, 0, 0.5)
    g.add_color_stop_rgba(0.0, 0.96, 0.22, 0.08, alpha)
    g.add_color_stop_rgba(1.0, 1.0, 0.62, 0.12, alpha)
    svg_path(cr, FLAME_OUTER)
    cr.set_source(g)
    cr.fill()
    cr.save()
    cr.translate(0, 0.21)
    cr.scale(0.56, 0.58)
    g2 = cairo.LinearGradient(0, -0.5, 0, 0.5)
    g2.add_color_stop_rgba(0.0, 1.0, 0.82, 0.28, alpha)
    g2.add_color_stop_rgba(1.0, 1.0, 0.97, 0.70, alpha)
    svg_path(cr, FLAME_OUTER)
    cr.set_source(g2)
    cr.fill()
    cr.restore()
    cr.restore()


# Layar mata robot-kucing: sudut luar runcing & miring ke dalam (bentuk mata kucing), sudut bawah membulat.
EYE_SHAPE = "M-12 -11L8 -6.5C10.5 -6 12 -4 12 -1.5L12 6C12 9 10 11 7 11L-7 11C-10 11 -12 9 -12 6Z"
EYE_SLIT = "M0 -8.6C3.9 -4.6 3.9 4.6 0 8.6C-3.9 4.6 -3.9 -4.6 0 -8.6Z"       # pupil celah kucing


def sleepy_lid(now: float) -> float:
    """Tinggi kelopak mata ngantuk (0=terbuka, 1=tertutup): menunduk pelan lalu tersentak bangun."""
    ph = (now % 4.2) / 4.2
    if ph < 0.78:
        e = ph / 0.78
        return 0.50 + 0.38 * (e * e * (3 - 2 * e))
    return 0.88 - 0.38 * ((ph - 0.78) / 0.22)


def draw_poko_head(cr, cx, cy, w, blink=0.0, look=(0.0, 0.0), mood="idle", alpha=1.0, eye=(0.98, 0.99, 0.99)):
    """Kepala PoKo (dari PoKo-Mascot.svg), dipusatkan di (cx, cy) selebar w piksel."""
    def path(start, *curves):
        cr.new_path()
        cr.move_to(*start)
        for c in curves:
            if len(c) == 2:
                cr.line_to(*c)
            else:
                cr.curve_to(*c)
        cr.close_path()

    def fill(rgb):
        cr.set_source_rgba(rgb[0], rgb[1], rgb[2], alpha)
        cr.fill()

    cr.save()
    cr.translate(cx, cy)
    cr.scale(w / 908.0, w / 908.0)
    cr.translate(-500.0, -478.0)
    path((62, 635), (72, 708, 130, 776, 232, 803), (325, 819, 675, 819, 768, 803),
         (870, 776, 928, 708, 938, 635), (900, 600), (100, 600))
    fill((0.37, 0.07, 0.14))
    path((296, 152), (268, 152, 242, 202, 208, 288), (194, 324, 180, 343, 155, 358),
         (90, 398, 46, 470, 46, 568), (46, 672, 110, 755, 232, 782), (325, 798, 675, 798, 768, 782),
         (890, 755, 954, 672, 954, 568), (954, 470, 910, 398, 845, 358), (820, 343, 806, 324, 792, 288),
         (758, 202, 732, 152, 704, 152), (680, 152, 650, 208, 610, 266), (586, 300, 562, 308, 530, 308),
         (470, 308), (438, 308, 414, 300, 390, 266), (350, 208, 320, 152, 296, 152))
    cr.set_source_rgba(0.49, 0.11, 0.21, alpha)
    cr.fill_preserve()
    cr.set_source_rgba(0.95, 0.66, 0.72, 0.45 * alpha)  # garis tepi agar terbaca di latar gelap
    cr.set_line_width(14)
    cr.stroke()
    for m in (lambda x: x, lambda x: 1000 - x):
        path((m(218), 324), (m(232), 285, m(265), 238, m(302), 238),
             (m(338), 238, m(378), 282, m(415), 318), (m(385), 325, m(250), 326, m(218), 324))
        fill((0.35, 0.07, 0.14))
    path((255, 372), (745, 372), (842, 372, 908, 438, 908, 556), (908, 674, 842, 740, 745, 740),
         (255, 740), (158, 740, 92, 674, 92, 556), (92, 438, 158, 372, 255, 372))
    fill((0.14, 0.145, 0.155))

    for ex in (399.0, 601.0):
        cr.save()
        cr.translate(ex + look[0] * 900.0 / w, 557.0 + look[1] * 900.0 / w)
        if mood == "happy":
            cr.set_source_rgba(eye[0], eye[1], eye[2], alpha)
            cr.set_line_width(34)
            cr.set_line_cap(cairo.LINE_CAP_ROUND)
            cr.arc(0, 34, 52, math.pi * 1.12, math.pi * 1.88)
            cr.stroke()
        else:
            lid = {"sleepy": 0.22, "focus": 0.6}.get(mood, 1.0)
            cr.scale(1.0, max(0.1, lid * (1.0 - 0.9 * blink)))
            path((0, -81), (21, -81, 63, -12, 63, 31), (63, 61, 36, 81, 0, 81),
                 (-36, 81, -63, 61, -63, 31), (-63, -12, -21, -81, 0, -81))
            fill(eye)
        cr.restore()
    cr.restore()


def draw_cat_eyes(cr, cx, cy, fsz, t, mood, now, look, alpha, scale, disc_col):
    """Mata robot kucing pemalas. mood 'fire' = kelopak setengah turun + pupil api membara;
    mood 'sleepy' = kelopak shutter nyaris menutup + pupil celah redup + LED standby."""
    u = 0.0156 * fsz * scale
    lw = max(1.3, 0.030 * fsz * scale) / u
    for side in (-1, 1):
        cr.save()
        cr.translate(cx + side * 14.2 * u, cy)
        cr.scale(-side * u, u)
        lx, ly = -side * look[0] / u, look[1] / u
        # layar mata
        svg_path(cr, EYE_SHAPE)
        set_color(cr, t["bg"], alpha)
        cr.fill_preserve()
        cr.save()
        cr.clip()
        if mood == "fire":
            ph = now % 4.3
            lid = 0.30 if ph < 4.12 else 0.30 + 0.70 * max(0.0, 1.0 - abs(ph - 4.21) / 0.09)
            glow = cairo.RadialGradient(lx, 3.0 + ly, 0, lx, 3.0 + ly, 14)
            glow.add_color_stop_rgba(0.0, 1.0, 0.45, 0.10, 0.55 * alpha)
            glow.add_color_stop_rgba(1.0, 1.0, 0.30, 0.05, 0.0)
            cr.set_source(glow)
            cr.paint()
            draw_flame(cr, lx + 0.5, 3.4 + ly, 17.0, now, alpha, seed=side * 1.7)
        else:
            lid = sleepy_lid(now)
            cr.save()
            cr.translate(1.0, 3.0)
            cr.scale(1.0, 0.92)
            svg_path(cr, EYE_SLIT)
            cr.restore()
            set_color(cr, t["ac"], 0.80 * alpha)
            cr.fill()
        # garis scan robot (tipis, bergerak turun)
        sy = -11 + 22 * ((now * 0.55) % 1.0)
        set_color(cr, t["ac"], 0.20 * alpha)
        cr.rectangle(-15, sy, 30, 0.9)
        cr.fill()
        # kelopak shutter (lurus, sedikit miring: sisi luar lebih turun = malas)
        ly_ = -11 + 22 * lid
        cr.move_to(-20, -16)
        cr.line_to(20, -16)
        cr.line_to(20, ly_ - 1.3)
        cr.line_to(-20, ly_ + 1.5)
        cr.close_path()
        set_color(cr, disc_col, alpha)
        cr.fill()
        cr.move_to(-16, ly_ + 1.3)
        cr.line_to(16, ly_ - 1.2)
        set_color(cr, t["ac"], alpha)
        cr.set_line_width(lw * 1.2)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.stroke()
        cr.restore()
        # bingkai layar
        svg_path(cr, EYE_SHAPE)
        set_color(cr, t["ac"], alpha)
        cr.set_line_width(lw)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.stroke()
        # LED indikator di sudut luar bawah: api = menyala stabil, ngantuk = kedip lambat ala standby
        on = 1.0 if mood == "fire" else (0.25 + 0.75 * max(0.0, math.sin(now * 2.2)))
        led = t["ac"] if mood == "fire" else t["warn"]
        svg_path(cr, svg_ellipse(-8.0, 7.6, 1.2, 1.2))
        set_color(cr, led, alpha * on)
        cr.fill()
        cr.restore()


def draw_zzz(cr, ax, ay, fsz, t, now, alpha):
    """Tiga huruf 'z' vektor yang melayang naik dari mata saat PoKo ngantuk."""
    for i in range(3):
        ph = ((now * 0.45) + i / 3.0) % 1.0
        sz = fsz * (0.12 + 0.10 * ph)
        cr.save()
        cr.translate(ax + ph * fsz * 0.30 + i * 1.5, ay - ph * fsz * 0.55)
        sc = sz / 14.0
        cr.scale(sc, sc)
        cr.set_line_width(2.2)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        svg_path(cr, _ZZZ_PATH)
        set_color(cr, t["tx2"], alpha * math.sin(ph * math.pi))
        cr.stroke()
        cr.restore()


def svg_badge_image(name: str, px: int):
    """Gtk.Image berisi ikon SVG custom di atas lencana membulat (untuk hasil Search tanpa ikon sistem)."""
    t = _ICON_THEME or THEMES["poko"]
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, px, px)
    cr = cairo.Context(surf)
    rounded_rect(cr, 0, 0, px, px, px * 0.28)
    set_color(cr, t["sf2"])
    cr.fill()
    draw_icon(cr, name, px / 2.0, px / 2.0, px * 0.78, t["ac"], t["ac"])
    img = Gtk.Image()
    img.set_from_surface(surf)
    return img


def draw_app_icon(cr, spec, cx, cy, size, fallback, fg, ac, alpha: float = 1.0):
    """Menggambar ikon ASLI aplikasi (dari tema/ikon jendela); jatuh ke ikon vektor bila tak ada."""
    surf = None
    if isinstance(spec, cairo.Surface):
        surf = spec
    elif spec:
        surf = icon_surface(spec, int(round(size)))
    if surf is None:
        if fallback in SVG_ICONS:
            draw_icon(cr, fallback, cx, cy, size, fg, ac, alpha)
        else:
            draw_icon(cr, "app", cx, cy, size, fg, ac, alpha)
        return
    w, h = surf.get_width(), surf.get_height()
    sc = min(size / w, size / h)
    cr.save()
    cr.translate(cx - w * sc / 2.0, cy - h * sc / 2.0)
    cr.scale(sc, sc)
    cr.set_source_surface(surf, 0, 0)
    cr.get_source().set_filter(cairo.FILTER_BEST)
    cr.paint_with_alpha(alpha)
    cr.restore()


def draw_pin_icon(cr, fav: dict, cx, cy, size, fg, ac, alpha: float = 1.0):
    """Ikon sebuah pin: ikon vektor bawaan bila namanya dikenal, selain itu ikon tema sistem."""
    icon = fav.get("icon", "app")
    if icon in SVG_ICONS:
        draw_icon(cr, icon, cx, cy, size, fg, ac, alpha)
    else:
        draw_app_icon(cr, icon, cx, cy, size, "app", fg, ac, alpha)


def rect_overlap_area(a, b) -> float:
    """Luas irisan dua persegi panjang (x, y, w, h)."""
    ox = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    oy = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    return ox * oy if ox > 0 and oy > 0 else 0.0


# ============================================================
# 8. JENDELA BANTU (Quick Command & Search) — WIDGET GTK ASLI
# ============================================================
_CSS_TEMPLATE = """
window.pk-root { background-color: transparent; }
.pk-card { background-color: @bg@; border: 1px solid @ac@; border-radius: 16px; }
.pk-title { color: @tx@; font-weight: 800; font-size: 13px; }
.pk-sub { color: @tx2@; font-size: 10px; }
.pk-hint { color: @tx2@; font-size: 10px; }
.pk-status { color: @tx2@; font-size: 10px; font-weight: 700; }
.pk-entry, entry.pk-entry {
    background-image: none; background-color: @sf2@; color: @tx@; caret-color: @ac@;
    border: 1px solid transparent; border-radius: 11px; padding: 9px 12px;
    box-shadow: none; font-size: 13px; min-height: 0;
}
entry.pk-entry:focus { border-color: @ac@; }
entry.pk-entry selection, textview.pk-text text selection { background-color: @ac@; color: @onac@; }
textview.pk-text, textview.pk-text text { background-color: @sf2@; color: @tx@; }
textview.pk-text { border-radius: 11px; padding: 6px 8px; font-family: monospace; font-size: 12px; }
scrolledwindow.pk-scroll { background: transparent; border: none; border-radius: 11px; }
scrolledwindow.pk-scroll viewport { background: transparent; }
scrolledwindow.pk-box { background-color: @sf2@; border-radius: 11px; border: 1px solid transparent; }
scrolledwindow.pk-box:focus-within { border-color: @ac@; }
scrollbar { background: transparent; border: none; }
scrollbar slider { background-color: @ln40@; border-radius: 4px; min-width: 5px; min-height: 28px; border: none; }
button.pk-btn {
    background-image: none; background-color: @sf2@; color: @tx@; border: 1px solid transparent;
    border-radius: 10px; padding: 6px 14px; box-shadow: none; text-shadow: none; font-weight: 700; font-size: 12px;
}
button.pk-btn:hover { background-color: @ac25@; }
button.pk-btn:disabled { opacity: 0.45; }
button.pk-btn-primary { background-color: @ac@; color: @onac@; }
button.pk-btn-primary:hover { background-color: @ac@; opacity: 0.88; }
button.pk-btn-flat { background-color: transparent; padding: 2px 8px; }
button.pk-mini {
    background-image: none; background-color: @sf2@; color: @ac@; border: 1px solid @ac40@;
    border-radius: 8px; padding: 2px 8px; box-shadow: none; text-shadow: none; font-size: 10px; font-weight: 800; min-height: 0;
}
button.pk-mini:hover { background-color: @ac@; color: @onac@; }
list.pk-list, list.pk-list row { background-color: transparent; }
list.pk-list row { border-radius: 10px; margin: 1px 0; padding: 0; }
list.pk-list row:hover { background-color: @ac15@; }
list.pk-list row:selected { background-color: @ac@; }
list.pk-list row:selected .pk-name, list.pk-list row:selected .pk-sub { color: @onac@; }
.pk-name { color: @tx@; font-weight: 700; font-size: 12px; }
.pk-badge { background-color: @sf2@; color: @ac@; border-radius: 6px; padding: 1px 6px; font-size: 9px; font-weight: 800; }
list.pk-list row:selected .pk-badge { background-color: @onac25@; color: @onac@; }
list.pk-list row:selected button.pk-mini { background-color: @onac25@; color: @onac@; border-color: transparent; }
"""

_css_provider = None


def apply_theme_css(t: dict):
    """Memasang CSS GTK dari warna tema aktif agar jendela bantu senada dengan dock."""
    global _css_provider, _ICON_THEME
    _ICON_THEME = t
    def rgba(k, a=1.0):
        r, g, b = (int(round(v * 255)) for v in t[k])
        return f"rgba({r},{g},{b},{a})"
    css = _CSS_TEMPLATE
    tokens = {
        "@bg@": rgba("bg", 0.985), "@sf2@": rgba("sf2"), "@tx@": rgba("tx"), "@tx2@": rgba("tx2"),
        "@ac@": rgba("ac"), "@onac@": rgba("onac"), "@ac15@": rgba("ac", 0.15),
        "@ac25@": rgba("ac", 0.25), "@ac40@": rgba("ac", 0.40), "@ln40@": rgba("ln", 0.40),
        "@onac25@": rgba("onac", 0.22),
    }
    for k, v in tokens.items():
        css = css.replace(k, v)
    if _css_provider is None:
        _css_provider = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), _css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
    try:
        _css_provider.load_from_data(css.encode("utf-8"))
    except Exception as e:  # pragma: no cover
        print("CSS error:", e, file=sys.stderr)


class AuxWindow(Gtk.Window):
    """Dasar jendela bantu: transparan membulat, senada tema, menutup dengan Esc / kehilangan fokus."""

    def __init__(self, dock, width: int, height: int, autoclose: bool = True):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.dock = dock
        self.win_w, self.win_h = width, height
        self.autoclose = autoclose
        self._alive = True
        apply_theme_css(dock._theme())
        self.set_title("PockyRaa-Dock Panel")
        self.set_decorated(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_keep_above(True)
        self.set_resizable(False)
        self.set_size_request(width, height)
        self.set_default_size(width, height)
        self.set_app_paintable(True)
        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None:
            self.set_visual(visual)
        self.get_style_context().add_class("pk-root")
        self.card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.card.get_style_context().add_class("pk-card")
        self.card.set_margin_top(2)
        self.card.set_margin_bottom(2)
        self.card.set_margin_start(2)
        self.card.set_margin_end(2)
        for side in ("top", "bottom", "start", "end"):
            getattr(self.card, f"set_margin_{side}")(2)
        self.add(self.card)
        self.connect("key-press-event", self._on_key_base)
        self.connect("notify::is-active", self._on_active_changed)
        self.connect("destroy", self._on_destroy)

    def _on_destroy(self, *_):
        self._alive = False

    def _on_key_base(self, _w, event):
        if event.keyval == Gdk.KEY_Escape:
            self.destroy()
            return True
        return False

    def _on_active_changed(self, *_):
        if self.autoclose and not self.is_active():
            GLib.timeout_add(180, self._maybe_close)

    def _maybe_close(self):
        if self._alive and self.autoclose and not self.is_active() and not self.dock._menu_open:
            self.destroy()
        return False

    def show_near_dock(self):
        """Menampilkan jendela di dekat FAB (arah otomatis tidak menutupi kapsul)."""
        x, y = self.dock.aux_position(self.win_w, self.win_h)
        self.move(int(x), int(y))
        self.show_all()
        self.move(int(x), int(y))
        self.present_with_time(Gtk.get_current_event_time())


class ModeToggle(Gtk.DrawingArea):
    """Toggle pintar berbentuk pil dengan dua ikon: [komputer | browser]. Knob bergeser halus."""

    def __init__(self, dock, mode: str, on_change):
        super().__init__()
        self.dock = dock
        self.mode = mode
        self.on_change = on_change
        self.knob = 0.0 if mode == "computer" else 1.0
        self._anim = None
        self.set_size_request(104, 32)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.connect("draw", self._on_draw)
        self.connect("button-press-event", self._on_press)
        self.set_tooltip_text("Tab: ganti mode  |  Komputer = file, folder, aplikasi  |  Browser = Google")

    def set_mode(self, mode: str, notify: bool = True):
        """Mengganti mode dan menjalankan animasi knob."""
        if mode == self.mode:
            return
        self.mode = mode
        if self._anim is None:
            self._anim = GLib.timeout_add(16, self._step)
        if notify:
            self.on_change(mode)

    def _step(self):
        tgt = 0.0 if self.mode == "computer" else 1.0
        self.knob += (tgt - self.knob) * 0.32
        if abs(tgt - self.knob) < 0.01:
            self.knob = tgt
            self._anim = None
            self.queue_draw()
            return False
        self.queue_draw()
        return True

    def _on_press(self, _w, event):
        if event.button == 1:
            x = event.x
            self.set_mode("computer" if x < self.get_allocated_width() / 2 else "browser")
            return True
        return False

    def _on_draw(self, _w, cr):
        t = self.dock._theme()
        w, h = self.get_allocated_width(), self.get_allocated_height()
        rounded_rect(cr, 0.5, 0.5, w - 1, h - 1, h / 2.0)
        set_color(cr, t["sf2"])
        cr.fill_preserve()
        set_color(cr, t["ln"], 0.35)
        cr.set_line_width(1.0)
        cr.stroke()
        kw = w / 2.0 - 3
        kx = 3 + (w / 2.0 - 0.0) * self.knob - (3 * self.knob)
        rounded_rect(cr, kx, 3, kw, h - 6, (h - 6) / 2.0)
        set_color(cr, t["ac"])
        cr.fill()
        draw_icon(cr, "computer", w * 0.25, h / 2.0, h * 0.62,
                  t["onac"] if self.knob < 0.5 else t["tx2"], t["ac"])
        draw_icon(cr, "globe", w * 0.75, h / 2.0, h * 0.62,
                  t["onac"] if self.knob >= 0.5 else t["tx2"], t["ac"])
        return False


# ------------------------------------------------------------
# 8a. QUICK COMMAND
# ------------------------------------------------------------
class QuickCommandWindow(AuxWindow):
    """Textarea perintah: Run (Ctrl+Enter) menjalankan perintah & menampilkan output langsung."""

    def __init__(self, dock):
        super().__init__(dock, 470, 372, autoclose=False)
        self.proc = None
        self.history = self._load_history()
        self.hist_idx = len(self.history)
        for side in ("top", "bottom", "start", "end"):
            getattr(self.card, f"set_margin_{side}")(2)
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        for side in ("top", "bottom", "start", "end"):
            getattr(inner, f"set_margin_{side}")(14)
        self.card.pack_start(inner, True, True, 0)

        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        ttl = Gtk.Label(label="Quick Command")
        ttl.get_style_context().add_class("pk-title")
        ttl.set_halign(Gtk.Align.START)
        head.pack_start(ttl, True, True, 0)
        close = Gtk.Button(label="Tutup")
        close.get_style_context().add_class("pk-btn")
        close.get_style_context().add_class("pk-btn-flat")
        close.connect("clicked", lambda *_: self.destroy())
        head.pack_end(close, False, False, 0)
        inner.pack_start(head, False, False, 0)

        sub = Gtk.Label(label="Tulis perintah (boleh banyak baris), lalu Run.  Ctrl+Enter = Run  |  Ctrl+Up/Down = riwayat")
        sub.get_style_context().add_class("pk-hint")
        sub.set_halign(Gtk.Align.START)
        sub.set_line_wrap(True)
        sub.set_xalign(0.0)
        inner.pack_start(sub, False, False, 0)

        self.tv = Gtk.TextView()
        self.tv.get_style_context().add_class("pk-text")
        self.tv.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.tv.set_accepts_tab(False)
        sc = Gtk.ScrolledWindow()
        sc.get_style_context().add_class("pk-box")
        sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sc.set_size_request(-1, 92)
        sc.add(self.tv)
        inner.pack_start(sc, False, False, 0)
        self.tv.connect("key-press-event", self._on_tv_key)

        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.btn_run = Gtk.Button(label="Run")
        self.btn_run.get_style_context().add_class("pk-btn")
        self.btn_run.get_style_context().add_class("pk-btn-primary")
        self.btn_run.connect("clicked", lambda *_: self.run())
        self.btn_term = Gtk.Button(label="Di Terminal")
        self.btn_term.get_style_context().add_class("pk-btn")
        self.btn_term.connect("clicked", lambda *_: self.run(in_terminal=True))
        self.btn_stop = Gtk.Button(label="Stop")
        self.btn_stop.get_style_context().add_class("pk-btn")
        self.btn_stop.set_sensitive(False)
        self.btn_stop.connect("clicked", lambda *_: self.stop())
        row.pack_start(self.btn_run, False, False, 0)
        row.pack_start(self.btn_term, False, False, 0)
        row.pack_start(self.btn_stop, False, False, 0)
        self.status = Gtk.Label(label="Siap")
        self.status.get_style_context().add_class("pk-status")
        self.status.set_halign(Gtk.Align.END)
        self.status.set_ellipsize(Pango.EllipsizeMode.END)
        row.pack_end(self.status, True, True, 0)
        inner.pack_start(row, False, False, 0)

        self.out = Gtk.TextView()
        self.out.get_style_context().add_class("pk-text")
        self.out.set_editable(False)
        self.out.set_cursor_visible(False)
        self.out.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.out_sc = Gtk.ScrolledWindow()
        self.out_sc.get_style_context().add_class("pk-box")
        self.out_sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.out_sc.add(self.out)
        inner.pack_start(self.out_sc, True, True, 0)
        self.out.get_buffer().set_text("Output perintah akan muncul di sini.")

    # --- riwayat ---
    def _load_history(self) -> list:
        try:
            data = json.loads(QUICK_HISTORY_FILE.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return [str(x) for x in data][-50:]
        except Exception:
            pass
        return []

    def _push_history(self, cmd: str):
        if cmd in self.history:
            self.history.remove(cmd)
        self.history.append(cmd)
        self.history = self.history[-50:]
        self.hist_idx = len(self.history)
        try:
            STATE_DIR.mkdir(parents=True, exist_ok=True)
            QUICK_HISTORY_FILE.write_text(json.dumps(self.history), encoding="utf-8")
        except Exception:
            pass

    def _on_tv_key(self, _w, event):
        ctrl = event.state & Gdk.ModifierType.CONTROL_MASK
        if ctrl and event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            self.run()
            return True
        if ctrl and event.keyval in (Gdk.KEY_Up, Gdk.KEY_Down) and self.history:
            self.hist_idx += -1 if event.keyval == Gdk.KEY_Up else 1
            self.hist_idx = max(0, min(len(self.history), self.hist_idx))
            self.tv.get_buffer().set_text(self.history[self.hist_idx] if self.hist_idx < len(self.history) else "")
            return True
        return False

    def show_near_dock(self):
        super().show_near_dock()
        self.tv.grab_focus()

    # --- eksekusi ---
    def _set_status(self, text: str):
        self.status.set_text(text)

    def run(self, in_terminal: bool = False):
        """Menjalankan isi textarea. Mode biasa: tampilkan output; mode terminal: buka jendela terminal."""
        buf = self.tv.get_buffer()
        cmd = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False).strip()
        if not cmd:
            self._set_status("Isi perintah dulu")
            return
        if self.proc is not None and self.proc.poll() is None:
            self._set_status("Masih berjalan, tekan Stop dulu")
            return
        self._push_history(cmd)
        if in_terminal:
            self._set_status("Dibuka di terminal" if run_in_terminal(cmd) else "Terminal tidak ditemukan")
            return
        self.out.get_buffer().set_text("")
        try:
            self.proc = subprocess.Popen(
                ["bash", "-c", cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL, cwd=str(HOME), start_new_session=True,
            )
        except Exception as e:
            self.out.get_buffer().set_text(f"Gagal menjalankan: {e}")
            self._set_status("Gagal")
            return
        self.btn_run.set_sensitive(False)
        self.btn_stop.set_sensitive(True)
        self._set_status("Berjalan...")
        threading.Thread(target=self._reader, args=(self.proc,), daemon=True).start()

    def _reader(self, proc):
        fd = proc.stdout.fileno()
        while True:
            try:
                chunk = os.read(fd, 4096)
            except OSError:
                break
            if not chunk:
                break
            GLib.idle_add(self._append, proc, chunk.decode("utf-8", "replace"))
        rc = proc.wait()
        GLib.idle_add(self._finished, proc, rc)

    def _append(self, proc, text: str):
        if not self._alive or proc is not self.proc:
            return False
        buf = self.out.get_buffer()
        buf.insert(buf.get_end_iter(), text)
        if buf.get_char_count() > 40000:
            buf.delete(buf.get_start_iter(), buf.get_iter_at_offset(buf.get_char_count() - 30000))
        self.out.scroll_mark_onscreen(buf.get_insert())
        self.out.scroll_to_iter(buf.get_end_iter(), 0.0, False, 0, 0)
        return False

    def _finished(self, proc, rc: int):
        if not self._alive or proc is not self.proc:
            return False
        self.btn_run.set_sensitive(True)
        self.btn_stop.set_sensitive(False)
        buf = self.out.get_buffer()
        if buf.get_char_count() == 0:
            buf.set_text("(tanpa output)")
        self._set_status("Selesai (exit 0)" if rc == 0 else f"Berhenti (exit {rc})")
        return False

    def stop(self):
        """Menghentikan perintah yang sedang berjalan (seluruh grup proses)."""
        p = self.proc
        if p is None or p.poll() is not None:
            return
        try:
            os.killpg(p.pid, signal.SIGTERM)
        except Exception:
            pass

        def hard_kill():
            if p.poll() is None:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except Exception:
                    pass
            return False

        GLib.timeout_add(1800, hard_kill)


# ------------------------------------------------------------
# 8b. SEARCH (Komputer / Browser) + PEMILIH APLIKASI UNTUK PIN
# ------------------------------------------------------------
KIND_ORDER = ["CALC", "APP", "WIN", "RUN", "FOLDER", "FILE", "WEB"]


class SearchWindow(AuxWindow):
    """Pencarian: mode Browser (Google) atau Komputer (APP/WIN/FOLDER/FILE/CALC/RUN). pick_mode = pemilih pin."""

    def __init__(self, dock, pick_mode: bool = False):
        super().__init__(dock, 500, 480, autoclose=True)
        self.pick_mode = pick_mode
        self.mode = "computer" if pick_mode else dock.cfg.get("search_mode", "computer")
        self.sections = {k: [] for k in KIND_ORDER}
        self.rows = []
        self.gen = 0
        self.debounce = None
        self.file_holder = {}
        self._user_moved = False
        self.pin_buttons = {}

        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        for side in ("top", "bottom", "start", "end"):
            getattr(inner, f"set_margin_{side}")(14)
        self.card.pack_start(inner, True, True, 0)

        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        if pick_mode:
            ttl = Gtk.Label(label="Sematkan aplikasi ke dock")
            ttl.get_style_context().add_class("pk-title")
            ttl.set_halign(Gtk.Align.START)
            head.pack_start(ttl, True, True, 0)
            self.toggle = None
        else:
            self.toggle = ModeToggle(dock, self.mode, self._on_mode_changed)
            head.pack_start(self.toggle, False, False, 0)
            self.mode_lbl = Gtk.Label(label="")
            self.mode_lbl.get_style_context().add_class("pk-sub")
            self.mode_lbl.set_halign(Gtk.Align.START)
            head.pack_start(self.mode_lbl, True, True, 4)
        close = Gtk.Button(label="Tutup")
        close.get_style_context().add_class("pk-btn")
        close.get_style_context().add_class("pk-btn-flat")
        close.connect("clicked", lambda *_: self.destroy())
        head.pack_end(close, False, False, 0)
        inner.pack_start(head, False, False, 0)

        self.entry = Gtk.Entry()
        self.entry.get_style_context().add_class("pk-entry")
        self.entry.connect("changed", self._on_changed)
        self.entry.connect("key-press-event", self._on_entry_key)
        inner.pack_start(self.entry, False, False, 0)

        self.lb = Gtk.ListBox()
        self.lb.get_style_context().add_class("pk-list")
        self.lb.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.lb.set_activate_on_single_click(True)
        self.lb.connect("row-activated", lambda _lb, row: self._activate_row(row))
        self.scroll = Gtk.ScrolledWindow()
        self.scroll.get_style_context().add_class("pk-scroll")
        self.scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.scroll.add(self.lb)
        inner.pack_start(self.scroll, True, True, 0)

        self.hint = Gtk.Label(label="")
        self.hint.get_style_context().add_class("pk-hint")
        self.hint.set_halign(Gtk.Align.START)
        self.hint.set_xalign(0.0)
        self.hint.set_line_wrap(True)
        inner.pack_start(self.hint, False, False, 0)

        dock.appindex.ensure_fresh()
        if not pick_mode:
            dock.winsvc.refresh_async(self._refresh_if_idle)
        self._apply_mode_ui()
        self._run_search()

    # --- mode ---
    def _apply_mode_ui(self):
        if self.pick_mode:
            self.entry.set_placeholder_text("Cari aplikasi terpasang...")
            self.hint.set_text("Klik aplikasi untuk menyematkan / melepas.  Esc = tutup")
            return
        if self.mode == "browser":
            self.entry.set_placeholder_text("Ketik kata kunci, Enter = cari di Google...")
            self.mode_lbl.set_text("Mode Browser: langsung ke Google")
            self.hint.set_text("Enter = buka di browser  |  Tab = ganti ke mode Komputer  |  Esc = tutup")
        else:
            self.entry.set_placeholder_text("Cari aplikasi, jendela, folder, file...")
            self.mode_lbl.set_text("Mode Komputer: APP, FILE, FOLDER...")
            self.hint.set_text("Enter = buka  |  Shift+Enter = buka folder induknya  |  Tab = ganti mode  |  Esc = tutup")

    def _on_mode_changed(self, mode: str):
        self.mode = mode
        self.dock.cfg["search_mode"] = mode
        save_config(self.dock.cfg)
        self._apply_mode_ui()
        self._run_search()
        self.entry.grab_focus()

    def _refresh_if_idle(self):
        if self._alive and self.mode == "computer" and self.entry.get_text().strip():
            self._run_search(files=False)

    def show_near_dock(self):
        super().show_near_dock()
        self.entry.grab_focus()

    # --- input ---
    def _on_changed(self, *_):
        if self.debounce:
            GLib.source_remove(self.debounce)
        self.debounce = GLib.timeout_add(130, self._debounced)

    def _debounced(self):
        self.debounce = None
        self._run_search()
        return False

    def _on_entry_key(self, _w, event):
        kv = event.keyval
        if kv in (Gdk.KEY_Tab, Gdk.KEY_ISO_Left_Tab) and self.toggle is not None:
            self.toggle.set_mode("browser" if self.mode == "computer" else "computer")
            return True
        if kv in (Gdk.KEY_Down, Gdk.KEY_Up):
            self._move_selection(1 if kv == Gdk.KEY_Down else -1)
            return True
        if kv in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            shift = bool(event.state & Gdk.ModifierType.SHIFT_MASK)
            row = self.lb.get_selected_row()
            if row is None and self.rows:
                row = self.rows[0][0]
            if row is not None:
                self._activate_row(row, parent=shift)
            elif self.mode == "browser":
                self._browser_go()
            return True
        return False

    def _move_selection(self, delta: int):
        if not self.rows:
            return
        cur = self.lb.get_selected_row()
        idx = -1
        for i, (r, _) in enumerate(self.rows):
            if r is cur:
                idx = i
        idx = max(0, min(len(self.rows) - 1, idx + delta))
        row = self.rows[idx][0]
        self._user_moved = True
        self.lb.select_row(row)
        GLib.idle_add(self._scroll_to, row)

    def _scroll_to(self, row):
        alloc = row.get_allocation()
        adj = self.scroll.get_vadjustment()
        top, bottom = alloc.y, alloc.y + alloc.height
        if top < adj.get_value():
            adj.set_value(top)
        elif bottom > adj.get_value() + adj.get_page_size():
            adj.set_value(bottom - adj.get_page_size())
        return False

    # --- pencarian ---
    def _browser_go(self):
        q = self.entry.get_text().strip()
        if not q:
            return
        open_url(("https://" + q) if looks_like_url(q) and "://" not in q else (q if looks_like_url(q) else google_url(q)))
        self.destroy()

    def _run_search(self, files: bool = True):
        q = self.entry.get_text().strip()
        self.gen += 1
        gen = self.gen
        for k in KIND_ORDER:
            if k != "FILE" and k != "FOLDER" or files:
                self.sections[k] = []
        if self.pick_mode:
            self.sections["APP"] = self._apps_for(q, limit=60)
            self._render()
            return
        if self.mode == "browser":
            if q:
                if looks_like_url(q):
                    url = q if "://" in q else "https://" + q
                    self.sections["WEB"].append(self._row("WEB", f"Buka {q}", url, "svg:globe", lambda u=url: open_url(u)))
                self.sections["WEB"].append(self._row(
                    "WEB", f"Cari \"{q}\" di Google", "Buka browser default", "svg:globe",
                    lambda qq=q: open_url(google_url(qq))))
            self._render()
            return
        if not q:
            self._render()
            return
        calc = safe_calc(q)
        if calc is not None:
            self.sections["CALC"] = [self._row("CALC", f"{q} = {calc}", "Enter = salin hasil ke clipboard", "svg:calc",
                                               lambda v=calc: self._copy(v))]
        self.sections["APP"] = self._apps_for(q, limit=6)
        low = q.lower()
        wins = []
        for w in self.dock.winsvc.wins:
            sc = match_score(low, w["app_name"])
            sc2 = match_score(low, w["title"])
            best = min([s for s in (sc, sc2) if s is not None], default=None)
            if best is not None:
                wins.append((best, w))
        wins.sort(key=lambda x: x[0])
        self.sections["WIN"] = [
            self._row("WIN", w["title"][:60], w["app_name"] + (" (diminimalkan)" if w["minimized"] else ""),
                      resolve_window_icon(w) or "svg:app",
                      lambda wid=w["id"]: focus_window(wid))
            for _, w in wins[:4]]
        first = q.split()[0] if q.split() else ""
        if first and "/" not in first and shutil.which(first) and not any(
                a["name"].lower() == low for a in self.dock.appindex.apps):
            self.sections["RUN"] = [self._row("RUN", f"Jalankan: {q}", "Perintah shell", "svg:term",
                                              lambda c=q: spawn_detached(c + " &"))]
        self.sections["WEB"] = [self._row("WEB", f"Cari \"{q}\" di Google", "Buka browser default", "svg:globe",
                                          lambda qq=q: open_url(google_url(qq)))]
        self._render()
        if files:
            self._kill_file_search()
            if len(q) >= 2:
                self.hint.set_text("Mencari file & folder...")
                self.file_holder = {}
                threading.Thread(target=self._file_worker, args=(q, gen, self.file_holder), daemon=True).start()
            else:
                self._apply_mode_ui()

    def _kill_file_search(self):
        p = self.file_holder.get("proc")
        if p is not None and p.poll() is None:
            try:
                p.kill()
            except Exception:
                pass

    def _file_worker(self, q, gen, holder):
        try:
            dirs, files = search_files(q, holder)
        except Exception:
            dirs, files = [], []
        GLib.idle_add(self._files_done, gen, dirs, files)

    def _files_done(self, gen, dirs, files):
        if not self._alive or gen != self.gen or self.mode != "computer" or self.pick_mode:
            return False
        home = str(HOME)

        def pretty(p):
            d = os.path.dirname(p.rstrip("/"))
            return ("~" + d[len(home):]) if d.startswith(home) else d

        self.sections["FOLDER"] = [
            self._row("FOLDER", os.path.basename(p.rstrip("/")) or p, pretty(p), "folder",
                      lambda pp=p: open_path(pp), path=p, is_dir=True) for p in dirs]
        rows = []
        for p in files:
            try:
                icon = Gio.content_type_get_icon(Gio.content_type_guess(p, None)[0])
            except Exception:
                icon = "text-x-generic"
            rows.append(self._row("FILE", os.path.basename(p), pretty(p), icon,
                                  lambda pp=p: open_path(pp), path=p, is_dir=False))
        self.sections["FILE"] = rows
        self._render()
        self._apply_mode_ui()
        return False

    def _apps_for(self, q: str, limit: int) -> list:
        apps = self.dock.appindex.apps
        low = q.lower()
        scored = []
        for a in apps:
            if not low:
                scored.append((0, a))
                continue
            sc = match_score(low, a["name"])
            if sc is None:
                extra = " ".join([a["generic"], a["keywords"], a["id_noext"], " ".join(a["exec_keys"])])
                sc = match_score(low, extra)
                sc = sc + 5 if sc is not None else None
            if sc is not None:
                scored.append((sc, a))
        scored.sort(key=lambda x: (x[0], x[1]["name"].lower()))
        rows = []
        for _, a in scored[:limit]:
            spec = pin_spec_from_app(a)
            rows.append(self._row("APP", a["name"], a["generic"] or a["exec"][:60], a["icon"] or "application-x-executable",
                                  (lambda ap=a: self.dock.appindex.launch(ap)), pin=spec))
        return rows

    # --- baris hasil ---
    def _row(self, kind, title, sub, icon, action, path=None, is_dir=False, pin=None):
        if pin is None and path is not None:
            pin = pin_spec_from_path(path, is_dir)
        return {"kind": kind, "title": title, "sub": sub, "icon": icon, "action": action,
                "path": path, "pin": pin}

    def _copy(self, text: str):
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(text, -1)

    def _render(self):
        sel_key = None
        cur = self.lb.get_selected_row()
        for r, res in self.rows:
            if r is cur and self._user_moved:
                sel_key = (res["kind"], res["title"], res["sub"])
        for ch in self.lb.get_children():
            self.lb.remove(ch)
        self.rows = []
        self.pin_buttons = {}
        order = ["APP"] if self.pick_mode else KIND_ORDER
        for kind in order:
            for res in self.sections.get(kind, []):
                row = self._build_row(res)
                self.lb.add(row)
                self.rows.append((row, res))
        self.lb.show_all()
        if self.rows:
            target = self.rows[0][0]
            if sel_key:
                for r, res in self.rows:
                    if (res["kind"], res["title"], res["sub"]) == sel_key:
                        target = r
            else:
                self._user_moved = False
            self.lb.select_row(target)
        if not self.rows and not self.entry.get_text().strip() and not self.pick_mode and self.mode == "computer":
            lab = Gtk.Label(label="Ketik untuk mencari aplikasi, jendela, folder, dan file.\nHasil dikategorikan: APP, WIN, FOLDER, FILE, CALC...")
            lab.get_style_context().add_class("pk-hint")
            lab.set_justify(Gtk.Justification.CENTER)
            lab.set_margin_top(40)
            row = Gtk.ListBoxRow()
            row.set_selectable(False)
            row.set_activatable(False)
            row.add(lab)
            self.lb.add(row)
            self.lb.show_all()

    def _build_row(self, res):
        row = Gtk.ListBoxRow()
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        for side in ("top", "bottom"):
            getattr(box, f"set_margin_{side}")(5)
        box.set_margin_start(10)
        box.set_margin_end(8)
        box.pack_start(make_image(res["icon"], 26), False, False, 0)
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        name = Gtk.Label(label=res["title"])
        name.get_style_context().add_class("pk-name")
        name.set_halign(Gtk.Align.START)
        name.set_xalign(0.0)
        name.set_ellipsize(Pango.EllipsizeMode.END)
        col.pack_start(name, False, False, 0)
        if res["sub"]:
            sub = Gtk.Label(label=res["sub"])
            sub.get_style_context().add_class("pk-sub")
            sub.set_halign(Gtk.Align.START)
            sub.set_xalign(0.0)
            sub.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
            col.pack_start(sub, False, False, 0)
        box.pack_start(col, True, True, 0)
        if not self.pick_mode:
            badge = Gtk.Label(label=res["kind"])
            badge.get_style_context().add_class("pk-badge")
            box.pack_end(badge, False, False, 0)
        if res["pin"] is not None:
            btn = Gtk.Button()
            btn.get_style_context().add_class("pk-mini")
            self._refresh_pin_btn(btn, res["pin"])
            btn.connect("clicked", lambda _b, r=res, b=btn: self._toggle_pin(r, b))
            box.pack_end(btn, False, False, 0)
        row.add(box)
        return row

    def _refresh_pin_btn(self, btn, spec):
        btn.set_label("Disematkan" if self.dock.is_pinned(spec["cmd"]) else "+ Dock")

    def _toggle_pin(self, res, btn):
        self.dock.toggle_pin(res["pin"])
        self._refresh_pin_btn(btn, res["pin"])

    def _activate_row(self, row, parent: bool = False):
        res = next((r for rw, r in self.rows if rw is row), None)
        if res is None:
            return
        if self.pick_mode:
            self.dock.toggle_pin(res["pin"])
            for rw, rr in self.rows:
                if rr is res:
                    for ch in rw.get_child().get_children():
                        if isinstance(ch, Gtk.Button):
                            self._refresh_pin_btn(ch, res["pin"])
            return
        if parent and res.get("path"):
            open_path(os.path.dirname(res["path"].rstrip("/")) or "/")
        else:
            res["action"]()
        self.destroy()


# ============================================================
# 9. JENDELA UTAMA FAB -> KAPSUL (POCKYRAA-DOCK)
# ============================================================
def spawn_uri(uri: str):
    try:
        Gio.AppInfo.launch_default_for_uri(uri, None)
    except GLib.Error:
        pass


def current_hour() -> int:
    """Jam lokal saat ini (bisa dipaksa lewat POCKYRAA_DEBUG_HOUR untuk uji tampilan)."""
    dbg = os.environ.get("POCKYRAA_DEBUG_HOUR")
    if dbg and dbg.isdigit():
        return int(dbg) % 24
    return time.localtime().tm_hour


class PockyRaaFABDock(Gtk.Window):
    """FAB cakar yang dapat digeser; hover = mata PoKo + gelembung chat, memanjang jadi kapsul bar."""

    def __init__(self):
        """Inisialisasi jendela transparan, state drag/hover, flyout, dan loop animasi."""
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        GLib.set_prgname("pockyraa-dock")
        self.cfg = load_config()
        self.pockyraa_theme = load_pockyraa_theme()
        self.favorites = load_favorites()
        self.appindex = AppIndex()
        self.winsvc = WindowService(self.appindex)

        screen = self.get_screen()
        sw, sh = screen.get_width(), screen.get_height()
        fsz = int(self.cfg["fab_size"])
        self.fab_x = self.cfg["x"] if self.cfg["x"] is not None else max(24, sw - fsz - 28)
        self.fab_y = self.cfg["y"] if self.cfg["y"] is not None else max(80, sh - fsz - 90)

        self.set_title("PockyRaa-Dock")
        self.set_decorated(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_keep_above(True)
        self.stick()
        self.set_app_paintable(True)
        self.add_events(
            Gdk.EventMask.POINTER_MOTION_MASK
            | Gdk.EventMask.LEAVE_NOTIFY_MASK
            | Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
        )
        visual = screen.get_rgba_visual()
        if visual is not None:
            self.set_visual(visual)
        self.set_default_size(sw, sh)
        self.resize(sw, sh)
        self.move(0, 0)

        # State animasi & interaksi
        self.expand_prog = 0.0
        self.locked = False          # klik FAB: dock tetap terbuka
        self.hide_prog = 0.0         # 1 = tertanam di tepi layar
        self.revealed_until = time.monotonic() + 6.0
        self.desktop_on = True
        self.last_desk_check = 0.0
        self.hover_inside = False
        self.leave_deadline = 0.0
        self.hover_id = None
        self.popover = None          # None | "recent" | "favorite" | "setting"
        self.hitboxes = []
        self.mouse = (0.0, 0.0)
        self.pop_out_since = None
        self.aux = None
        self.aux_kind = None
        self._menu_open = False
        self._menu = None

        # Maskot PoKo
        self.mood = "sleepy" if is_night(current_hour()) else "fire"
        self.bubble_msg = ""
        self.bubble_prog = 0.0
        self.bubble_side = None
        self.hover_since = 0.0
        self.msg_time = 0.0
        self.last_msg = ""
        self._was_hover = False

        # State Drag FAB
        self.dragging = False
        self.drag_moved = False
        self.drag_start_x = 0.0
        self.drag_start_y = 0.0
        self.drag_orig_fx = 0.0
        self.drag_orig_fy = 0.0

        self.last_prefs_check = 0.0
        self._last_region_rects = None
        self._last_tick = time.monotonic()

        self.connect("draw", self.on_draw)
        self.connect("motion-notify-event", self.on_motion)
        self.connect("leave-notify-event", self.on_leave)
        self.connect("button-press-event", self.on_button_press)
        self.connect("button-release-event", self.on_button_release)
        self.connect("realize", lambda _w: self._update_input_region(force=True))

        try:
            Gtk.IconTheme.get_default().connect("changed", lambda *_: _ICON_CACHE.clear())
        except Exception:
            pass
        GLib.idle_add(self._startup_index)
        self._tick_id = GLib.timeout_add(33, self._safe_tick)

    def _startup_index(self):
        """Membangun indeks aplikasi & daftar jendela setelah jendela tampil (tidak menahan startup)."""
        self.appindex.build()
        self.winsvc.refresh_async()
        return False

    # ------------------------------------------------------------
    # Tema, tombol, geometri
    # ------------------------------------------------------------
    def _active_theme_name(self) -> str:
        ov = self.cfg.get("theme_override", "sync")
        if ov in THEMES:
            return ov
        return self.pockyraa_theme if self.pockyraa_theme in THEMES else "poko"

    def _theme(self) -> dict:
        return THEMES[self._active_theme_name()]

    def _visible_buttons(self):
        vis = self.cfg.get("visible", {})
        return [b for b in BUILTIN_BUTTONS if b["id"] == "setting" or vis.get(b["id"], True)]

    def _bar_pins(self) -> list:
        if not self.cfg.get("bar_pins", True):
            return []
        return self.favorites[: int(self.cfg.get("bar_pins_max", 5))]

    def _arms(self) -> tuple:
        """Arah lengan dock: dua sisi di tepi, bentuk L di sudut. Arah manual = satu lengan."""
        d = self.cfg.get("direction", "auto")
        if d in ("right", "left", "up", "down"):
            return (d,)
        screen = self.get_screen()
        sw, sh = screen.get_width(), screen.get_height()
        fsz = self.cfg["fab_size"]
        near_x = min(self.fab_x, sw - self.fab_x - fsz) < 120
        near_y = min(self.fab_y, sh - self.fab_y - fsz) < 120
        if near_x and near_y:
            return ("left" if self.fab_x > sw / 2 else "right", "up" if self.fab_y > sh / 2 else "down")
        return ("up", "down") if near_x else ("left", "right")

    def _resolved_direction(self) -> str:
        return self._arms()[0]

    def _bar_layout(self):
        """Item tiap lengan: tombol bawaan di lengan pertama, pin di lengan kedua.
        'c' = jarak pusat item dari tepi FAB; `total` = {arah: panjang penuh}."""
        fsz = float(self.cfg["fab_size"])
        slot = fsz - 2.0
        arms = self._arms()
        btns = [{"kind": "btn", "id": b["id"], "label": b["label"], "icon": b["icon"]} for b in self._visible_buttons()]
        pins = [{"kind": "pin", "idx": i, "fav": f, "label": f["label"]} for i, f in enumerate(self._bar_pins())]
        if len(arms) == 1:
            groups = [btns + ([{"kind": "sep"}] + pins if pins else [])]
        else:
            # tombol di lengan pertama, pin di kedua; bergeser bila ruang layarnya kurang
            every = btns + pins
            cut = len(btns) if pins else (len(btns) + 1) // 2
            room_a, room_b = (max(0, int((self._room(arm) - 16) // slot)) for arm in arms)
            every = every[:max(len(btns), room_a + room_b)]  # pin yang tidak muat disembunyikan
            cut = max(len(every) - room_b, min(cut, room_a))
            first, second = every[:cut], every[cut:]
            mark = next((i for i, it in enumerate(second) if it["kind"] == "pin"), None)
            if mark is not None:
                second = second[:mark] + [{"kind": "sep"}] + second[mark:]
            groups = [first, second]
        items, total = [], {}
        for arm, group in zip(arms, groups):
            off = 6.0
            for it in group:
                if it["kind"] == "sep":
                    off += 5.0
                    items.append({**it, "d": arm, "c": off})
                    off += 5.0
                else:
                    items.append({**it, "d": arm, "c": off + slot / 2.0})
                    off += slot
            total[arm] = fsz + off + 6.0
        return items, total, slot

    def _room(self, d: str) -> float:
        """Jarak dari tepi FAB ke tepi layar pada arah lengan."""
        screen = self.get_screen()
        fsz = self.cfg["fab_size"]
        return {"left": self.fab_x, "right": screen.get_width() - self.fab_x - fsz,
                "up": self.fab_y, "down": screen.get_height() - self.fab_y - fsz}[d]

    def _arm_rect(self, d: str, length: float):
        fsz = float(self.cfg["fab_size"])
        if d == "right":
            return self.fab_x, self.fab_y, length, fsz
        if d == "left":
            return self.fab_x + fsz - length, self.fab_y, length, fsz
        if d == "down":
            return self.fab_x, self.fab_y, fsz, length
        return self.fab_x, self.fab_y + fsz - length, fsz, length

    def _arm_rects(self, full: bool = False) -> list:
        fsz = float(self.cfg["fab_size"])
        _items, total, _slot = self._bar_layout()
        prog = 1.0 if full else self.expand_prog
        return [(d, self._arm_rect(d, fsz + (n - fsz) * prog)) for d, n in total.items()]

    def _capsule_geometry(self, full: bool = False):
        """Kotak yang melingkupi semua lengan."""
        rects = [r for _d, r in self._arm_rects(full)]
        x, y = min(r[0] for r in rects), min(r[1] for r in rects)
        w = max(r[0] + r[2] for r in rects) - x
        h = max(r[1] + r[3] for r in rects) - y
        return x, y, w, h, self._arms()[0], float(self.cfg["fab_size"]) - 2.0

    def _item_xy(self, c: float, d: str):
        fsz = float(self.cfg["fab_size"])
        fcx, fcy = self.fab_x + fsz / 2.0, self.fab_y + fsz / 2.0
        if d == "right":
            return self.fab_x + fsz + c, fcy
        if d == "left":
            return self.fab_x - c, fcy
        if d == "down":
            return fcx, self.fab_y + fsz + c
        return fcx, self.fab_y - c

    # ----- sembunyi di tepi -----
    def _desktop_active(self) -> bool:
        # Jendela aktif bisa tertutup saat ditanya. Tanpa perangkap ini, X11
        # melempar BadWindow dan seluruh proses dock mati.
        Gdk.error_trap_push()
        try:
            win = Gdk.Screen.get_default().get_active_window()
            return win is None or win.get_type_hint() == Gdk.WindowTypeHint.DESKTOP
        except Exception:
            return True
        finally:
            Gdk.flush()
            Gdk.error_trap_pop_ignored()

    def _safe_tick(self):
        """Satu error di tick tidak boleh menghentikan timer dock."""
        try:
            self.on_tick()
            now = time.monotonic()
            if now - getattr(self, "_watch_at", 0.0) > 2.0:
                self._watch_at = now
                gw = self.get_window()
                if gw is not None and gw.get_state() & Gdk.WindowState.ICONIFIED:
                    self.deiconify()
                self.set_keep_above(True)
        except Exception:
            traceback.print_exc()
        moving = (self.hover_inside or self.dragging or self.popover is not None
                  or 0.0 < self.expand_prog < 1.0 or 0.0 < self.hide_prog < 1.0 or self.bubble_prog > 0.0)
        self._slow = not moving
        self._tick_id = GLib.timeout_add(33 if moving else 250, self._safe_tick)
        return False

    def _wake(self, *_):
        """Ada interaksi: langsung kembali ke 30 fps."""
        if not getattr(self, "_slow", False):
            return False
        self._slow = False
        if getattr(self, "_tick_id", None):
            GLib.source_remove(self._tick_id)
        self._tick_id = GLib.timeout_add(16, self._safe_tick)
        return False

    def _damage(self):
        """Gambar ulang hanya area dock, bukan seluruh layar."""
        fsz = self.cfg["fab_size"]
        fx, fy = self.fab_x, self.fab_y
        areas = [(fx - 30, fy - 30, fsz + 60, fsz + 60)]
        if self.expand_prog > 0.0 or self.locked:
            areas += [(x - 90, y - 50, w + 180, h + 100) for _d, (x, y, w, h) in self._arm_rects(full=True)]
        if self.bubble_prog > 0.0:
            areas.append((fx - 340, fy - 130, fsz + 680, fsz + 260))
        if self.popover is not None:
            x, y, w, h = self._popover_rect()
            areas.append((x - 24, y - 24, w + 48, h + 48))
        if self.hide_prog > 0.0:
            hx, hy = self._hidden_center()
            areas.append((hx - fsz, hy - fsz, 2 * fsz, 2 * fsz))
        # area lama ikut digambar supaya sisanya terhapus
        for x, y, w, h in areas + getattr(self, "_damaged", []):
            self.queue_draw_area(int(x), int(y), int(w) + 1, int(h) + 1)
        self._damaged = areas

    def _hidden_center(self):
        """Pusat FAB saat tertanam di tepi/sudut: hanya lengkung kecil yang tampak."""
        screen = self.get_screen()
        sw, sh = screen.get_width(), screen.get_height()
        fsz = float(self.cfg["fab_size"])
        r, cx, cy = fsz / 2.0, self.fab_x + fsz / 2.0, self.fab_y + fsz / 2.0
        gaps = {"l": self.fab_x, "r": sw - self.fab_x - fsz, "t": self.fab_y, "b": sh - self.fab_y - fsz}
        sides = [k for k, g in gaps.items() if g < 120] or [min(gaps, key=gaps.get)]
        show = 16.0 if len(sides) > 1 else 10.0
        if "l" in sides:
            cx = show - r
        elif "r" in sides:
            cx = sw + r - show
        if "t" in sides:
            cy = show - r
        elif "b" in sides:
            cy = sh + r - show
        return cx, cy

    def _popover_size(self):
        if self.popover == "recent":
            n = max(1, min(len(self.winsvc.wins), 4))
            files = len(self._recent_files())
            return 270.0, 44.0 + n * 40.0 + (34.0 + files * 40.0 if files else 0.0) + 10.0
        if self.popover == "favorite":
            n = min(len(self.favorites), 10)
            extra = 18.0 if len(self.favorites) > 10 else 0.0
            return 250.0, 40.0 + max(2, n) * 32.0 + extra + 46.0
        if self.popover == "setting":
            return 280.0, float(self._setting_height())
        return None

    def _popover_rect(self, d=None):
        """Posisi flyout: mencoba atas/bawah/samping kapsul dan memilih yang muat di layar."""
        size = self._popover_size()
        if size is None:
            return None
        pw, ph = size
        screen = self.get_screen()
        sw, sh = screen.get_width(), screen.get_height()
        fsz = float(self.cfg["fab_size"])
        arms = self._arms()
        fx, fy, gap = self.fab_x, self.fab_y, 14.0
        above = fy - ph - gap if fy > sh / 2 else fy + fsz + gap
        if len(arms) == 2 and {arms[0], arms[1]} & {"left", "right"} and {arms[0], arms[1]} & {"up", "down"}:
            x, y = (fx - pw - gap if fx > sw / 2 else fx + fsz + gap), above
        elif arms[0] in ("up", "down"):
            x, y = (fx - pw - gap if fx > sw / 2 else fx + fsz + gap), fy + (fsz - ph) / 2.0
        else:
            x, y = fx + (fsz - pw) / 2.0, above
        return max(10.0, min(sw - pw - 10.0, x)), max(10.0, min(sh - ph - 10.0, y)), pw, ph

    def aux_position(self, w: int, h: int):
        """Posisi jendela Search/Quick Command: di sisi FAB yang bebas, tidak menutupi kapsul."""
        screen = self.get_screen()
        sw, sh = screen.get_width(), screen.get_height()
        fsz = float(self.cfg["fab_size"])
        d = self._resolved_direction()
        m = 12.0
        fcx, fcy = self.fab_x + fsz / 2.0, self.fab_y + fsz / 2.0
        if d in ("left", "right"):
            y = self.fab_y - h - m
            if y < 8:
                y = self.fab_y + fsz + m
            x = fcx - w / 2.0
        else:
            x = self.fab_x - w - m
            if x < 8:
                x = self.fab_x + fsz + m
            y = fcy - h / 2.0
        return max(8.0, min(sw - w - 8.0, x)), max(8.0, min(sh - h - 8.0, y))

    def _update_input_region(self, force: bool = False):
        """Membatasi area klik X11 hanya pada FAB/kapsul & popover agar layar tetap tembus klik."""
        gdk_win = self.get_window()
        if gdk_win is None:
            return
        rects = [(int(x - 4), int(y - 4), int(w + 8), int(h + 8)) for _d, (x, y, w, h) in self._arm_rects()]
        if self.hide_prog > 0.5:
            r = self.cfg["fab_size"] / 2.0
            hx, hy = self._hidden_center()
            sw, sh = self.get_screen().get_width(), self.get_screen().get_height()
            x0, y0 = max(0, int(hx - r)), max(0, int(hy - r))
            rects = [(x0, y0, int(min(sw, hx + r) - x0), int(min(sh, hy + r) - y0))]
        if self.popover is not None:
            pr = self._popover_rect()
            if pr:
                px, py, pw, ph = pr
                rects.append((int(px - 4), int(py - 4), int(pw + 8), int(ph + 8)))
        if self.dragging:
            screen = self.get_screen()
            rects = [(0, 0, screen.get_width(), screen.get_height())]
        if not force and rects == self._last_region_rects:
            return
        self._last_region_rects = rects
        region = cairo.Region()
        for r in rects:
            region.union(cairo.RectangleInt(max(0, r[0]), max(0, r[1]), max(1, r[2]), max(1, r[3])))
        gdk_win.input_shape_combine_region(region, 0, 0)

    # ------------------------------------------------------------
    # API pin / favorit
    # ------------------------------------------------------------
    def is_pinned(self, cmd: str) -> bool:
        return any(f["cmd"] == cmd for f in self.favorites)

    def toggle_pin(self, spec: dict):
        """Menyematkan / melepas sebuah aplikasi dari dock."""
        if self.is_pinned(spec["cmd"]):
            self.favorites = [f for f in self.favorites if f["cmd"] != spec["cmd"]]
        else:
            self.favorites.append({"label": spec["label"], "icon": spec["icon"], "cmd": spec["cmd"]})
        save_favorites(self.favorites)
        self._update_input_region(force=True)
        self.queue_draw()

    def _move_pin(self, idx: int, delta: int):
        j = idx + delta
        if 0 <= idx < len(self.favorites) and 0 <= j < len(self.favorites):
            self.favorites[idx], self.favorites[j] = self.favorites[j], self.favorites[idx]
            save_favorites(self.favorites)
            self.queue_draw()

    def _edit_pin(self, fav: dict):
        dlg = Gtk.Dialog(title="Ubah pin", flags=0)
        dlg.set_keep_above(True)
        dlg.add_button("Batal", Gtk.ResponseType.CANCEL)
        dlg.add_button("Simpan", Gtk.ResponseType.OK)
        grid = Gtk.Grid(row_spacing=8, column_spacing=10)
        for side in ("top", "bottom", "start", "end"):
            getattr(grid, f"set_margin_{side}")(14)
        e_name, e_cmd = Gtk.Entry(), Gtk.Entry()
        e_name.set_text(fav["label"])
        e_cmd.set_text(fav["cmd"])
        e_name.set_width_chars(34)
        e_cmd.set_width_chars(34)
        grid.attach(Gtk.Label(label="Nama", xalign=0), 0, 0, 1, 1)
        grid.attach(e_name, 1, 0, 1, 1)
        grid.attach(Gtk.Label(label="Perintah", xalign=0), 0, 1, 1, 1)
        grid.attach(e_cmd, 1, 1, 1, 1)
        dlg.get_content_area().add(grid)
        dlg.show_all()

        def on_resp(d, resp):
            if resp == Gtk.ResponseType.OK and e_cmd.get_text().strip():
                fav["label"] = _clean_field(e_name.get_text()) or fav["label"]
                fav["cmd"] = e_cmd.get_text().strip()
                save_favorites(self.favorites)
            d.destroy()
            self.queue_draw()

        dlg.connect("response", on_resp)

    # ------------------------------------------------------------
    # Jendela bantu (Search / Quick Command / pemilih aplikasi)
    # ------------------------------------------------------------
    def close_aux(self):
        if self.aux is not None:
            try:
                self.aux.destroy()
            except Exception:
                pass
        self.aux, self.aux_kind = None, None

    def open_aux(self, kind: str):
        """Membuka (atau menutup bila sudah terbuka) jendela bantu."""
        if self.aux is not None and self.aux_kind == kind and self.aux._alive:
            self.close_aux()
            return
        self.close_aux()
        if kind == "search":
            win = SearchWindow(self)
        elif kind == "pick":
            win = SearchWindow(self, pick_mode=True)
        else:
            win = QuickCommandWindow(self)
        self.aux, self.aux_kind = win, kind
        win.connect("destroy", self._on_aux_destroy)
        win.show_near_dock()

    def _on_aux_destroy(self, win):
        if self.aux is win:
            self.aux, self.aux_kind = None, None

    # ------------------------------------------------------------
    # Maskot PoKo: pesan & gelembung pintar
    # ------------------------------------------------------------
    def _pick_message(self):
        h = current_hour()
        jam = f"{h:02d}:{time.localtime().tm_min:02d}" if not os.environ.get("POCKYRAA_DEBUG_HOUR") else f"{h:02d}:07"
        if is_night(h):
            pool = list(NIGHT_MESSAGES) + (NIGHT_LATE_MESSAGES if h < NIGHT_END_HOUR else [])
        else:
            pool = list(DAY_MESSAGES)
            pool += MORNING_MESSAGES if h < 11 else (NOON_MESSAGES if h < 15 else EVENING_MESSAGES)
        msgs = [m.replace("{jam}", jam) for m in pool]
        choices = [m for m in msgs if m != self.last_msg] or msgs
        self.bubble_msg = random.choice(choices)
        self.last_msg = self.bubble_msg
        self.msg_time = time.monotonic()

    def _bubble_text_layout(self, cr):
        """Layout Pango (mendukung emoji berwarna) untuk teks gelembung."""
        layout = PangoCairo.create_layout(cr)
        fd = Pango.FontDescription(f"{FONT_FAMILY} Bold")
        fd.set_absolute_size(12.0 * Pango.SCALE)
        layout.set_font_description(fd)
        layout.set_width(int(205 * Pango.SCALE))
        layout.set_wrap(Pango.WrapMode.WORD_CHAR)
        layout.set_text(self.bubble_msg, -1)
        tw, th = layout.get_pixel_size()
        return layout, tw, th

    def _bubble_place(self, bw: float, bh: float):
        """Memilih sisi gelembung yang tidak menutupi kapsul, flyout, maupun tepi layar."""
        screen = self.get_screen()
        sw, sh = screen.get_width(), screen.get_height()
        fsz = float(self.cfg["fab_size"])
        fx, fy = self.fab_x, self.fab_y
        fcx, fcy = fx + fsz / 2.0, fy + fsz / 2.0
        cap = self._capsule_geometry(full=True)
        cap_rect = (cap[0] - 4, cap[1] - 4, cap[2] + 8, cap[3] + 8)
        d = cap[4]
        pop = None
        if self.popover is not None:
            pr = self._popover_rect()
            if pr:
                pop = (pr[0] - 4, pr[1] - 4, pr[2] + 8, pr[3] + 8)
        gap = 12.0
        m = 8.0
        order = {"right": ["left", "top", "bottom", "right"],
                 "left": ["right", "top", "bottom", "left"],
                 "down": ["top", "left", "right", "bottom"],
                 "up": ["bottom", "left", "right", "top"]}[d]

        def cand(side):
            if side == "left":
                x, y = fx - gap - bw, fcy - bh / 2.0
                y = max(m, min(sh - bh - m, y))
                return x, y, "right", max(14.0, min(bh - 14.0, fcy - y))
            if side == "right":
                x, y = fx + fsz + gap, fcy - bh / 2.0
                y = max(m, min(sh - bh - m, y))
                return x, y, "left", max(14.0, min(bh - 14.0, fcy - y))
            if side == "top":
                x, y = fcx - bw / 2.0, fy - gap - bh
                x = max(m, min(sw - bw - m, x))
                return x, y, "bottom", max(16.0, min(bw - 16.0, fcx - x))
            x, y = fcx - bw / 2.0, fy + fsz + gap
            x = max(m, min(sw - bw - m, x))
            return x, y, "top", max(16.0, min(bw - 16.0, fcx - x))

        def penalty(c):
            rect = (c[0], c[1], bw, bh)
            pen = rect_overlap_area(rect, cap_rect)
            if pop:
                pen += rect_overlap_area(rect, pop)
            if rect[0] < m or rect[1] < m or rect[0] + bw > sw - m or rect[1] + bh > sh - m:
                pen += 1e6
            return pen

        if self.bubble_side in order:               # pertahankan sisi sebelumnya bila masih aman (anti-goyang)
            c = cand(self.bubble_side)
            if penalty(c) == 0:
                return c
        best = None
        for side in order:
            c = cand(side)
            p = penalty(c)
            if p == 0:
                self.bubble_side = side
                return c
            if best is None or p < best[0]:
                best = (p, side, c)
        self.bubble_side = best[1]
        return best[2]

    def _draw_bubble(self, cr, t, now):
        if self.bubble_prog < 0.02 or not self.bubble_msg:
            return
        layout, tw, th = self._bubble_text_layout(cr)
        bw, bh = tw + 26.0, th + 18.0
        bx, by, tail, tpos = self._bubble_place(bw, bh)
        pr = self.bubble_prog
        e = pr if pr >= 1.0 else pr * pr * (3 - 2 * pr)
        pop = 0.82 + 0.18 * e + (0.05 * math.sin(min(1.0, pr) * math.pi) if pr < 1.0 else 0.0)
        # titik tumpu animasi = ujung ekor (dekat FAB)
        if tail == "right":
            ax, ay = bx + bw + 7, by + tpos
        elif tail == "left":
            ax, ay = bx - 7, by + tpos
        elif tail == "bottom":
            ax, ay = bx + tpos, by + bh + 7
        else:
            ax, ay = bx + tpos, by - 7
        cr.save()
        cr.translate(ax, ay)
        cr.scale(pop, pop)
        cr.translate(-ax, -ay)
        a = min(1.0, pr * 1.3)
        rounded_rect(cr, bx, by + 2, bw, bh, 12)
        set_color(cr, (0, 0, 0), 0.22 * a)
        cr.fill()
        rounded_rect(cr, bx, by, bw, bh, 12)
        set_color(cr, t["sf"], 0.98 * a)
        cr.fill_preserve()
        set_color(cr, t["ac"], 0.9 * a)
        cr.set_line_width(1.3)
        cr.stroke()
        if tail == "right":
            tri = [(bx + bw, by + tpos - 6), (bx + bw, by + tpos + 6), (bx + bw + 7, by + tpos)]
            cover = (bx + bw - 1.6, by + tpos - 5, 3.2, 10)
        elif tail == "left":
            tri = [(bx, by + tpos - 6), (bx, by + tpos + 6), (bx - 7, by + tpos)]
            cover = (bx - 1.6, by + tpos - 5, 3.2, 10)
        elif tail == "bottom":
            tri = [(bx + tpos - 6, by + bh), (bx + tpos + 6, by + bh), (bx + tpos, by + bh + 7)]
            cover = (bx + tpos - 5, by + bh - 1.6, 10, 3.2)
        else:
            tri = [(bx + tpos - 6, by), (bx + tpos + 6, by), (bx + tpos, by - 7)]
            cover = (bx + tpos - 5, by - 1.6, 10, 3.2)
        cr.move_to(*tri[0])
        cr.line_to(*tri[2])
        cr.line_to(*tri[1])
        set_color(cr, t["ac"], 0.9 * a)
        cr.set_line_width(1.3)
        cr.stroke_preserve()
        cr.close_path()
        set_color(cr, t["sf"], 0.98 * a)
        cr.fill()
        cr.rectangle(*cover)
        set_color(cr, t["sf"], 0.98 * a)
        cr.fill()
        set_color(cr, t["tx"], a)
        cr.move_to(bx + 13, by + 9)
        PangoCairo.show_layout(cr, layout)
        cr.restore()

    def _draw_tooltip(self, cr, label, ax, ay, d, t):
        fsz = float(self.cfg["fab_size"])
        screen = self.get_screen()
        sw, sh = screen.get_width(), screen.get_height()
        label = ellipsize(cr, label, 10, 190, bold=True)
        tw = text_width(cr, label, 10, True)
        w, h = tw + 18, 22.0
        off = fsz / 2.0 + 8
        if d in ("left", "right"):
            x, y = ax - w / 2.0, ay - off - h
            if y < 6:
                y = ay + off
        else:
            y = ay - h / 2.0
            x = ax - off - w if ax > sw / 2.0 else ax + off
        x = max(6.0, min(sw - w - 6.0, x))
        y = max(6.0, min(sh - h - 6.0, y))
        rounded_rect(cr, x, y, w, h, 8)
        set_color(cr, t["sf"], 0.98)
        cr.fill_preserve()
        set_color(cr, t["ac"], 0.7)
        cr.set_line_width(1.0)
        cr.stroke()
        draw_text(cr, label, x + w / 2.0, y + 15, size=10, bold=True, color=t["tx"], align="center")

    # ------------------------------------------------------------
    # Loop animasi
    # ------------------------------------------------------------
    def on_tick(self):
        """Animasi hover-to-expand, hysteresis, maskot, auto-close flyout, sinkron tema."""
        now = time.monotonic()
        dt = min(0.1, max(0.01, now - self._last_tick))
        self._last_tick = now
        force = False

        if now - self.last_prefs_check > 1.5:
            self.last_prefs_check = now
            th = load_pockyraa_theme()
            if th != self.pockyraa_theme:
                self.pockyraa_theme = th
                force = True

        hov = self.hover_inside and not self.dragging
        if hov and not self._was_hover:
            self.hover_since = now
            self.mood = "sleepy" if is_night(current_hour()) else "fire"
            self._pick_message()
            if now - self.winsvc.updated > 1.5:
                self.winsvc.refresh_async()
        self._was_hover = hov

        if self.popover == "recent" and now - self.winsvc.updated > 2.0 and not self.winsvc.busy:
            self.winsvc.refresh_async(self.queue_draw)

        # flyout menutup sendiri bila kursor menjauh (kecuali sedang ada menu klik-kanan)
        if self.popover is not None and not self.hover_inside and not self._menu_open and not self.dragging:
            if self.pop_out_since is None:
                self.pop_out_since = now
            elif now - self.pop_out_since > (3.0 if self.popover == "setting" else 1.1):
                self.popover = None
                self.pop_out_since = None
                force = True
        else:
            self.pop_out_since = None

        if now - self.last_desk_check > 0.6:
            self.last_desk_check = now
            self.desktop_on = self._desktop_active()
        busy = (self.locked or self.popover is not None or self.aux is not None or self._menu_open or self.dragging)
        if self.hover_inside and self.hide_prog < 0.5:
            self.revealed_until = max(self.revealed_until, now + 2.5)
        hide_tgt = 0.0 if busy or self.desktop_on or now < self.revealed_until else 1.0
        moving = self.hide_prog != hide_tgt
        self.hide_prog += (hide_tgt - self.hide_prog) * (1.0 - math.exp(-14.0 * dt))
        if abs(hide_tgt - self.hide_prog) < 0.01:
            self.hide_prog = hide_tgt
        want_open = ((self.locked or self.hover_inside or self.popover is not None or now < self.leave_deadline)
                     and not self.dragging and self.hide_prog < 0.3)
        tgt = 1.0 if want_open else 0.0
        self.expand_prog += (tgt - self.expand_prog) * (1.0 - math.exp(-15.0 * dt))
        if abs(tgt - self.expand_prog) < 0.005:
            self.expand_prog = tgt

        over_item = self.hover_id is not None and (self.hover_id.startswith("btn:") or self.hover_id.startswith("pin:"))
        want_bubble = (self.cfg.get("mascot", True) and hov and self.popover is None and not over_item
                       and now - self.hover_since > 0.32 and self.aux is None)
        if want_bubble and now - self.msg_time > 7.0:
            self._pick_message()
            self.bubble_prog = min(self.bubble_prog, 0.55)
        btgt = 1.0 if want_bubble else 0.0
        self.bubble_prog += (btgt - self.bubble_prog) * (1.0 - math.exp(-13.0 * dt))
        if abs(btgt - self.bubble_prog) < 0.01:
            self.bubble_prog = btgt

        self._update_input_region()
        if force or moving or want_open or self.expand_prog > 0.0 or self.bubble_prog > 0.0 or self.dragging:
            if force:
                self.queue_draw()
            else:
                self._damage()
        return True

    # ------------------------------------------------------------
    # Menggambar
    # ------------------------------------------------------------
    def on_draw(self, _widget, cr: cairo.Context):
        """Menggambar FAB cakar, mata PoKo, kapsul bar, flyout, tooltip, dan gelembung."""
        t = self._theme()
        self.hitboxes = []
        now = time.monotonic()

        cr.save()
        cr.set_operator(cairo.OPERATOR_CLEAR)
        cr.paint()
        cr.restore()

        fsz = float(self.cfg["fab_size"])
        cap_x, cap_y, cap_w, cap_h, d, slot = self._capsule_geometry()
        r = min(cap_w, cap_h) / 2.0
        p = self.expand_prog
        mascot = bool(self.cfg.get("mascot", True))

        maroon, pink = (0.54, 0.14, 0.25), t["ac"]
        fcx, fcy = self.fab_x + fsz / 2.0, self.fab_y + fsz / 2.0
        hp = self.hide_prog
        if hp > 0.0:
            hx, hy = self._hidden_center()
            fcx, fcy = fcx + (hx - fcx) * hp, fcy + (hy - fcy) * hp

        if p > 0.02:
            rects = [r for _d, r in self._arm_rects()]
            arms = self._arms()
            if len(arms) == 2 and (set(arms) <= {"left", "right"} or set(arms) <= {"up", "down"}):
                rects = [(cap_x, cap_y, cap_w, cap_h)]
            for x, y, w, h in rects:
                thin = 3.0 * p
                if w >= h:
                    y, h = y + thin, h - 2 * thin
                else:
                    x, w = x + thin, w - 2 * thin
                rad = min(w, h) / 2.0
                rounded_rect(cr, x, y + 2, w, h, rad)
                set_color(cr, (0, 0, 0), 0.28)
                cr.fill()
                rounded_rect(cr, x, y, w, h, rad)
                set_color(cr, (0.11, 0.06, 0.08), 0.95)
                cr.fill()
                rounded_rect(cr, x + 0.5, y + 0.5, w - 1, h - 1, rad)
                set_color(cr, pink, 0.20)
                cr.set_line_width(1.0)
                cr.stroke()

        for grow, alpha in ((5.0, 0.10), (2.5, 0.18)):  # pendar
            cr.arc(fcx, fcy, fsz * 0.45 + grow, 0, 2 * math.pi)
            set_color(cr, maroon, alpha)
            cr.fill()
        cr.arc(fcx, fcy, fsz * 0.45, 0, 2 * math.pi)
        mp = max(0.0, min(1.0, p * 1.6)) if mascot else 0.0
        # latar digelapkan saat PoKo tampil agar kepalanya tetap kontras
        set_color(cr, tuple(c + (k - c) * mp for c, k in zip(maroon, (0.14, 0.08, 0.10))), 1.0)
        cr.fill_preserve()
        set_color(cr, pink, 0.95 if self.locked or hp > 0.5 else 0.30)
        cr.set_line_width(2.0 if self.locked else 1.2)
        cr.stroke()
        if hp < 0.6:
            if mp < 0.99:
                draw_icon(cr, "paw", fcx, fcy, fsz * 0.56, (1.0, 0.91, 0.93), (1.0, 0.91, 0.93), (1.0 - hp) * (1.0 - mp))
            if mp > 0.01:
                dx, dy = self.mouse[0] - fcx, self.mouse[1] - fcy
                dist = math.hypot(dx, dy) + 1e-4
                k = min(dist / 120.0, 1.0) * 1.8
                draw_poko_head(cr, fcx, fcy, fsz * (0.66 + 0.14 * mp), 0.0, (dx / dist * k, dy / dist * k),
                               "sleepy" if self.mood == "sleepy" else "idle", mp,
                               t["warn"] if self.mood == "fire" else (0.98, 0.99, 0.99))

        # Item kapsul (tombol bawaan + pin) muncul bertahap saat kapsul memanjang
        items, _total, slot = self._bar_layout()
        lengths = {arm: max(r[2], r[3]) for arm, r in self._arm_rects()}
        tip = None
        if p > 0.02:
            for it in items:
                c, d = it["c"], it["d"]
                a = (lengths[d] - (fsz + c - slot * 0.45)) / (slot * 0.9)
                a = max(0.0, min(1.0, a))
                if a <= 0.02:
                    continue
                bx, by = self._item_xy(c, d)
                if it["kind"] == "sep":
                    ln = slot * 0.46
                    set_color(cr, t["ln"], 0.55 * a)
                    cr.set_line_width(1.2)
                    if d in ("left", "right"):
                        cr.move_to(bx, by - ln / 2.0)
                        cr.line_to(bx, by + ln / 2.0)
                    else:
                        cr.move_to(bx - ln / 2.0, by)
                        cr.line_to(bx + ln / 2.0, by)
                    cr.stroke()
                    continue
                hid = f"btn:{it['id']}" if it["kind"] == "btn" else f"pin:{it['idx']}"
                is_hov = (self.hover_id == hid) or (it["kind"] == "btn" and self.popover == it["id"])
                # Ikon membesar halus saat pointer mendekat
                near = math.hypot(self.mouse[0] - bx, self.mouse[1] - by)
                mag = 1.0 + 0.22 * max(0.0, 1.0 - near / (slot * 1.3))
                if is_hov:
                    cr.arc(bx, by, slot * 0.37 * mag, 0, 2 * math.pi)
                    set_color(cr, t["ac"], a)
                    cr.fill()
                fg = t["onac"] if is_hov else t["tx"]
                if it["kind"] == "btn":
                    draw_icon(cr, it["icon"], bx, by, slot * 0.46 * mag, fg, t["onac"] if is_hov else t["ac"], a)
                    cb = (lambda bid=it["id"]: self._on_bar_button(bid))
                    rcb = None
                else:
                    draw_pin_icon(cr, it["fav"], bx, by, slot * 0.52 * mag, fg, t["onac"] if is_hov else t["ac"], a)
                    cb = (lambda f=it["fav"]: self._launch_pin(f))
                    rcb = (lambda ev, f=it["fav"]: self._pin_menu(f, ev))
                if a > 0.9:
                    self.hitboxes.append({"x": bx - slot / 2.0, "y": by - slot / 2.0, "w": slot, "h": slot,
                                          "id": hid, "cb": cb, "rcb": rcb})
                if is_hov and self.hover_id == hid:
                    tip = (it["label"], bx, by, d)

        if self.popover is not None:
            pr = self._popover_rect()
            if pr:
                px, py, pw, ph = pr
                if self.popover == "recent":
                    self._draw_recent_popover(cr, px, py, pw, ph, t)
                elif self.popover == "favorite":
                    self._draw_favorite_popover(cr, px, py, pw, ph, t)
                elif self.popover == "setting":
                    self._draw_setting_popover(cr, px, py, pw, ph, t)
        elif tip is not None:
            self._draw_tooltip(cr, tip[0], tip[1], tip[2], tip[3], t)

        if mascot and hp < 0.1 and not self.locked:
            self._draw_bubble(cr, t, now)
        return False

    def _draw_popover_frame(self, cr, px, py, pw, ph, title, t):
        rounded_rect(cr, px, py, pw, ph, 14)
        set_color(cr, t["bg"], 0.98)
        cr.fill()
        rounded_rect(cr, px + 0.5, py + 0.5, pw - 1, ph - 1, 14)
        set_color(cr, t["tx"], 0.11)
        cr.set_line_width(1.0)
        cr.stroke()
        draw_text(cr, title, px + 14, py + 22, size=11, bold=True, color=t["tx"])

    def _recent_files(self) -> list:
        now = time.monotonic()
        if now - getattr(self, "_files_at", -9.0) > 5.0:
            self._files_at = now
            try:
                found = sorted(Gtk.RecentManager.get_default().get_items(), key=lambda i: i.get_modified(), reverse=True)
                self._files = [(i.get_display_name(), i.get_uri()) for i in found if i.exists()][:2]
            except Exception:
                self._files = []
        return self._files

    def _draw_recent_popover(self, cr, px, py, pw, ph, t):
        """Flyout daftar: jendela yang sedang terbuka dan berkas terakhir."""
        self._draw_popover_frame(cr, px, py, pw, ph, "Sedang terbuka", t)
        ws = self.winsvc

        def row(y, hid, title, sub, icon_draw, cb, rcb=None):
            if self.hover_id == hid:
                rounded_rect(cr, px + 8, y, pw - 16, 38, 10)
                set_color(cr, t["sf2"])
                cr.fill()
            icon_draw(px + 28, y + 19)
            draw_text(cr, ellipsize(cr, title, 10, pw - 66, bold=True), px + 50, y + 17, size=10, bold=True, color=t["tx"])
            draw_text(cr, ellipsize(cr, sub, 8, pw - 66), px + 50, y + 31, size=8, color=t["tx3"] if "tx3" in t else t["tx2"])
            self.hitboxes.append({"x": px + 8, "y": y, "w": pw - 16, "h": 38, "id": hid, "cb": cb, "rcb": rcb})

        y = py + 36.0
        if not ws.wins:
            msg = "Memuat jendela..." if not ws.loaded else "Butuh xprop atau wmctrl" if ws.error else "Tidak ada jendela aktif"
            draw_text(cr, msg, px + 16, y + 22, size=10, color=t["tx2"])
            y += 40
        for i, win in enumerate(ws.wins[:4]):
            row(y, f"rec:{i}", win["title"], win["app_name"],
                lambda cx, cy, w=win: draw_app_icon(cr, resolve_window_icon(w), cx, cy, 24.0, guess_icon(w["class"]), t["tx"], t["ac"], 1.0),
                lambda wid=win["id"]: (focus_window(wid), setattr(self, "popover", None)),
                lambda ev, w=win: self._window_menu(w, ev))
            y += 40
        files = self._recent_files()
        if files:
            draw_text(cr, "Terakhir digunakan", px + 16, y + 22, size=11, bold=True, color=t["tx"])
            y += 34
            for i, (name, uri) in enumerate(files):
                row(y, f"file:{i}", name, "Berkas",
                    lambda cx, cy: draw_icon(cr, "paw", cx, cy, 18.0, t["ac"], t["ac"], 0.8),
                    lambda u=uri: (spawn_uri(u), setattr(self, "popover", None)))
                y += 40

    def _draw_favorite_popover(self, cr, px, py, pw, ph, t):
        """Flyout pin: klik = buka, klik kanan = naik/turun/ubah/lepas, '+ Tambah' = pemilih aplikasi."""
        self._draw_popover_frame(cr, px, py, pw, ph, "Favorit (Pin Dock)", t)
        favs = self.favorites[:10]
        if not favs:
            draw_text(cr, "Belum ada aplikasi yang disematkan.", px + 14, py + 56, size=10, color=t["tx2"])
            draw_text(cr, "Klik '+ Tambah', atau klik kanan ikon di", px + 14, py + 76, size=9, color=t["tx2"])
            draw_text(cr, "Recent / hasil Search > '+ Dock'.", px + 14, py + 90, size=9, color=t["tx2"])
        for idx, fav in enumerate(favs):
            iy = py + 34 + idx * 32
            hid = f"fav:{idx}"
            is_hov = (self.hover_id == hid)
            rounded_rect(cr, px + 12, iy, pw - 24, 28, 8)
            set_color(cr, t["ac"] if is_hov else t["sf2"])
            cr.fill()
            draw_pin_icon(cr, fav, px + 28, iy + 14, 20, t["onac"] if is_hov else t["ac"], t["ac"])
            draw_text(cr, ellipsize(cr, fav["label"], 10, pw - 80, True), px + 46, iy + 18, size=10, bold=True,
                      color=t["onac"] if is_hov else t["tx"])
            if idx < len(self._bar_pins()):
                cr.arc(px + pw - 22, iy + 14, 2.4, 0, 2 * math.pi)
                set_color(cr, t["onac"] if is_hov else t["ac"], 0.8)
                cr.fill()
            self.hitboxes.append({
                "x": px + 12, "y": iy, "w": pw - 24, "h": 28, "id": hid,
                "cb": lambda f=fav: (self._launch_pin(f), setattr(self, "popover", None)),
                "rcb": lambda ev, f=fav: self._pin_menu(f, ev),
            })
        if len(self.favorites) > 10:
            draw_text(cr, f"+{len(self.favorites) - 10} lainnya (lihat dock.txt)", px + 14, py + ph - 52, size=9, color=t["tx2"])
        ay = py + ph - 38
        hov = (self.hover_id == "fav:add")
        rounded_rect(cr, px + 12, ay, pw - 24, 26, 8)
        set_color(cr, t["ac"] if hov else t["sf"])
        cr.fill()
        draw_icon(cr, "plus", px + 30, ay + 13, 16, t["onac"] if hov else t["ac"], t["ac"])
        draw_text(cr, "Tambah aplikasi...", px + 46, ay + 17, size=10, bold=True, color=t["onac"] if hov else t["tx"])
        self.hitboxes.append({
            "x": px + 12, "y": ay, "w": pw - 24, "h": 26, "id": "fav:add",
            "cb": lambda: (setattr(self, "popover", None), self.open_aux("pick")), "rcb": None,
        })

    # --- Setting ---
    def _setting_sections(self):
        cfg, vis = self.cfg, self.cfg.get("visible", {})
        secs = [
            ("Arah Ekspansi Kapsul", 5, [
                (f"set:dir:{k}", k.capitalize(), cfg["direction"] == k, (lambda k=k: self._set_cfg("direction", k)))
                for k in ("auto", "left", "right", "up", "down")]),
            ("Ukuran FAB", 3, [
                (f"set:sz:{s}", f"{s}px", int(cfg["fab_size"]) == s, (lambda s=s: self._set_cfg("fab_size", s)))
                for s in (40, 46, 54)]),
            ("Tema (Sync / Manual)", 3, [
                (f"set:th:{k}", k.capitalize(), cfg["theme_override"] == k, (lambda k=k: self._set_cfg("theme_override", k)))
                for k in ("sync", "poko", "mint", "shadow", "gosh", "pastel", "neon")]),
            ("Tampilkan / Sembunyikan Tombol", 2, [
                (f"set:vis:{b['id']}", f"{b['label']}: {'ON' if vis.get(b['id'], True) else 'OFF'}",
                 vis.get(b["id"], True), (lambda bid=b["id"]: self._toggle_btn_visibility(bid)))
                for b in BUILTIN_BUTTONS if b["id"] != "setting"]),
            ("Maskot & Pin", 2, [
                ("set:mascot", f"Maskot PoKo: {'ON' if cfg.get('mascot', True) else 'OFF'}", cfg.get("mascot", True),
                 (lambda: self._set_cfg("mascot", not self.cfg.get("mascot", True)))),
                ("set:pins", f"Pin di bar: {'ON' if cfg.get('bar_pins', True) else 'OFF'}", cfg.get("bar_pins", True),
                 (lambda: self._set_cfg("bar_pins", not self.cfg.get("bar_pins", True))))]),
            ("Jumlah pin di bar", 3, [
                (f"set:maxpins:{n}", str(n), int(cfg.get("bar_pins_max", 5)) == n, (lambda n=n: self._set_cfg("bar_pins_max", n)))
                for n in (3, 5, 8)]),
        ]
        return secs

    def _setting_height(self) -> int:
        h = 34
        for _label, cols, opts in self._setting_sections():
            h += 16 + ((len(opts) + cols - 1) // cols) * 26 + 6
        return h + 38

    def _draw_setting_popover(self, cr, px, py, pw, ph, t):
        self._draw_popover_frame(cr, px, py, pw, ph, "Setting PockyRaa-Dock", t)
        y = py + 34.0
        for label, cols, opts in self._setting_sections():
            draw_text(cr, label, px + 14, y + 10, size=9, bold=True, color=t["tx2"])
            y += 16
            cw = (pw - 28 - (cols - 1) * 4) / cols
            for i, (hid, text, active, cb) in enumerate(opts):
                x = px + 14 + (i % cols) * (cw + 4)
                yy = y + (i // cols) * 26
                rounded_rect(cr, x, yy, cw, 22, 6)
                set_color(cr, t["ac"] if active else t["sf2"])
                cr.fill()
                draw_text(cr, ellipsize(cr, text, 8, cw - 6, True), x + cw / 2.0, yy + 15, size=8, bold=True,
                          color=t["onac"] if active else t["tx"], align="center")
                self.hitboxes.append({"x": x, "y": yy, "w": cw, "h": 22, "id": hid, "cb": cb, "rcb": None})
            y += ((len(opts) + cols - 1) // cols) * 26 + 6
        by = py + ph - 32
        rounded_rect(cr, px + 14, by, pw - 28, 22, 6)
        set_color(cr, t["sf"])
        cr.fill()
        draw_text(cr, "Selesai / Tutup", px + pw / 2.0, by + 15, size=9, bold=True, color=t["tx"], align="center")
        self.hitboxes.append({"x": px + 14, "y": by, "w": pw - 28, "h": 22, "id": "set:close",
                              "cb": lambda: setattr(self, "popover", None), "rcb": None})

    def _set_cfg(self, key: str, value):
        self.cfg[key] = value
        save_config(self.cfg)
        self._update_input_region(force=True)
        self.queue_draw()

    def _toggle_btn_visibility(self, bid: str):
        vis = self.cfg.setdefault("visible", {})
        vis[bid] = not vis.get(bid, True)
        save_config(self.cfg)
        self._update_input_region(force=True)
        self.queue_draw()

    # ------------------------------------------------------------
    # Aksi tombol & menu klik kanan
    # ------------------------------------------------------------
    def _launch_pin(self, fav: dict):
        launch_command(fav["cmd"])

    def _on_bar_button(self, bid: str):
        """Aksi saat tombol di dalam kapsul diklik."""
        if bid == "home":
            toggle_show_desktop()
            self.popover = None
        elif bid == "recent":
            if self.popover == "recent":
                self.popover = None
            else:
                self.winsvc.refresh_async(self.queue_draw)
                self.popover = "recent"
        elif bid == "favorite":
            if self.popover == "favorite":
                self.popover = None
            else:
                self.favorites = load_favorites()
                self.popover = "favorite"
        elif bid == "search":
            self.popover = None
            self.open_aux("search")
        elif bid == "quick":
            self.popover = None
            self.open_aux("quick")
        elif bid == "files":
            spawn_detached('thunar "$HOME" 2>/dev/null || xdg-open "$HOME"')
            self.popover = None
        elif bid == "browser":
            spawn_detached("x-www-browser 2>/dev/null || xdg-open https://www.google.com")
            self.popover = None
        elif bid == "terminal":
            spawn_detached("x-terminal-emulator")
            self.popover = None
        elif bid == "setting":
            self.popover = None if self.popover == "setting" else "setting"
        self._update_input_region(force=True)
        self.queue_draw()

    def _show_menu(self, entries, event):
        menu = Gtk.Menu()
        for e in entries:
            if e is None:
                menu.append(Gtk.SeparatorMenuItem())
                continue
            mi = Gtk.MenuItem(label=e[0])
            mi.connect("activate", lambda _w, cb=e[1]: cb())
            menu.append(mi)
        self._menu_open = True
        self._menu = menu
        menu.connect("deactivate", lambda *_: GLib.timeout_add(250, self._menu_closed))
        menu.show_all()
        menu.popup_at_pointer(event)

    def _menu_closed(self):
        self._menu_open = False
        return False

    def _pin_menu(self, fav: dict, event):
        idx = self.favorites.index(fav) if fav in self.favorites else -1
        entries = [("Buka", lambda: self._launch_pin(fav)), None]
        if idx > 0:
            entries.append(("Geser ke depan", lambda: self._move_pin(idx, -1)))
        if 0 <= idx < len(self.favorites) - 1:
            entries.append(("Geser ke belakang", lambda: self._move_pin(idx, 1)))
        entries += [("Ubah nama / perintah...", lambda: self._edit_pin(fav)), None,
                    ("Lepas dari dock", lambda: self.toggle_pin(fav))]
        self._show_menu(entries, event)

    def _window_menu(self, win: dict, event):
        spec = pin_spec_from_window(win)
        pinned = self.is_pinned(spec["cmd"])
        self._show_menu([
            ("Fokus jendela", lambda: (focus_window(win["id"]), setattr(self, "popover", None))),
            ("Lepas dari dock" if pinned else "Taruh di dock", lambda: self.toggle_pin(spec)),
            None,
            ("Tutup jendela", lambda: (close_window(win["id"]), GLib.timeout_add(500, lambda: (self.winsvc.refresh_async(self.queue_draw), False)[1]))),
        ], event)

    def _general_menu(self, event):
        self._show_menu([
            ("Search...", lambda: self.open_aux("search")),
            ("Quick Command...", lambda: self.open_aux("quick")),
            ("Tambah aplikasi ke dock...", lambda: self.open_aux("pick")),
            None,
            ("Buka Setting Dock", lambda: setattr(self, "popover", "setting")),
            ("Edit Favorit (dock.txt)", lambda: open_path(str(FAV_FILE))),
            None,
            ("Tutup PockyRaa-Dock", lambda: Gtk.main_quit()),
        ], event)

    # ------------------------------------------------------------
    # Input mouse
    # ------------------------------------------------------------
    def _hit(self, px, py):
        for hb in reversed(self.hitboxes):
            if hb["x"] <= px <= hb["x"] + hb["w"] and hb["y"] <= py <= hb["y"] + hb["h"]:
                return hb
        return None

    def on_motion(self, _widget, event):
        """Menangani drag FAB dan deteksi hover-to-expand."""
        self._wake()
        px, py = float(event.x), float(event.y)
        self.mouse = (px, py)
        if self.dragging:
            dx = event.x_root - self.drag_start_x
            dy = event.y_root - self.drag_start_y
            if math.hypot(dx, dy) > 4:
                self.drag_moved = True
            screen = self.get_screen()
            fsz = self.cfg["fab_size"]
            self.fab_x = max(4.0, min(screen.get_width() - fsz - 4.0, self.drag_orig_fx + dx))
            self.fab_y = max(4.0, min(screen.get_height() - fsz - 4.0, self.drag_orig_fy + dy))
            return True

        cap_x, cap_y, cap_w, cap_h, d, _ = self._capsule_geometry()
        in_cap = (cap_x <= px <= cap_x + cap_w) and (cap_y <= py <= cap_y + cap_h)
        in_pop = False
        if self.popover is not None:
            pr = self._popover_rect()
            if pr:
                in_pop = (pr[0] <= px <= pr[0] + pr[2]) and (pr[1] <= py <= pr[1] + pr[3])
        self.hover_inside = (in_cap or in_pop) and self.hide_prog < 0.5
        if self.hover_inside:
            self.leave_deadline = time.monotonic() + 0.22
        hb = self._hit(px, py)
        new_hov = hb["id"] if hb else None
        if new_hov != self.hover_id:
            self.hover_id = new_hov
            self._damage()
        return False

    def on_leave(self, _widget, _event):
        """Mengaktifkan hysteresis sebelum kapsul menutup kembali."""
        self._wake()
        self.hover_inside = False
        self.hover_id = None
        self.leave_deadline = time.monotonic() + 0.22
        return False

    def on_button_press(self, _widget, event):
        """Klik kiri: drag FAB / tombol / flyout. Klik kanan: menu konteks."""
        self._wake()
        px, py = float(event.x), float(event.y)
        if event.button == 3:
            hb = self._hit(px, py)
            if hb is not None and hb.get("rcb") is not None:
                hb["rcb"](event)
            else:
                self._general_menu(event)
            return True
        if event.button == 1 and self.hide_prog > 0.5:
            self.revealed_until = time.monotonic() + 4.0
            return True
        if event.button == 1:
            hb = self._hit(px, py)
            if hb is not None:
                hb["cb"]()
                self._update_input_region(force=True)
                self.queue_draw()
                return True
            fsz = self.cfg["fab_size"]
            if self.fab_x <= px <= self.fab_x + fsz and self.fab_y <= py <= self.fab_y + fsz:
                self.dragging = True
                self.drag_moved = False
                self.drag_start_x = event.x_root
                self.drag_start_y = event.y_root
                self.drag_orig_fx = self.fab_x
                self.drag_orig_fy = self.fab_y
                self._update_input_region(force=True)
                return True
        return False

    def on_button_release(self, _widget, _event):
        """Akhiri drag & simpan posisi. Klik tanpa geser = PoKo ganti omongan."""
        self._wake()
        if self.dragging:
            self.dragging = False
            if self.drag_moved:
                self.cfg["x"] = round(self.fab_x, 1)
                self.cfg["y"] = round(self.fab_y, 1)
                save_config(self.cfg)
            else:
                self.locked = not self.locked
                self.revealed_until = time.monotonic() + 2.5
            self._update_input_region(force=True)
            self.queue_draw()
            return True
        return False


# ============================================================
# 10. ENTRY POINT
# ============================================================
def _log_errors():
    """Tanpa terminal, simpan pesan error (termasuk dari X11) ke dock.log."""
    if sys.stderr is not None and sys.stderr.isatty():
        return
    try:
        path = Path.home() / ".local/state/pockyraa/dock.log"
        path.parent.mkdir(parents=True, exist_ok=True)
        big = path.exists() and path.stat().st_size > 200_000
        log = open(path, "w" if big else "a")
        log.write(time.strftime("\n--- dock mulai %Y-%m-%d %H:%M:%S ---\n"))
        log.flush()
        os.dup2(log.fileno(), 2)
    except OSError:
        pass


def main():
    # fungsi GTK usang masih bekerja di GTK 3; peringatannya hanya mengotori log
    warnings.filterwarnings("ignore", category=DeprecationWarning)
    _log_errors()
    """Menjalankan jendela GTK PockyRaa-Dock (FAB -> Kapsul)."""
    dock = PockyRaaFABDock()
    dock.show_all()
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, lambda: (Gtk.main_quit(), False)[1])
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, lambda: (Gtk.main_quit(), False)[1])
    Gtk.main()


if __name__ == "__main__":
    main()
