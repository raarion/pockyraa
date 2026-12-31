#!/usr/bin/env python3
"""
PockyRaa Menu v1.0 — menu aplikasi yang muncul dari tombol tangan slime Poko.
"""
from __future__ import annotations

import warnings
import argparse
import ast
import gc
import json
import logging
import math
import operator
import os
import re
import shlex
import shutil
import socket
import subprocess
import sys
import threading
import time
from collections import OrderedDict
from pathlib import Path
from string import Template
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango  # noqa: E402
import cairo  # noqa: E402

# Mulai dari folder rumah, agar terminal dan aplikasi yang diluncurkan tidak mewarisi folder pemanggil.
os.chdir(os.path.expanduser("~"))

__version__ = "2.0.0"
APP_ID = "id.pockyraa.Menu"
log = logging.getLogger("pockyraa.menu")

# ============================================================
# KONSTANTA & PATH
# ============================================================
HOME = Path.home()
CACHE_DIR = HOME / ".cache" / "pockyraa"
STATE_DIR = HOME / ".local" / "state" / "pockyraa"
PREFS_FILE = STATE_DIR / "prefs.txt"             # dipakai bersama PockyRaa
MENU_OPTS_FILE = STATE_DIR / "menu_prefs.txt"
FAVORITES_FILE = CACHE_DIR / "menu_favorites.txt"
RECENT_FILE = CACHE_DIR / "menu_recent.txt"
INDEX_FILE = CACHE_DIR / "menu_index.json"
BLUR_STAMP = Path(os.environ.get("XDG_RUNTIME_DIR") or CACHE_DIR) / "pockyraa-menu-blur"

MARGIN = 30            # jarak dari tepi layar (px)
WIDTH_RATIO = 0.30     # 30% lebar monitor
MIN_WIDTH = 400        # batas bawah agar tetap terbaca di layar kecil
MAX_RECENT = 20
ICON_CACHE_SIZE = 140  # jumlah ikon maksimum di memori
INDEX_VERSION = 3

THEMES: Dict[str, Dict[str, Tuple[float, float, float]]] = {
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
        "bg": (0.071, 0.110, 0.090), "sf": (0.102, 0.149, 0.122),
        "sf2": (0.137, 0.192, 0.157), "ln": (0.694, 0.925, 0.769),
        "tx": (0.945, 0.984, 0.953), "tx2": (0.710, 0.851, 0.761),
        "tx3": (0.498, 0.643, 0.553), "ac": (0.376, 0.847, 0.569),
        "onac": (0.051, 0.094, 0.071), "warn": (0.945, 0.620, 0.310),
    },
    "shadow": {
        "bg": (0.035, 0.035, 0.043), "sf": (0.082, 0.082, 0.098),
        "sf2": (0.125, 0.125, 0.149), "ln": (0.450, 0.450, 0.550),
        "tx": (0.957, 0.957, 0.965), "tx2": (0.631, 0.631, 0.675),
        "tx3": (0.443, 0.443, 0.486), "ac": (0.541, 0.769, 1.000),
        "onac": (0.035, 0.035, 0.043), "warn": (0.945, 0.620, 0.310),
    },
    "gosh": {
        "bg": (0.984, 0.984, 0.992), "sf": (0.937, 0.937, 0.953),
        "sf2": (0.886, 0.886, 0.910), "ln": (0.550, 0.550, 0.620),
        "tx": (0.075, 0.075, 0.090), "tx2": (0.345, 0.345, 0.386),
        "tx3": (0.553, 0.553, 0.596), "ac": (0.180, 0.439, 0.890),
        "onac": (1.0, 1.0, 1.0), "warn": (0.890, 0.439, 0.180),
    },
    "pastel": {
        "bg": (0.345, 0.137, 0.196), "sf": (0.412, 0.180, 0.251),
        "sf2": (0.494, 0.227, 0.310), "ln": (1.0, 0.839, 0.871),
        "tx": (1.0, 0.933, 0.945), "tx2": (0.945, 0.769, 0.804),
        "tx3": (0.812, 0.596, 0.647), "ac": (1.0, 0.776, 0.820),
        "onac": (0.290, 0.090, 0.153), "warn": (0.945, 0.780, 0.310),
    },
    "neon": {
        "bg": (0.027, 0.020, 0.059), "sf": (0.067, 0.051, 0.122),
        "sf2": (0.106, 0.082, 0.200), "ln": (0.176, 1.0, 0.769),
        "tx": (0.918, 1.0, 0.973), "tx2": (0.561, 0.941, 0.839),
        "tx3": (0.345, 0.588, 0.541), "ac": (0.282, 1.0, 0.745),
        "onac": (0.027, 0.020, 0.059), "warn": (1.0, 0.745, 0.282),
    },
}
THEME_LABELS = {
    "poko": "PoKo", "mint": "Mint", "shadow": "Shadow", "gosh": "Gosh",
    "pastel": "Pastel", "neon": "Neon",
}

CATEGORY_MAP = {
    "AudioVideo": "Multimedia", "Audio": "Multimedia", "Video": "Multimedia",
    "Development": "Pengembangan", "Education": "Edukasi", "Game": "Permainan",
    "Graphics": "Grafis", "Network": "Internet", "Office": "Kantor",
    "Science": "Sains", "Settings": "Pengaturan", "System": "Sistem",
    "Utility": "Utilitas",
}
CATEGORY_ORDER = [
    "Multimedia", "Internet", "Grafis", "Kantor", "Pengembangan", "Edukasi",
    "Permainan", "Sistem", "Utilitas", "Pengaturan", "Sains", "Lainnya",
]
OTHER_CATEGORY = "Lainnya"

# (id, label, ikon-kandidat, destruktif)
POWER_ACTIONS: List[Tuple[str, str, Tuple[str, ...], bool]] = [
    ("lock", "Kunci Layar", ("system-lock-screen-symbolic", "system-lock-screen"), False),
    ("suspend", "Suspend", ("system-suspend-symbolic", "media-playback-pause-symbolic"), False),
    ("logout", "Logout", ("system-log-out-symbolic", "application-exit-symbolic"), True),
    ("reboot", "Reboot", ("system-reboot-symbolic", "view-refresh-symbolic"), True),
    ("shutdown", "Matikan", ("system-shutdown-symbolic", "process-stop-symbolic"), True),
]
POWER_COMMANDS: Dict[str, List[List[str]]] = {
    "lock": [["xflock4"], ["loginctl", "lock-session"], ["xdg-screensaver", "lock"],
             ["light-locker-command", "-l"], ["gnome-screensaver-command", "-l"]],
    "suspend": [["xfce4-session-logout", "--suspend"], ["systemctl", "suspend"]],
    "logout": [["xfce4-session-logout", "--logout"],
               ["loginctl", "terminate-user", os.environ.get("USER", "")]],
    "reboot": [["xfce4-session-logout", "--reboot"], ["systemctl", "reboot"]],
    "shutdown": [["xfce4-session-logout", "--halt"], ["systemctl", "poweroff"]],
}
POWER_CONFIRM = {
    "logout": ("Keluar dari sesi?", "Semua aplikasi akan ditutup.", "Logout"),
    "reboot": ("Mulai ulang komputer?", "Pekerjaan yang belum disimpan akan hilang.", "Reboot"),
    "shutdown": ("Matikan komputer?", "Pekerjaan yang belum disimpan akan hilang.", "Matikan"),
}
POWER_KEYWORDS = {
    "lock": "kunci lock layar screen", "suspend": "suspend sleep tidur",
    "logout": "logout keluar sign out sesi", "reboot": "reboot restart mulai ulang",
    "shutdown": "matikan shutdown poweroff power off",
}
TERMINALS: List[Tuple[str, Optional[str]]] = [
    ("x-terminal-emulator", "-e"), ("xfce4-terminal", "-x"), ("gnome-terminal", "--"),
    ("konsole", "-e"), ("alacritty", "-e"), ("kitty", None), ("xterm", "-e"),
]
DEFAULT_OPTS = {
    "icon_size": 44,
    "avatar": "",
    "close_on_launch": True,
    "position": "left",
    "show_recent": True,
    "show_favorites": True,
    "animations": True,
}


# ============================================================
# UTILITAS UMUM
# ============================================================
def rgba(rgb: Sequence[float], a: float = 1.0) -> str:
    return f"rgba({round(rgb[0] * 255)}, {round(rgb[1] * 255)}, {round(rgb[2] * 255)}, {a:.3f})"


def mix(a: Sequence[float], b: Sequence[float], t: float) -> Tuple[float, float, float]:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def atomic_write(path: Path, text: str) -> None:
    """Tulis berkas secara atomik agar tidak korup bila proses terhenti."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)
    except OSError as exc:
        log.warning("gagal menulis %s: %s", path, exc)


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def load_lines(path: Path) -> List[str]:
    return [ln.strip() for ln in read_text(path).splitlines() if ln.strip()]


def save_lines(path: Path, items: Sequence[str]) -> None:
    atomic_write(path, "\n".join(items) + ("\n" if items else ""))


def trim_memory() -> None:
    """Kembalikan heap bebas ke OS (glibc) agar RSS tetap kecil."""
    try:
        import ctypes
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception:  # noqa: BLE001 - best effort
        pass


def pick_icon(names: Sequence[str], fallback: str = "image-missing") -> str:
    theme = Gtk.IconTheme.get_default()
    for n in names:
        if theme.has_icon(n):
            return n
    return fallback


def recently_blurred(window: float = 0.35) -> bool:
    """True bila menu baru saja ditutup karena kehilangan fokus (klik tombol = toggle)."""
    try:
        return 0 <= time.time() - float(read_text(BLUR_STAMP).strip() or 0) < window
    except ValueError:
        return False


# ---------- kalkulator aman (tanpa eval) ----------
_BIN_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Mod: operator.mod, ast.Pow: operator.pow,
    ast.FloorDiv: operator.floordiv,
}


def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
            and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        v = _eval_node(node.operand)
        return v if isinstance(node.op, ast.UAdd) else -v
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        left, right = _eval_node(node.left), _eval_node(node.right)
        if isinstance(node.op, ast.Pow) and (abs(right) > 64 or abs(left) > 1e9):
            raise ValueError("pangkat terlalu besar")
        return _BIN_OPS[type(node.op)](left, right)
    raise ValueError("ekspresi tidak didukung")


def try_calculate(query: str) -> Optional[str]:
    """Evaluasi ekspresi aritmetika sederhana. None bila bukan ekspresi."""
    q = query.strip()
    if not q or len(q) > 80 or not re.search(r"\d", q):
        return None
    if not re.search(r"[+\-*/^%×÷x]", q.lstrip("+-")):
        return None
    expr = q.replace("×", "*").replace("÷", "/").replace("^", "**").replace(",", ".")
    expr = re.sub(r"(?<=[\d)])\s*x\s*(?=[\d(])", "*", expr)
    if not re.fullmatch(r"[\d+\-*/().%\s]+", expr):
        return None
    try:
        value = _eval_node(ast.parse(expr, mode="eval"))
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError, RecursionError):
        return None
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        if value.is_integer() and abs(value) < 1e15:
            return str(int(value))
        return f"{value:.10g}"
    return str(value)


# ============================================================
# MODEL APLIKASI & PEMINDAI .desktop
# ============================================================
class App:
    """Representasi ringan sebuah aplikasi (``__slots__`` menghemat RAM)."""

    __slots__ = ("id", "name", "exec", "icon", "category", "terminal", "path",
                 "comment", "keywords", "actions", "low_name", "low_extra",
                 "low_cat", "words", "initials")

    def __init__(self, id: str, name: str, exec: str, icon: str = "",
                 category: str = OTHER_CATEGORY, terminal: bool = False,
                 path: str = "", comment: str = "", keywords: str = "",
                 actions: Optional[List[List[str]]] = None) -> None:
        self.id = id
        self.name = name
        self.exec = exec
        self.icon = icon
        self.category = category
        self.terminal = terminal
        self.path = path
        self.comment = comment
        self.keywords = keywords
        self.actions = actions or []      # [[action_id, nama, exec], ...]
        self.low_name = name.lower()
        self.low_extra = f"{comment} {keywords}".lower()
        self.low_cat = category.lower()
        self.words = [w for w in re.split(r"[\s\-_.]+", self.low_name) if w]
        self.initials = "".join(w[0] for w in self.words)

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name, "exec": self.exec, "icon": self.icon,
                "category": self.category, "terminal": self.terminal, "path": self.path,
                "comment": self.comment, "keywords": self.keywords, "actions": self.actions}

    @classmethod
    def from_dict(cls, d: dict) -> "App":
        return cls(d["id"], d["name"], d["exec"], d.get("icon", ""),
                   d.get("category", OTHER_CATEGORY), bool(d.get("terminal")),
                   d.get("path", ""), d.get("comment", ""), d.get("keywords", ""),
                   d.get("actions") or [])


def lang_keys() -> List[str]:
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        val = os.environ.get(var)
        if not val:
            continue
        first = val.split(":")[0].split(".")[0].split("@")[0]
        if first and first not in ("C", "POSIX"):
            base = first.split("_")[0]
            return [first] if base == first else [first, base]
    return []


def current_desktops() -> set:
    return {d.upper() for d in os.environ.get("XDG_CURRENT_DESKTOP", "").split(":") if d}


def application_dirs() -> List[Path]:
    data_home = Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local/share")
    data_dirs = (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
    bases = [data_home, *(Path(d) for d in data_dirs if d),
             Path("/var/lib/flatpak/exports/share"),
             HOME / ".local/share/flatpak/exports/share",
             Path("/var/lib/snapd/desktop")]
    out: List[Path] = []
    seen = set()
    for base in bases:
        d = base / "applications"
        key = str(d)
        if key not in seen and d.is_dir():
            seen.add(key)
            out.append(d)
    return out


_LOCALIZED = ("Name", "Comment", "GenericName", "Keywords")


def _store(target: dict, key: str, value: str, langs: List[str]) -> None:
    base, _, loc = key.partition("[")
    loc = loc.rstrip("]")
    if base in _LOCALIZED:
        if not loc:
            rank = len(langs) + 1
        elif loc in langs:
            rank = langs.index(loc)
        else:
            return
        if base == "Name" and not loc:
            target["_BaseName"] = (0, value)
        cur = target.get(base)
        if cur is None or rank < cur[0]:
            target[base] = (rank, value)
    elif not loc and base not in target:
        target[base] = (0, value)


def _val(d: dict, key: str, default: str = "") -> str:
    item = d.get(key)
    return item[1] if item else default


def parse_desktop_file(fp: Path, langs: List[str], desktops: set) -> Optional[App]:
    main: dict = {}
    actions: Dict[str, dict] = {}
    section = ""
    for raw in read_text(fp).splitlines():
        line = raw.strip()
        if not line or line[0] == "#":
            continue
        if line[0] == "[" and line[-1] == "]":
            section = line[1:-1]
            continue
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if section == "Desktop Entry":
            _store(main, k, v, langs)
        elif section.startswith("Desktop Action "):
            _store(actions.setdefault(section[15:], {}), k, v, langs)

    if _val(main, "Type", "Application") != "Application":
        return None
    name, cmd = _val(main, "Name"), _val(main, "Exec")
    if not name or not cmd:
        return None
    if _val(main, "NoDisplay").lower() == "true" or _val(main, "Hidden").lower() == "true":
        return None
    try_exec = _val(main, "TryExec")
    if try_exec and not shutil.which(try_exec):
        return None
    only = {s.upper() for s in _val(main, "OnlyShowIn").split(";") if s}
    nots = {s.upper() for s in _val(main, "NotShowIn").split(";") if s}
    if desktops:
        if only and not (only & desktops):
            return None
        if nots & desktops:
            return None

    category = OTHER_CATEGORY
    for c in _val(main, "Categories").split(";"):
        if c.strip() in CATEGORY_MAP:
            category = CATEGORY_MAP[c.strip()]
            break

    act_list: List[List[str]] = []
    for aid in [a for a in _val(main, "Actions").split(";") if a]:
        a = actions.get(aid)
        if a and _val(a, "Name") and _val(a, "Exec"):
            act_list.append([aid, _val(a, "Name"), _val(a, "Exec")])

    base_name = _val(main, "_BaseName")
    keywords = " ".join(filter(None, (
        base_name if base_name != name else "", _val(main, "GenericName"),
        _val(main, "Keywords").replace(";", " ").strip())))
    return App(
        id=fp.name[:-8], name=name, exec=cmd, icon=_val(main, "Icon"), category=category,
        terminal=_val(main, "Terminal").lower() == "true", path=_val(main, "Path"),
        comment=_val(main, "Comment")[:140], keywords=keywords, actions=act_list,
    )


def index_signature() -> dict:
    dirs = []
    for d in application_dirs():
        try:
            dirs.append([str(d), d.stat().st_mtime_ns])
        except OSError:
            continue
    return {"v": INDEX_VERSION, "dirs": dirs, "lang": lang_keys(),
            "desktop": sorted(current_desktops())}


def scan_desktop_apps() -> List[App]:
    langs, desktops = lang_keys(), current_desktops()
    apps: List[App] = []
    seen = set()
    for d in application_dirs():          # urutan = prioritas XDG (pengguna dulu)
        try:
            files = sorted(d.glob("*.desktop"))
        except OSError:
            continue
        for fp in files:
            app_id = fp.name[:-8]
            if app_id in seen:
                continue
            seen.add(app_id)
            try:
                app = parse_desktop_file(fp, langs, desktops)
            except Exception as exc:  # noqa: BLE001 - satu berkas rusak tak boleh menggagalkan semua
                log.debug("lewati %s: %s", fp, exc)
                continue
            if app:
                apps.append(app)
    apps.sort(key=lambda a: a.low_name)
    return apps


def load_index() -> Optional[List[App]]:
    try:
        data = json.loads(read_text(INDEX_FILE) or "null")
        if not data or data.get("sig") != json.loads(json.dumps(index_signature())):
            return None
        return [App.from_dict(d) for d in data["apps"]]
    except (ValueError, KeyError, TypeError):
        return None


def save_index(apps: List[App]) -> None:
    atomic_write(INDEX_FILE, json.dumps({"sig": index_signature(),
                                         "apps": [a.to_dict() for a in apps]},
                                        ensure_ascii=False, separators=(",", ":")))


def power_entries() -> List[App]:
    out = []
    for key, label, icons, _danger in POWER_ACTIONS:
        if resolve_power(key):
            out.append(App(f"pocky:{key}", label, f"pocky:{key}",
                           icon=icons[0].replace("-symbolic", ""), category="power",
                           keywords=POWER_KEYWORDS[key]))
    return out


# ============================================================
# PELUNCURAN & POWER
# ============================================================
_FIELD_CODE = re.compile(r"%[fFuUdDnNickvm]")


def build_argv(cmd: str, terminal: bool = False) -> List[str]:
    try:
        raw = shlex.split(cmd)
    except ValueError:
        return ["/bin/sh", "-c", cmd]
    argv = []
    for tok in raw:
        clean = _FIELD_CODE.sub("", tok.replace("%%", "\0")).replace("\0", "%")
        if clean or not tok:
            argv.append(clean)
    if terminal:
        for binary, flag in TERMINALS:
            if shutil.which(binary):
                return [binary, *([flag] if flag else []), *argv]
    return argv


def spawn(argv: List[str], cwd: str = "") -> bool:
    if not argv:
        return False
    try:
        proc = subprocess.Popen(
            argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True,
            cwd=cwd if cwd and os.path.isdir(cwd) else None,
        )
        GLib.child_watch_add(GLib.PRIORITY_DEFAULT, proc.pid, lambda *_: None)
        return True
    except (OSError, ValueError) as exc:
        log.warning("gagal menjalankan %s: %s", argv[0], exc)
        return False


def launch_app(app: App, action_id: str = "") -> bool:
    """Jalankan lewat GIO (startup-notification, D-Bus activation); fallback manual."""
    info = Gio.DesktopAppInfo.new(f"{app.id}.desktop")
    if info is not None:
        try:
            display = Gdk.Display.get_default()
            ctx = display.get_app_launch_context() if display else None
            if action_id:
                info.launch_action(action_id, ctx)
            else:
                info.launch([], ctx)
            return True
        except GLib.Error as exc:
            log.debug("GIO gagal untuk %s: %s", app.id, exc.message)
    cmd = app.exec
    if action_id:
        cmd = next((a[2] for a in app.actions if a[0] == action_id), cmd)
    return spawn(build_argv(cmd, app.terminal), app.path)


def resolve_power(action: str) -> Optional[List[str]]:
    for argv in POWER_COMMANDS.get(action, []):
        if argv and all(argv) and shutil.which(argv[0]):
            return argv
    return None


def run_power(action: str) -> bool:
    argv = resolve_power(action)
    return spawn(argv) if argv else False


# ============================================================
# IKON (cache LRU, lazy)
# ============================================================
class IconCache:
    """Cache LRU berbatas. Hanya ikon yang benar-benar tergambar yang dimuat."""

    def __init__(self, capacity: int = ICON_CACHE_SIZE) -> None:
        self._data: "OrderedDict[Tuple[str, int, int], object]" = OrderedDict()
        self._cap = capacity

    def clear(self) -> None:
        self._data.clear()

    def get(self, name: str, size: int, scale: int):
        key = (name, size, scale)
        if key in self._data:
            self._data.move_to_end(key)
            return self._data[key]
        value = self._load(name, size, scale)
        self._data[key] = value
        if len(self._data) > self._cap:
            self._data.popitem(last=False)
        return value

    @staticmethod
    def _pixbuf(name: str, size: int, scale: int) -> Optional[GdkPixbuf.Pixbuf]:
        px = size * scale
        if not name:
            return None
        if os.path.isabs(name):
            try:
                return GdkPixbuf.Pixbuf.new_from_file_at_size(name, px, px)
            except GLib.Error:
                return None
        theme = Gtk.IconTheme.get_default()
        stem = re.sub(r"\.(png|svg|xpm)$", "", name)
        for cand in (stem, stem.replace("_", "-")):
            try:
                info = theme.lookup_icon_for_scale(cand, size, scale, Gtk.IconLookupFlags.FORCE_SIZE)
                if info:
                    return info.load_icon()
            except GLib.Error:
                continue
        return None

    def _load(self, name: str, size: int, scale: int):
        pb = self._pixbuf(name, size, scale) or self._pixbuf("application-x-executable", size, scale)
        if pb is None:
            return None
        try:
            return Gdk.cairo_surface_create_from_pixbuf(pb, scale, None)
        except Exception:  # noqa: BLE001 - pycairo tak tersedia: pakai pixbuf biasa
            return pb


# ============================================================
# PENGATURAN
# ============================================================
def read_prefs_theme() -> str:
    for line in read_text(PREFS_FILE).splitlines():
        if line.startswith("theme="):
            t = line.split("=", 1)[1].strip()
            if t in THEMES:
                return t
    return "poko"


def write_prefs_theme(theme: str) -> None:
    lines = [ln for ln in read_text(PREFS_FILE).splitlines() if not ln.startswith("theme=")]
    lines.append(f"theme={theme}")
    atomic_write(PREFS_FILE, "\n".join(lines) + "\n")


BACKLIGHT_DIR = Path("/sys/class/backlight")


def backlights() -> List[Tuple[Path, int]]:
    """(folder, nilai maksimum) tiap lampu layar; urutan: firmware, platform, raw."""
    found = []
    for dev in BACKLIGHT_DIR.glob("*"):
        try:
            top = int((dev / "max_brightness").read_text())
            kind = (dev / "type").read_text().strip()
        except (OSError, ValueError):
            continue
        if top > 0:
            found.append(({"firmware": 0, "platform": 1}.get(kind, 2), dev.name, dev, top))
    return [(dev, top) for _rank, _name, dev, top in sorted(found)]


def read_brightness() -> Optional[int]:
    for dev, top in backlights():
        try:
            return round(100 * int((dev / "brightness").read_text()) / top)
        except (OSError, ValueError):
            continue
    return None


def set_brightness(percent: int) -> None:
    """Lewat logind (tanpa sudo atau grup video); brightnessctl sebagai cadangan."""
    for dev, top in backlights():
        value = max(1, round(top * percent / 100))
        try:
            bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            bus.call_sync("org.freedesktop.login1", "/org/freedesktop/login1/session/auto",
                          "org.freedesktop.login1.Session", "SetBrightness",
                          GLib.Variant("(ssu)", ("backlight", dev.name, value)),
                          None, Gio.DBusCallFlags.NONE, 1500, None)
        except GLib.Error as err:
            done = subprocess.run(["brightnessctl", "-d", dev.name, "set", str(value)],
                                  capture_output=True, text=True, timeout=2) if shutil.which("brightnessctl") else None
            if done is None or done.returncode != 0:
                print(f"pencahayaan {dev.name} gagal: {err.message}; {done.stderr.strip() if done else ''}",
                      file=sys.stderr)


def load_menu_opts() -> dict:
    opts = dict(DEFAULT_OPTS)
    for line in read_text(MENU_OPTS_FILE).splitlines():
        if "=" not in line:
            continue
        k, v = (s.strip() for s in line.split("=", 1))
        if k == "icon_size":
            try:
                opts[k] = max(40, min(96, int(v)))
            except ValueError:
                pass
        elif k == "avatar":
            opts[k] = v
        elif k == "position" and v in ("left", "right"):
            opts[k] = v
        elif k in ("close_on_launch", "show_recent", "show_favorites", "animations"):
            opts[k] = v == "1"
    return opts


def save_menu_opts(opts: dict) -> None:
    atomic_write(MENU_OPTS_FILE, "".join(
        f"{k}={int(v) if isinstance(v, bool) else v}\n" for k, v in opts.items()))


# ============================================================
# PENCARIAN
# ============================================================
def _subsequence(needle: str, hay: str) -> bool:
    it = iter(hay)
    return all(ch in it for ch in needle)


def _token_score(app: App, t: str) -> int:
    n = app.low_name
    if n == t:
        return 100
    if n.startswith(t):
        return 90
    if any(w.startswith(t) for w in app.words):
        return 80
    if t in n:
        return 70
    if len(t) >= 2 and app.initials.startswith(t):
        return 65
    if t in app.low_extra:
        return 45
    if t in app.low_cat:
        return 30
    if len(t) >= 3 and _subsequence(t, n):
        return 20
    return 0


def match_score(app: App, tokens: List[str]) -> int:
    best = 1000
    for t in tokens:
        s = _token_score(app, t)
        if s == 0:
            return 0
        best = min(best, s)
    return best if tokens else 0


# ============================================================
# CSS
# ============================================================
CSS_TEMPLATE = Template("""
window.pocky-menu { background-color: transparent; background-image: none; }

/* ---------- panel ---------- */
.panel {
    background-color: $panel_bg;
    background-image: linear-gradient(180deg, $sheen, rgba(0,0,0,0) 200px);
    border: 1px solid $line_soft;
    border-radius: 28px;
    box-shadow: inset 0 1px 0 $hi;
    color: $tx;
}
.panel.flat { border-radius: 0; }

/* ---------- header ---------- */
.header { padding: 12px 12px 8px 12px; }
entry.pk-search {
    min-height: 20px; padding: 7px 14px; border-radius: 999px;
    background-color: $field; background-image: none;
    border: 1px solid $line_soft; color: $tx; caret-color: $ac;
    box-shadow: none; font-size: 13.5px;
    transition: border-color 160ms ease, box-shadow 160ms ease;
}
entry.pk-search:focus { border-color: $ac_line; box-shadow: 0 0 0 3px $ac_glow; }
entry.pk-search selection { background-color: $ac; color: $onac; }
entry.pk-search image { color: $tx3; }

button.pk-btn {
    background-image: none; background-color: transparent; color: $tx2;
    border: 1px solid transparent; border-radius: 12px; box-shadow: none;
    text-shadow: none; -gtk-icon-shadow: none; padding: 0 12px;
    min-height: 36px; min-width: 36px;
    transition: background-color 140ms ease, color 140ms ease;
}
button.pk-btn:hover { background-color: $hover; color: $tx; }
button.pk-btn:active, button.pk-btn.active, button.pk-btn:checked {
    background-color: $ac_soft; color: $ac;
}
button.pk-btn.round { border-radius: 999px; background-color: $field; border-color: $line_soft; padding: 0; min-height: 38px; min-width: 38px; }
button.pk-btn.round:hover { background-color: $hover2; }
button.pk-btn.round:active, button.pk-btn.round.active, button.pk-btn.round:checked { background-color: $ac_soft; border-color: $ac_line; }
button.pk-btn.text { min-height: 0; min-width: 0; padding: 7px 14px; border-color: $line_soft; font-size: 12px; font-weight: 600; }

/* ---------- chip kategori ---------- */
.chip-scroll, .chip-scroll viewport { background: transparent; border: none; }
.chips { padding: 0 12px 6px 12px; }
button.chip {
    background-image: none; background-color: transparent; color: $tx2;
    border: 1px solid transparent; border-radius: 999px; box-shadow: none;
    text-shadow: none; padding: 4px 13px; min-height: 0; min-width: 0; font-size: 12px;
    transition: background-color 140ms ease, color 140ms ease, border-color 140ms ease;
}
button.chip:hover { background-color: $hover; color: $tx; }
button.chip.active { background-color: transparent; border-color: transparent; border-bottom: 2px solid $ac; color: $tx; font-weight: 600; }

/* ---------- bagian & grid ---------- */
.section { padding: 8px 24px 4px 24px; }
.section-title { font-size: 12px; font-weight: 600; letter-spacing: 0.4px; color: $tx2; }
.section-count { font-size: 11px; color: $tx3; }
.grid-wrap, .grid-wrap viewport { background: transparent; border: none; }
iconview, iconview.view { background-color: transparent; color: $tx2; font-size: 11.5px; }
iconview.cell:selected, iconview:selected, iconview.view.cell:selected {
    background-color: $ac_soft; color: $tx; border-radius: 14px;
}

/* ---------- kartu cepat ---------- */
.quick-wrap { padding: 4px 18px 6px 18px; }
button.quick-card {
    background-image: none; background-color: $ac_soft; border: 1px solid $ac_line;
    border-radius: 16px; box-shadow: none; text-shadow: none; padding: 12px 14px;
    transition: background-color 140ms ease;
}
button.quick-card:hover { background-color: $ac_soft2; }
.quick-title { font-size: 17px; font-weight: 700; color: $tx; }
.quick-hint { font-size: 11px; color: $tx3; }
.quick-key { background-color: $field; border: 1px solid $line_soft; border-radius: 7px; padding: 2px 8px; font-size: 11px; color: $tx2; }
.quick-icon { color: $ac; }

/* ---------- keadaan kosong ---------- */
.empty-icon { color: $tx3; }
.empty-title { font-size: 14px; font-weight: 600; color: $tx2; }
.empty-desc { font-size: 12px; color: $tx3; }

/* ---------- footer ---------- */
.tabs { border-bottom: 1px solid $line_soft; padding-right: 8px; }
.tabs button.chip { border-radius: 0; border-bottom: 2px solid transparent; }
.qa { padding: 10px 14px 12px 14px; border-top: 1px solid $line_soft; }
.qa .qa-card { background: $ac_soft; border: 1px solid $line_soft; border-radius: 12px; padding: 8px 10px; color: $tx; box-shadow: none; text-shadow: none; }
.qa switch:checked { background: $ac; }
.qa scale highlight { background: $ac; }
.footer { padding: 8px 12px 9px 16px; border-top: 1px solid $line_soft; }
.avatar {
    min-width: 34px; min-height: 34px; border-radius: 999px;
    background-image: linear-gradient(135deg, $ac, $ac2); color: $onac;
    font-size: 13px; font-weight: 700;
}
.user-name { font-size: 12.5px; font-weight: 600; color: $tx; }
.user-sub { font-size: 10.5px; color: $tx3; }

/* ---------- pengaturan ---------- */
.settings-pad { padding: 4px 18px 18px 18px; }
.settings-h1 { font-size: 20px; font-weight: 700; color: $tx; }
.group-label { font-size: 10.5px; font-weight: 700; letter-spacing: 0.9px; color: $tx3; margin: 20px 6px 7px 6px; }
.card { background-color: $card; border: 1px solid $line_soft; border-radius: 16px; }
.card-row { padding: 12px 14px; }
.row-title { font-size: 13px; color: $tx; }
.row-desc { font-size: 11px; color: $tx3; }
separator.card-sep { background-color: $line_soft; min-height: 1px; margin: 0 14px; border: none; }
.about { font-size: 11px; color: $tx3; }

button.swatch-btn {
    background-image: none; background-color: transparent; border: none;
    box-shadow: none; border-radius: 14px; padding: 5px 4px;
}
button.swatch-btn:hover { background-color: $hover; }
.swatch-label { font-size: 11px; color: $tx3; }
button.swatch-btn.active .swatch-label { color: $tx; font-weight: 600; }

.segmented { background-color: $field; border: 1px solid $line_soft; border-radius: 11px; padding: 3px; }
.segmented button {
    background-image: none; background-color: transparent; color: $tx2; border: none;
    border-radius: 8px; box-shadow: none; text-shadow: none; padding: 5px 18px;
    min-height: 0; min-width: 0; font-size: 12px; font-weight: 600;
}
.segmented button:hover { background-color: $hover; color: $tx; }
.segmented button.active { background-color: $ac; color: $onac; }

switch {
    background-color: $field; background-image: none; border: 1px solid $line;
    border-radius: 999px; min-width: 42px; min-height: 22px; color: transparent;
    box-shadow: none; transition: background-color 160ms ease;
}
switch:checked { background-color: $ac; border-color: $ac; }
switch slider {
    background-color: $tx2; background-image: none; border: none; border-radius: 999px;
    min-width: 16px; min-height: 16px; margin: 2px; box-shadow: none;
}
switch:checked slider { background-color: $onac; }

scale trough { background-color: $field; border: none; border-radius: 999px; min-height: 5px; }
scale highlight { background-color: $ac; border-radius: 999px; border: none; }
scale slider {
    background-color: $tx; background-image: none; border: none; border-radius: 999px;
    min-width: 18px; min-height: 18px; box-shadow: 0 1px 4px rgba(0,0,0,0.35);
}
.scale-value { font-size: 12px; font-weight: 600; color: $tx2; }

/* ---------- popover & tooltip ---------- */
popover.pk-pop, popover.pk-pop.background {
    background-color: $pop_bg; background-image: none; color: $tx;
    border: 1px solid $line; border-radius: 16px; box-shadow: 0 8px 24px rgba(0,0,0,0.30);
}
.pop-body { padding: 6px; }
button.pop-item {
    background-image: none; background-color: transparent; color: $tx; border: none;
    box-shadow: none; text-shadow: none; border-radius: 10px; padding: 8px 12px;
    min-height: 0; min-width: 170px; font-size: 12.5px;
}
button.pop-item:hover { background-color: $ac_soft; }
button.pop-item.danger:hover { background-color: $warn_soft; color: $warn; }
button.pop-item.confirm { background-color: $warn; color: $onac; font-weight: 700; }
button.pop-item.confirm:hover { background-color: $warn; }
.pop-title { font-size: 13px; font-weight: 700; color: $tx; }
.pop-desc { font-size: 11px; color: $tx3; }
tooltip.background { background-color: $pop_bg; border: 1px solid $line; border-radius: 10px; }
tooltip label { color: $tx; font-size: 11.5px; }

/* ---------- scrollbar ---------- */
scrollbar, scrollbar trough { background-color: transparent; border: none; }
scrollbar slider { background-color: $tx_faint; border-radius: 999px; min-width: 4px; min-height: 28px; border: none; }
scrollbar slider:hover, scrollbar slider:active { background-color: $ac; }
""")


def generate_css(theme_name: str, flat: bool = False) -> str:
    t = THEMES.get(theme_name, THEMES["poko"])
    light = sum(t["bg"]) / 3 > 0.5
    warn = t["warn"]
    values = {
        "panel_bg": rgba(t["bg"], 1.0 if flat else 0.95),
        "pop_bg": rgba(mix(t["bg"], t["sf"], 0.7)),
        "sheen": rgba(t["tx"], 0.035),
        "hi": rgba(t["tx"], 0.05 if not light else 0.6),
        "line": rgba(t["ln"], 0.22 if not light else 0.45),
        "line_soft": rgba(t["ln"], 0.12 if not light else 0.30),
        "field": rgba(t["tx"], 0.055 if not light else 0.045),
        "card": rgba(t["tx"], 0.035 if not light else 0.03),
        "hover": rgba(t["tx"], 0.06 if not light else 0.05),
        "hover2": rgba(t["tx"], 0.10 if not light else 0.08),
        "tx": rgba(t["tx"]), "tx2": rgba(t["tx2"]), "tx3": rgba(t["tx3"]),
        "tx_faint": rgba(t["tx"], 0.22),
        "ac": rgba(t["ac"]), "ac2": rgba(mix(t["ac"], t["bg"], 0.45)),
        "onac": rgba(t["onac"]),
        "ac_soft": rgba(t["ac"], 0.15), "ac_soft2": rgba(t["ac"], 0.22),
        "ac_line": rgba(t["ac"], 0.45), "ac_glow": rgba(t["ac"], 0.18),
        "warn": rgba(warn), "warn_soft": rgba(warn, 0.16),
    }
    return CSS_TEMPLATE.substitute(values)


def cls(widget: Gtk.Widget, *names: str) -> Gtk.Widget:
    ctx = widget.get_style_context()
    for n in names:
        ctx.add_class(n)
    return widget


def label(text: str, *classes: str, xalign: float = 0.0) -> Gtk.Label:
    lb = Gtk.Label(label=text)
    lb.set_xalign(xalign)
    cls(lb, *classes)
    return lb


# ============================================================
# JENDELA MENU
# ============================================================
class MenuWindow(Gtk.ApplicationWindow):
    def __init__(self, app: Gtk.Application, args: argparse.Namespace) -> None:
        super().__init__(application=app, type=Gtk.WindowType.TOPLEVEL)
        self.set_title("PockyRaa Menu")
        self.set_role("pockyraa-menu")
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_keep_above(True)
        self.set_app_paintable(True)
        self.stick()
        cls(self, "pocky-menu")

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        self._flat = not (visual and screen.is_composited())
        if visual:
            self.set_visual(visual)

        # state
        self.theme = read_prefs_theme()
        self.opts = load_menu_opts()
        if args.position:
            self.opts["position"] = args.position
        self.apps: List[App] = []
        self._by_id: Dict[str, App] = {}
        self._power_apps = power_entries()
        self.favorites = set(load_lines(FAVORITES_FILE))
        self.recent = load_lines(RECENT_FILE)[:MAX_RECENT]
        self._icons = IconCache()
        self._category = "favorites" if self.favorites else "all"
        self._page = "apps"
        self._loaded = False
        self._view: List[App] = []
        self._quick: Optional[Tuple[str, str]] = None
        self._cols = 4
        self._layout_key: Optional[tuple] = None
        self._vis_key: Optional[tuple] = None
        self._vis = (0, 80)
        self._grid_ver = 0
        self._popover_open = False
        self._was_active = False
        self._closing = False
        self._blur_timer = 0
        self._icon_timer = 0
        self._settings_built = False
        self._power_pending = ""
        self._chip_buttons: Dict[str, Gtk.Button] = {}
        self._swatch_areas: List[Gtk.DrawingArea] = []
        self._swatch_btns: Dict[str, Gtk.Button] = {}
        self._pos_buttons: Dict[str, Gtk.Button] = {}

        self._css = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(
            screen, self._css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self._apply_css()
        self._apply_geometry()
        self._build_ui()

        self.add_events(Gdk.EventMask.KEY_PRESS_MASK | Gdk.EventMask.SCROLL_MASK)
        self.connect("key-press-event", self.on_key_press)
        self.connect("notify::is-active", self.on_active_changed)
        self.connect("map", self.on_map)
        GLib.idle_add(self._load_apps)

    # ---------------------------------------------------------- geometry
    def _target_monitor(self) -> Optional[Gdk.Monitor]:
        display = Gdk.Display.get_default()
        if display is None:
            return None
        mon = None
        try:
            _scr, x, y = display.get_default_seat().get_pointer().get_position()
            mon = display.get_monitor_at_point(x, y)
        except Exception:  # noqa: BLE001
            pass
        return mon or display.get_primary_monitor() or display.get_monitor(0)

    def _apply_geometry(self) -> None:
        mon = self._target_monitor()
        if mon is not None:
            geo, work = mon.get_geometry(), mon.get_workarea()
        else:
            geo = work = Gdk.Rectangle()
            geo.x = work.x = geo.y = work.y = 0
            geo.width = work.width = 1920
            geo.height = work.height = 1080
        w = min(max(MIN_WIDTH, round(geo.width * WIDTH_RATIO)), work.width - 2 * MARGIN)
        h = work.height - 2 * MARGIN
        x = work.x + MARGIN if self.opts["position"] == "left" \
            else work.x + work.width - w - MARGIN
        y = work.y + MARGIN
        self._win_w = w
        self.set_size_request(w, h)
        self.set_default_size(w, h)
        self.resize(w, h)
        self.move(x, y)

    def _apply_css(self) -> None:
        try:
            self._css.load_from_data(generate_css(self.theme, self._flat).encode())
        except GLib.Error as exc:
            log.error("CSS tidak valid: %s", exc.message)

    # ---------------------------------------------------------- UI
    def _build_ui(self) -> None:
        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        cls(panel, "panel", *(["flat"] if self._flat else []))
        self.add(panel)

        # header: pencarian + pengaturan
        header = Gtk.Box(spacing=10)
        cls(header, "header")
        self.search = Gtk.SearchEntry()
        self.search.set_placeholder_text("Cari aplikasi, hitung, atau > perintah")
        cls(self.search, "pk-search")
        self.search.connect("search-changed", lambda *_: self._on_search_changed())
        self.search.connect("activate", lambda *_: self._activate_current())
        header.pack_start(self.search, True, True, 0)
        self.btn_settings = self._icon_button(
            ("preferences-system-symbolic", "emblem-system-symbolic"),
            "Pengaturan  (Ctrl+,)", "round")
        self.btn_settings.connect("clicked", lambda *_: self.toggle_settings())
        panel.pack_start(header, False, False, 0)

        # halaman
        self.pages = Gtk.Stack()
        self.pages.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.pages.set_transition_duration(140 if self.opts["animations"] else 0)
        self.pages.add_named(self._build_apps_page(), "apps")
        panel.pack_start(self.pages, True, True, 0)

        self.quick_panel = self._build_quick_panel()
        panel.pack_start(self.quick_panel, False, False, 0)
        panel.pack_start(self._build_footer(), False, False, 0)

    def _icon_button(self, names: Sequence[str], tip: str, *extra: str) -> Gtk.Button:
        btn = Gtk.Button()
        btn.set_relief(Gtk.ReliefStyle.NONE)
        btn.set_image(Gtk.Image.new_from_icon_name(pick_icon(names), Gtk.IconSize.BUTTON))
        btn.set_tooltip_text(tip)
        btn.set_can_focus(False)
        cls(btn, "pk-btn", *extra)
        return btn

    # ----- halaman aplikasi -----
    def _build_apps_page(self) -> Gtk.Widget:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)

        # chip kategori
        self.chip_box = Gtk.Box(spacing=6)
        cls(self.chip_box, "chips")
        chip_scroll = Gtk.ScrolledWindow()
        chip_scroll.set_policy(Gtk.PolicyType.EXTERNAL, Gtk.PolicyType.NEVER)
        chip_scroll.add_events(Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK)
        chip_scroll.connect("scroll-event", self._on_chip_scroll)
        cls(chip_scroll, "chip-scroll")
        chip_scroll.add(self.chip_box)
        tabs = Gtk.Box()
        cls(tabs, "tabs")
        tabs.pack_start(chip_scroll, True, True, 0)
        more = self._icon_button(("go-next-symbolic",), "Kategori lain")

        def slide(*_):
            adj = chip_scroll.get_hadjustment()
            end = adj.get_upper() - adj.get_page_size()
            adj.set_value(0 if adj.get_value() >= end - 1 else adj.get_value() + 150)
        more.connect("clicked", slide)
        tabs.pack_end(more, False, False, 0)
        page.pack_start(tabs, False, False, 0)

        # judul bagian
        sec = Gtk.Box()
        cls(sec, "section")
        self.section_title = label("Semua Aplikasi", "section-title")
        self.section_count = label("", "section-count", xalign=1.0)
        sec.pack_start(self.section_title, True, True, 0)
        sec.pack_end(self.section_count, False, False, 0)
        page.pack_start(sec, False, False, 0)

        # kartu cepat (kalkulator / perintah / web)
        self.quick_rev = Gtk.Revealer()
        self.quick_rev.set_transition_type(Gtk.RevealerTransitionType.SLIDE_DOWN)
        self.quick_rev.set_transition_duration(140 if self.opts["animations"] else 0)
        qwrap = Gtk.Box()
        cls(qwrap, "quick-wrap")
        self.quick_btn = Gtk.Button()
        self.quick_btn.set_relief(Gtk.ReliefStyle.NONE)
        self.quick_btn.set_can_focus(False)
        cls(self.quick_btn, "quick-card")
        qbox = Gtk.Box(spacing=12)
        self.quick_icon = Gtk.Image()
        cls(self.quick_icon, "quick-icon")
        self.quick_icon.set_pixel_size(26)
        qbox.pack_start(self.quick_icon, False, False, 0)
        qtxt = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.quick_title = label("", "quick-title")
        self.quick_title.set_ellipsize(Pango.EllipsizeMode.END)
        self.quick_hint = label("", "quick-hint")
        qtxt.pack_start(self.quick_title, False, False, 0)
        qtxt.pack_start(self.quick_hint, False, False, 0)
        qbox.pack_start(qtxt, True, True, 0)
        qbox.pack_end(label("↵", "quick-key"), False, False, 0)
        self.quick_btn.add(qbox)
        self.quick_btn.connect("clicked", lambda *_: self._run_quick())
        qwrap.pack_start(self.quick_btn, True, True, 0)
        self.quick_rev.add(qwrap)
        page.pack_start(self.quick_rev, False, False, 0)

        # grid / kosong
        self.view_stack = Gtk.Stack()
        self.view_stack.set_transition_type(Gtk.StackTransitionType.NONE)
        self.view_stack.add_named(self._build_grid(), "grid")
        self.view_stack.add_named(self._build_empty(), "empty")
        page.pack_start(self.view_stack, True, True, 0)
        self._rebuild_chips()
        return page

    def _build_grid(self) -> Gtk.Widget:
        self.store = Gtk.ListStore(int, str, str)      # indeks, nama, tooltip (markup)
        self.grid = Gtk.IconView()
        g = self.grid
        g.set_selection_mode(Gtk.SelectionMode.SINGLE)
        g.set_activate_on_single_click(True)
        g.set_item_orientation(Gtk.Orientation.VERTICAL)
        g.set_columns(-1)
        g.set_margin(2)
        g.set_spacing(2)
        g.set_row_spacing(4)
        g.set_column_spacing(0)
        g.set_item_padding(6)
        g.set_tooltip_column(2)
        g.add_events(Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.BUTTON_PRESS_MASK)

        self.cell_icon = Gtk.CellRendererPixbuf()
        self.cell_icon.set_property("xalign", 0.5)
        self.cell_icon.set_property("ypad", 6)
        g.pack_start(self.cell_icon, False)
        g.set_cell_data_func(self.cell_icon, self._icon_data_func, None)

        self.cell_text = Gtk.CellRendererText()
        self.cell_text.set_property("xalign", 0.5)
        self.cell_text.set_property("ellipsize", Pango.EllipsizeMode.END)
        self.cell_text.set_property("ypad", 2)
        g.pack_start(self.cell_text, False)
        g.add_attribute(self.cell_text, "text", 1)

        g.connect("item-activated", self._on_item_activated)
        g.connect("motion-notify-event", self._on_grid_motion)
        g.connect("button-press-event", self._on_grid_button)

        self.scroller = Gtk.ScrolledWindow()
        self.scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.scroller.set_overlay_scrolling(True)
        self.scroller.set_vexpand(True)
        cls(self.scroller, "grid-wrap")
        self.scroller.add(g)
        self.scroller.connect("size-allocate", self._on_scroller_allocate)
        self.scroller.get_vadjustment().connect(
            "value-changed", lambda *_: setattr(self, "_vis_key", None))
        return self.scroller

    def _build_empty(self) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_valign(Gtk.Align.CENTER)
        box.set_halign(Gtk.Align.CENTER)
        self.empty_icon = Gtk.Image.new_from_icon_name(
            pick_icon(("edit-find-symbolic", "system-search-symbolic")), Gtk.IconSize.DIALOG)
        self.empty_icon.set_pixel_size(44)
        cls(self.empty_icon, "empty-icon")
        self.empty_title = label("", "empty-title", xalign=0.5)
        self.empty_desc = label("", "empty-desc", xalign=0.5)
        self.empty_desc.set_line_wrap(True)
        self.empty_desc.set_justify(Gtk.Justification.CENTER)
        self.empty_desc.set_max_width_chars(34)
        for w in (self.empty_icon, self.empty_title, self.empty_desc):
            box.pack_start(w, False, False, 0)
        return box

    # ----- footer -----
    def _build_footer(self) -> Gtk.Widget:
        bar = Gtk.Box(spacing=11)
        cls(bar, "footer")
        user = GLib.get_real_name()
        login = GLib.get_user_name()
        display_name = login if user in ("", "Unknown") else user.split(",")[0]
        self._initial = (display_name[:1] or "?").upper()
        self.avatar = Gtk.DrawingArea()
        self.avatar.set_size_request(34, 34)
        self.avatar.set_valign(Gtk.Align.CENTER)
        self.avatar.connect("draw", self._draw_avatar)
        bar.pack_start(self.avatar, False, False, 0)
        name = label(display_name, "user-name")
        name.set_valign(Gtk.Align.CENTER)
        bar.pack_start(name, True, True, 0)

        self.power_btn = Gtk.MenuButton()
        self.power_btn.set_relief(Gtk.ReliefStyle.NONE)
        self.power_btn.set_image(Gtk.Image.new_from_icon_name(
            pick_icon(("system-shutdown-symbolic", "system-shutdown")), Gtk.IconSize.BUTTON))
        self.power_btn.set_tooltip_text("Daya & sesi")
        self.power_btn.set_can_focus(False)
        cls(self.power_btn, "pk-btn", "round")
        self.power_btn.set_popover(self._build_power_popover())
        bar.pack_end(self.power_btn, False, False, 0)
        return bar

    def _pop_item(self, text: str, icons: Sequence[str], cb: Callable[[], None],
                  *extra: str) -> Gtk.Button:
        btn = Gtk.Button()
        btn.set_relief(Gtk.ReliefStyle.NONE)
        cls(btn, "pop-item", *extra)
        row = Gtk.Box(spacing=10)
        if icons:
            row.pack_start(Gtk.Image.new_from_icon_name(pick_icon(icons), Gtk.IconSize.MENU),
                           False, False, 0)
        lb = Gtk.Label(label=text)
        lb.set_xalign(0.0)
        row.pack_start(lb, True, True, 0)
        btn.add(row)
        btn.connect("clicked", lambda *_: cb())
        return btn

    def _build_power_popover(self) -> Gtk.Popover:
        pop = Gtk.Popover()
        cls(pop, "pk-pop")
        self.power_stack = Gtk.Stack()
        self.power_stack.set_transition_type(Gtk.StackTransitionType.NONE)

        lst = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        cls(lst, "pop-body")
        for key, text, icons, danger in POWER_ACTIONS:
            if resolve_power(key):
                lst.pack_start(self._pop_item(
                    text, icons, lambda k=key: self._ask_power(k), *(["danger"] if danger else [])),
                    False, False, 0)
        self.power_stack.add_named(lst, "list")

        conf = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        cls(conf, "pop-body")
        self.power_title = label("", "pop-title")
        self.power_desc = label("", "pop-desc")
        self.power_title.set_margin_start(12)
        self.power_title.set_margin_top(8)
        self.power_desc.set_margin_start(12)
        self.power_desc.set_margin_bottom(8)
        self.power_ok = self._pop_item("", (), self._confirm_power, "confirm")
        conf.pack_start(self.power_title, False, False, 0)
        conf.pack_start(self.power_desc, False, False, 0)
        conf.pack_start(self.power_ok, False, False, 0)
        conf.pack_start(self._pop_item("Batal", (), lambda: pop.popdown()), False, False, 0)
        self.power_stack.add_named(conf, "confirm")

        pop.add(self.power_stack)
        self.power_stack.show_all()
        pop.connect("show", lambda *_: self._set_popover(True))
        pop.connect("closed", self._on_power_closed)
        return pop

    def _ask_power(self, action: str) -> None:
        if action not in POWER_CONFIRM:
            self.power_btn.get_popover().popdown()
            if run_power(action):
                self._after_launch()
            return
        title, desc, ok = POWER_CONFIRM[action]
        self._power_pending = action
        self.power_title.set_label(title)
        self.power_desc.set_label(desc)
        self.power_ok.get_child().get_children()[-1].set_label(ok)
        self.power_stack.set_visible_child_name("confirm")
        pop = self.power_btn.get_popover()
        if not pop.get_visible():
            pop.popup()

    def _confirm_power(self) -> None:
        action, self._power_pending = self._power_pending, ""
        self.power_btn.get_popover().popdown()
        if action and run_power(action):
            GLib.timeout_add(150, self.close_menu)

    def _on_power_closed(self, *_a) -> None:
        self._set_popover(False)
        self.power_stack.set_visible_child_name("list")

    def _set_popover(self, state: bool) -> None:
        self._popover_open = state

    # ---------------------------------------------------------- pengaturan (lazy)
    def _row(self, title: str, desc: str, control: Gtk.Widget) -> Gtk.Widget:
        row = Gtk.Box(spacing=14)
        cls(row, "card-row")
        txt = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        txt.set_valign(Gtk.Align.CENTER)
        txt.pack_start(label(title, "row-title"), False, False, 0)
        if desc:
            d = label(desc, "row-desc")
            d.set_line_wrap(True)
            d.set_max_width_chars(36)
            txt.pack_start(d, False, False, 0)
        row.pack_start(txt, True, True, 0)
        control.set_valign(Gtk.Align.CENTER)
        row.pack_end(control, False, False, 0)
        return row

    def _card(self, rows: Sequence[Gtk.Widget]) -> Gtk.Widget:
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        cls(card, "card")
        for i, r in enumerate(rows):
            if i:
                sep = Gtk.Separator()
                cls(sep, "card-sep")
                card.pack_start(sep, False, False, 0)
            card.pack_start(r, False, False, 0)
        return card

    def _switch(self, key: str) -> Gtk.Switch:
        sw = Gtk.Switch()
        sw.set_active(bool(self.opts[key]))
        sw.connect("notify::active", lambda s, _p: self._set_opt(key, s.get_active()))
        return sw

    def _draw_avatar(self, area, cr):
        size, t = 34.0, THEMES[self.theme]
        cr.arc(size / 2, size / 2, size / 2, 0, 2 * math.pi)
        cr.clip()
        path = self.opts.get("avatar", "")
        if path:
            try:
                px = int(size * area.get_scale_factor())
                pb = GdkPixbuf.Pixbuf.new_from_file(path)
                k = px / min(pb.get_width(), pb.get_height())
                pb = pb.scale_simple(max(px, round(pb.get_width() * k)), max(px, round(pb.get_height() * k)),
                                     GdkPixbuf.InterpType.BILINEAR)
                surf = Gdk.cairo_surface_create_from_pixbuf(pb, area.get_scale_factor(), None)
                cr.set_source_surface(surf, (size - pb.get_width() / area.get_scale_factor()) / 2,
                                      (size - pb.get_height() / area.get_scale_factor()) / 2)
                cr.paint()
                return False
            except GLib.Error:
                pass  # berkas hilang atau rusak: kembali ke inisial
        cr.set_source_rgb(*t["ac"])
        cr.paint()
        cr.set_source_rgb(*t["onac"])
        cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(15)
        ext = cr.text_extents(self._initial)
        cr.move_to(size / 2 - ext.width / 2 - ext.x_bearing, size / 2 - ext.height / 2 - ext.y_bearing)
        cr.show_text(self._initial)
        return False

    def _pick_avatar(self):
        dlg = Gtk.FileChooserNative.new("Pilih foto profil", self, Gtk.FileChooserAction.OPEN, "Pilih", "Batal")
        flt = Gtk.FileFilter()
        flt.set_name("Gambar")
        flt.add_pixbuf_formats()
        dlg.add_filter(flt)
        self._set_popover(True)  # jangan tutup menu saat dialog mengambil fokus
        if dlg.run() == Gtk.ResponseType.ACCEPT:
            self._set_opt("avatar", dlg.get_filename())
            self.avatar.queue_draw()
        dlg.destroy()
        self._set_popover(False)
        self.present()

    def _clear_avatar(self):
        self._set_opt("avatar", "")
        self.avatar.queue_draw()

    # ----- aksi cepat -----
    def _build_quick_panel(self) -> Gtk.Widget:
        def sh(cmd):
            try:
                return subprocess.run(cmd, capture_output=True, text=True, timeout=1.5,
                                      env={**os.environ, "LC_ALL": "C"}).stdout
            except (OSError, subprocess.SubprocessError):
                return ""

        def run(*cmd):
            threading.Thread(target=sh, args=(list(cmd),), daemon=True).start()

        wrap = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        cls(wrap, "qa")
        wrap.pack_start(label("Aksi cepat", "section-title"), False, False, 0)
        row = Gtk.Box(spacing=8, homogeneous=True)
        gear = Gtk.Button(label="⚙  Pengaturan")
        cls(gear, "qa-card")
        gear.connect("clicked", lambda *_: self.toggle_settings())
        row.pack_start(gear, True, True, 0)
        switches = {}
        for key, text in (("wifi", "Wi-Fi"), ("bt", "Bluetooth")):
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            cls(card, "qa-card")
            sw = Gtk.Switch()
            sw.set_halign(Gtk.Align.END)
            sw.set_sensitive(False)
            card.pack_start(sw, False, False, 0)
            card.pack_start(label(text, "user-name"), False, False, 0)
            row.pack_start(card, True, True, 0)
            switches[key] = sw
        wrap.pack_start(row, False, False, 0)

        sliders = Gtk.Box(spacing=8, homogeneous=True)
        scales = {}
        for key, text in (("vol", "Volume"), ("bri", "Pencahayaan")):
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            cls(card, "qa-card")
            card.pack_start(label(text, "user-name"), False, False, 0)
            sc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0 if key == "vol" else 5, 100, 1)
            sc.set_draw_value(False)
            sc.set_sensitive(False)
            card.pack_start(sc, False, False, 0)
            sliders.pack_start(card, True, True, 0)
            scales[key] = sc
        wrap.pack_start(sliders, False, False, 0)

        def apply(wifi, bt, vol, bri):
            for sw, state, cmd in ((switches["wifi"], wifi, ("nmcli", "radio", "wifi")),
                                   (switches["bt"], bt, ("bluetoothctl", "power"))):
                if state is None:
                    sw.set_tooltip_text("Tidak tersedia di sistem ini")
                    continue
                sw.set_active(state)
                sw.set_sensitive(True)
                sw.connect("notify::active", lambda w, _p, c=cmd: run(*c, "on" if w.get_active() else "off"))
            for sc, value, cmd in ((scales["vol"], vol, ("pactl", "set-sink-volume", "@DEFAULT_SINK@")),
                                   (scales["bri"], bri, None)):
                if value is None:
                    sc.set_tooltip_text("Volume butuh pactl; pencahayaan butuh /sys/class/backlight")
                    continue
                sc.set_value(value)
                sc.set_sensitive(True)
                if cmd is None:
                    sc.connect("value-changed", lambda w: threading.Thread(
                        target=set_brightness, args=(int(w.get_value()),), daemon=True).start())
                else:
                    sc.connect("value-changed", lambda w, c=cmd: run(*c, f"{int(w.get_value())}%"))
            return False

        def read():
            w = sh(["nmcli", "radio", "wifi"]).strip()
            b = sh(["bluetoothctl", "show"])
            v = re.search(r"(\d+)%", sh(["pactl", "get-sink-volume", "@DEFAULT_SINK@"]))
            GLib.idle_add(apply, w == "enabled" if w else None, "Powered: yes" in b if "Powered:" in b else None,
                          int(v.group(1)) if v else None, read_brightness())

        threading.Thread(target=read, daemon=True).start()
        return wrap

    def _build_settings(self) -> Gtk.Widget:
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        head = Gtk.Box(spacing=8)
        head.set_margin_start(12)
        head.set_margin_end(18)
        head.set_margin_top(2)
        back = self._icon_button(("go-previous-symbolic",), "Kembali  (Esc)")
        back.connect("clicked", lambda *_: self.toggle_settings())
        head.pack_start(back, False, False, 0)
        head.pack_start(label("Pengaturan", "settings-h1"), False, False, 0)
        outer.pack_start(head, False, False, 0)

        sc = Gtk.ScrolledWindow()
        sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sc.set_vexpand(True)
        cls(sc, "grid-wrap")
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        cls(inner, "settings-pad")

        # tema
        inner.pack_start(label("TEMA", "group-label"), False, False, 0)
        sw_row = Gtk.Box(spacing=4)
        sw_row.set_halign(Gtk.Align.CENTER)
        sw_row.set_margin_top(10)
        sw_row.set_margin_bottom(10)
        for key, text in THEME_LABELS.items():
            sw_row.pack_start(self._make_swatch(key, text), False, False, 0)
        inner.pack_start(self._card([sw_row]), False, False, 0)

        # tampilan
        inner.pack_start(label("TAMPILAN", "group-label"), False, False, 0)
        scale_box = Gtk.Box(spacing=10)
        self.icon_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 40, 96, 8)
        self.icon_scale.set_draw_value(False)
        self.icon_scale.set_round_digits(0)
        self.icon_scale.set_value(self.opts["icon_size"])
        self.icon_scale.set_size_request(130, -1)
        self.icon_scale.connect("value-changed", self._on_icon_size)
        self.icon_size_lbl = label(f"{self.opts['icon_size']} px", "scale-value", xalign=1.0)
        self.icon_size_lbl.set_size_request(46, -1)
        scale_box.pack_start(self.icon_scale, True, True, 0)
        scale_box.pack_start(self.icon_size_lbl, False, False, 0)

        seg = Gtk.Box()
        cls(seg, "segmented")
        for pk, text in (("left", "Kiri"), ("right", "Kanan")):
            b = Gtk.Button(label=text)
            b.set_relief(Gtk.ReliefStyle.NONE)
            b.set_can_focus(False)
            if self.opts["position"] == pk:
                cls(b, "active")
            b.connect("clicked", lambda _b, k=pk: self._set_position(k))
            self._pos_buttons[pk] = b
            seg.pack_start(b, True, True, 0)
        inner.pack_start(self._card([
            self._row("Ukuran ikon", "Ikon dimuat sesuai ukuran ini", scale_box),
            self._row("Posisi menu", "Sisi layar tempat menu muncul", seg),
            self._row("Animasi", "Fade & transisi halus (nonaktifkan untuk CPU lebih hemat)",
                      self._switch("animations")),
        ]), False, False, 0)

        # perilaku
        inner.pack_start(label("PERILAKU", "group-label"), False, False, 0)
        inner.pack_start(self._card([
            self._row("Tutup setelah membuka aplikasi", "", self._switch("close_on_launch")),
            self._row("Tampilkan Terbaru", "Chip kategori aplikasi yang baru dibuka",
                      self._switch("show_recent")),
            self._row("Tampilkan Favorit", "Chip kategori aplikasi favorit",
                      self._switch("show_favorites")),
        ]), False, False, 0)

        inner.pack_start(label("PROFIL", "group-label"), False, False, 0)
        pics = Gtk.Box(spacing=6)
        for text, cb in (("Pilih gambar", self._pick_avatar), ("Hapus", self._clear_avatar)):
            b = Gtk.Button(label=text)
            b.set_relief(Gtk.ReliefStyle.NONE)
            cls(b, "pk-btn", "text")
            b.connect("clicked", lambda _b, f=cb: f())
            pics.pack_start(b, False, False, 0)
        inner.pack_start(self._card([self._row("Foto profil", "Tanpa gambar: inisial nama", pics)]), False, False, 0)

        # pemeliharaan
        inner.pack_start(label("PEMELIHARAAN", "group-label"), False, False, 0)
        b_scan = Gtk.Button(label="Pindai ulang")
        b_scan.set_relief(Gtk.ReliefStyle.NONE)
        cls(b_scan, "pk-btn", "text")
        b_scan.connect("clicked", lambda *_: self._rescan())
        b_clear = Gtk.Button(label="Hapus")
        b_clear.set_relief(Gtk.ReliefStyle.NONE)
        cls(b_clear, "pk-btn", "text")
        b_clear.connect("clicked", lambda *_: self._clear_recent())
        inner.pack_start(self._card([
            self._row("Indeks aplikasi", "Muat ulang daftar dari berkas .desktop", b_scan),
            self._row("Riwayat terbaru", "Hapus daftar aplikasi yang baru dibuka", b_clear),
        ]), False, False, 0)

        about = label(f"PockyRaa Menu {__version__} · tema dibagi dengan PockyRaa", "about")
        about.set_margin_top(18)
        inner.pack_start(about, False, False, 0)
        sc.add(inner)
        outer.pack_start(sc, True, True, 0)
        outer.show_all()
        return outer

    def _make_swatch(self, key: str, text: str) -> Gtk.Widget:
        btn = Gtk.Button()
        btn.set_relief(Gtk.ReliefStyle.NONE)
        btn.set_can_focus(False)
        cls(btn, "swatch-btn", *(["active"] if key == self.theme else []))
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        area = Gtk.DrawingArea()
        area.set_size_request(46, 46)
        area.connect("draw", self._draw_swatch, key)
        self._swatch_areas.append(area)
        box.pack_start(area, False, False, 0)
        box.pack_start(label(text, "swatch-label", xalign=0.5), False, False, 0)
        btn.add(box)
        btn.connect("clicked", lambda *_: self._set_theme(key))
        self._swatch_btns[key] = btn
        return btn

    def _draw_swatch(self, area: Gtk.DrawingArea, cr, key: str) -> bool:
        t = THEMES[key]
        w, h = area.get_allocated_width(), area.get_allocated_height()
        cx, cy, r = w / 2, h / 2, min(w, h) / 2 - 3
        # cakram latar
        cr.arc(cx, cy, r, 0, 2 * math.pi)
        cr.set_source_rgb(*t["bg"])
        cr.fill_preserve()
        cr.set_source_rgba(*t["ln"], 0.45)
        cr.set_line_width(1)
        cr.stroke()
        # permukaan (kiri-bawah) + aksen (kanan)
        cr.arc(cx, cy, r - 6, math.pi / 2, 3 * math.pi / 2)
        cr.close_path()
        cr.set_source_rgb(*t["sf2"])
        cr.fill()
        cr.arc(cx, cy, r - 6, -math.pi / 2, math.pi / 2)
        cr.close_path()
        cr.set_source_rgb(*t["ac"])
        cr.fill()
        if key == self.theme:                       # cincin pilihan
            cr.arc(cx, cy, r + 2, 0, 2 * math.pi)
            cr.set_source_rgb(*THEMES[self.theme]["ac"])
            cr.set_line_width(2)
            cr.stroke()
        return False

    # ---------------------------------------------------------- data
    def _load_apps(self) -> bool:
        cached = load_index()
        if cached is not None:
            self._apply_apps(cached)
            return False
        self._show_empty("Memindai aplikasi…", "Pertama kali butuh beberapa saat",
                         "view-refresh-symbolic")

        def worker() -> None:
            apps = scan_desktop_apps()
            save_index(apps)
            GLib.idle_add(self._apply_apps, apps)

        threading.Thread(target=worker, daemon=True, name="pocky-scan").start()
        return False

    def _apply_apps(self, apps: List[App]) -> bool:
        if self._closing:
            return False
        self.apps = apps
        self._by_id = {a.id: a for a in apps}
        self._by_id.update({a.id: a for a in self._power_apps})
        self._loaded = True
        self._rebuild_chips()
        self.refresh_view()
        gc.collect()
        gc.freeze()
        trim_memory()
        return False

    def _rescan(self) -> None:
        try:
            INDEX_FILE.unlink()
        except OSError:
            pass
        self._loaded = False
        self.toggle_settings()
        self._load_apps()

    def _clear_recent(self) -> None:
        self.recent = []
        save_lines(RECENT_FILE, [])
        if self._category == "recent":
            self.refresh_view()

    # ---------------------------------------------------------- chip
    def _categories(self) -> List[Tuple[str, str]]:
        chips = [("all", "Semua")]
        if self.opts["show_favorites"]:
            chips.append(("favorites", "Favorit"))
        if self.opts["show_recent"]:
            chips.append(("recent", "Terbaru"))
        present = {a.category for a in self.apps}
        chips += [(c, c) for c in CATEGORY_ORDER if c in present]
        return chips

    def _rebuild_chips(self) -> None:
        for child in self.chip_box.get_children():
            self.chip_box.remove(child)
            child.destroy()
        self._chip_buttons = {}
        chips = self._categories()
        if self._category not in dict(chips):
            self._category = "all"
        chips = sorted(chips, key=lambda c: c[0] != "favorites")
        for key, text in chips:
            b = Gtk.Button(label=text)
            b.set_relief(Gtk.ReliefStyle.NONE)
            b.set_can_focus(False)
            cls(b, "chip", *(["active"] if key == self._category else []))
            b.connect("clicked", lambda _b, k=key: self._select_category(k))
            self._chip_buttons[key] = b
            self.chip_box.pack_start(b, False, False, 0)
        self.chip_box.show_all()

    def _select_category(self, key: str) -> None:
        if key == self._category:
            return
        self._category = key
        for k, b in self._chip_buttons.items():
            ctx = b.get_style_context()
            (ctx.add_class if k == key else ctx.remove_class)("active")
        self.refresh_view()

    def _on_chip_scroll(self, sc: Gtk.ScrolledWindow, ev: Gdk.EventScroll) -> bool:
        ok, dx, dy = ev.get_scroll_deltas()
        if not ok:
            dy = {Gdk.ScrollDirection.UP: -1, Gdk.ScrollDirection.DOWN: 1}.get(ev.direction, 0)
            dx = 0
        adj = sc.get_hadjustment()
        step = (dy or dx) * 54
        adj.set_value(max(adj.get_lower(), min(adj.get_upper() - adj.get_page_size(),
                                               adj.get_value() + step)))
        return True

    # ---------------------------------------------------------- tampilan hasil
    def _pool(self, searching: bool) -> List[App]:
        cat = self._category
        if cat == "all":
            return self.apps + (self._power_apps if searching else [])
        if cat == "favorites":
            return [a for a in self.apps if a.id in self.favorites]
        if cat == "recent":
            return [self._by_id[i] for i in self.recent if i in self._by_id]
        return [a for a in self.apps if a.category == cat]

    def refresh_view(self) -> None:
        if not self._loaded:
            return
        q = self.search.get_text().strip()
        cmd_mode = q.startswith(">")
        tokens = [] if cmd_mode else q.lower().split()
        pool = self._pool(bool(tokens))

        if tokens:
            rank = {i: n for n, i in enumerate(self.recent[:8])}
            scored = []
            for a in pool:
                s = match_score(a, tokens)
                if s:
                    bonus = (4 if a.id in self.favorites else 0) + \
                            (3 - rank[a.id] * 3 // 8 if a.id in rank else 0)
                    scored.append((-(s * 10 + bonus), a.low_name, a))
            scored.sort(key=lambda x: (x[0], x[1]))
            results = [x[2] for x in scored]
        elif cmd_mode:
            results = []
        else:
            results = pool

        self._set_quick(q, results)
        titles = {"all": "Semua Aplikasi", "favorites": "Favorit", "recent": "Terbaru"}
        self.section_title.set_label("Hasil Pencarian" if tokens
                                     else titles.get(self._category, self._category))
        self.section_count.set_label(f"{len(results)} aplikasi" if results else "")
        self._set_results(results, q, cmd_mode)

    def _set_results(self, results: List[App], q: str, cmd_mode: bool) -> None:
        self._view = results
        self._grid_ver += 1
        self._vis_key = None
        self.grid.set_model(None)
        self.store.clear()
        for i, a in enumerate(results):
            tip = f"<b>{GLib.markup_escape_text(a.name)}</b>"
            if a.comment:
                tip += f"\n{GLib.markup_escape_text(a.comment)}"
            self.store.append((i, a.name, tip))
        self.grid.set_model(self.store)
        self.scroller.get_vadjustment().set_value(0)
        if results:
            self.view_stack.set_visible_child_name("grid")
            if q:
                self.grid.select_path(Gtk.TreePath.new_first())
            return
        if cmd_mode:
            self._show_empty("Mode perintah", "Tekan Enter untuk menjalankan perintah.",
                             "utilities-terminal-symbolic")
        elif q:
            self._show_empty("Tidak ada hasil", f"Tidak ada aplikasi yang cocok dengan “{q}”.")
        elif self._category == "favorites":
            self._show_empty("Belum ada favorit", "Klik kanan sebuah aplikasi lalu pilih Sematkan.",
                             "starred-symbolic")
        elif self._category == "recent":
            self._show_empty("Belum ada riwayat", "Aplikasi yang kamu buka akan muncul di sini.",
                             "document-open-recent-symbolic")
        else:
            self._show_empty("Kategori kosong", "Tidak ada aplikasi di kategori ini.")

    def _show_empty(self, title: str, desc: str, icon: str = "") -> None:
        self.empty_title.set_label(title)
        self.empty_desc.set_label(desc)
        self.empty_icon.set_from_icon_name(
            pick_icon((icon, "edit-find-symbolic", "system-search-symbolic") if icon
                      else ("edit-find-symbolic", "system-search-symbolic")), Gtk.IconSize.DIALOG)
        self.empty_icon.set_pixel_size(44)
        self.view_stack.set_visible_child_name("empty")

    # ----- kartu cepat -----
    def _set_quick(self, q: str, results: List[App]) -> None:
        quick: Optional[Tuple[str, str]] = None
        if q.startswith(">") and q[1:].strip():
            quick = ("cmd", q[1:].strip())
            self._fill_quick("utilities-terminal-symbolic", f"Jalankan  {quick[1]}",
                             "Perintah shell · Enter untuk menjalankan")
        else:
            calc = try_calculate(q)
            if calc is not None:
                quick = ("calc", calc)
                self._fill_quick("accessories-calculator-symbolic", f"{q}  =  {calc}",
                                 "Enter untuk menyalin hasil")
            elif q and not results and not q.startswith(">"):
                quick = ("web", q)
                self._fill_quick("web-browser-symbolic", f"Cari “{q}” di web",
                                 "Buka di peramban bawaan")
        self._quick = quick
        self.quick_rev.set_reveal_child(quick is not None)

    def _fill_quick(self, icon: str, title: str, hint: str) -> None:
        self.quick_icon.set_from_icon_name(
            pick_icon((icon, "system-search-symbolic")), Gtk.IconSize.DND)
        self.quick_icon.set_pixel_size(26)
        self.quick_title.set_label(title)
        self.quick_hint.set_label(hint)

    def _run_quick(self) -> None:
        if not self._quick:
            return
        kind, payload = self._quick
        if kind == "cmd":
            if spawn(["/bin/sh", "-c", payload]):
                self._after_launch()
        elif kind == "calc":
            cb = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
            cb.set_text(payload, -1)
            cb.store()
            self.quick_hint.set_label("Hasil disalin ✓")
        elif kind == "web":
            uri = "https://duckduckgo.com/?q=" + GLib.uri_escape_string(payload, None, True)
            try:
                Gio.AppInfo.launch_default_for_uri(uri, None)
                self._after_launch()
            except GLib.Error as exc:
                log.warning("gagal membuka web: %s", exc.message)

    # ---------------------------------------------------------- grid: ikon lazy
    def _visible_range(self) -> Tuple[int, int]:
        adj = self.scroller.get_vadjustment()
        key = (adj.get_value(), adj.get_page_size(), self._grid_ver, self._layout_key)
        if key != self._vis_key:
            self._vis_key = key
            rng = self.grid.get_visible_range()
            if rng:
                a, b = rng
                pad = self._cols * 2
                self._vis = (max(0, a.get_indices()[0] - pad), b.get_indices()[0] + pad)
            else:
                self._vis = (0, 80)
        return self._vis

    def _icon_data_func(self, _layout, cell, model, it, _data) -> None:
        idx = model.get_value(it, 0)
        lo, hi = self._visible_range()
        obj = None
        if lo <= idx <= hi and idx < len(self._view):
            obj = self._icons.get(self._view[idx].icon, self.opts["icon_size"],
                                  self.get_scale_factor())
        cell.set_property("pixbuf", None)
        cell.set_property("surface", None if obj is None else self._tile(obj))

    def _tile(self, obj):
        """Ikon aplikasi di atas kotak bersudut bulat."""
        size, scale = self.opts["icon_size"], self.get_scale_factor()
        cache = self.__dict__.setdefault("_tiles", {})
        key = (id(obj), size, scale, self.theme)
        if key not in cache:
            side = size + 18
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, side * scale, side * scale)
            surf.set_device_scale(scale, scale)
            cr = cairo.Context(surf)
            for cx, cy, a0 in ((side - 14, 14, -90), (side - 14, side - 14, 0), (14, side - 14, 90), (14, 14, 180)):
                cr.arc(cx, cy, 14, math.radians(a0), math.radians(a0 + 90))
            cr.close_path()
            cr.set_source_rgba(*THEMES[self.theme]["ac"], 0.10)
            cr.fill()
            icon = Gdk.cairo_surface_create_from_pixbuf(obj, scale, None) if isinstance(obj, GdkPixbuf.Pixbuf) else obj
            cr.set_source_surface(icon, 9, 9)
            cr.paint()
            cache[key] = (surf, obj)
        return cache[key][0]

    def _on_scroller_allocate(self, _sc, alloc) -> None:
        self._relayout(alloc.width - 6)

    def _relayout(self, avail: int) -> None:
        if avail < 120:
            return
        size = self.opts["icon_size"]
        min_w = max(84, size + 30)
        cols = max(2, avail // min_w)
        item_w = (avail - 4) // cols - 12  # margin grid dan padding tiap item
        key = (cols, item_w, size)
        if key == self._layout_key:
            return
        self._layout_key = key
        self._cols = cols
        self.cell_icon.set_fixed_size(size + 18, size + 18)
        self.cell_text.set_fixed_size(item_w - 2, -1)
        self.grid.set_item_width(item_w)
        self.grid.queue_resize()

    def _on_grid_motion(self, grid: Gtk.IconView, ev: Gdk.EventMotion) -> bool:
        path = grid.get_path_at_pos(int(ev.x), int(ev.y))
        if path is None:
            return False
        sel = grid.get_selected_items()
        if not sel or sel[0].get_indices()[0] != path.get_indices()[0]:
            grid.select_path(path)
        return False

    def _on_grid_button(self, grid: Gtk.IconView, ev: Gdk.EventButton) -> bool:
        if ev.button != 3:
            return False
        path = grid.get_path_at_pos(int(ev.x), int(ev.y))
        if path is None:
            return False
        grid.select_path(path)
        app = self._view[path.get_indices()[0]]
        rect = Gdk.Rectangle()
        rect.x, rect.y = int(ev.x), int(ev.y - self.scroller.get_vadjustment().get_value())
        rect.width = rect.height = 1
        self._show_app_menu(app, rect)
        return True

    def _on_item_activated(self, _grid, path: Gtk.TreePath) -> None:
        self.activate_app(self._view[path.get_indices()[0]])

    def _activate_current(self) -> None:
        """Enter dari kolom pencarian."""
        if self._quick and (self._quick[0] in ("calc", "cmd") or not self._view):
            self._run_quick()
            return
        sel = self.grid.get_selected_items()
        idx = sel[0].get_indices()[0] if sel else 0
        if 0 <= idx < len(self._view):
            self.activate_app(self._view[idx])

    # ---------------------------------------------------------- menu konteks
    def _show_app_menu(self, app: App, rect: Gdk.Rectangle) -> None:
        pop = Gtk.Popover.new(self.grid)
        cls(pop, "pk-pop")
        pop.set_pointing_to(rect)
        pop.set_position(Gtk.PositionType.BOTTOM)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        cls(body, "pop-body")

        def act(fn: Callable[[], None]) -> Callable[[], None]:
            def run() -> None:
                pop.popdown()
                fn()
            return run

        is_power = app.id.startswith("pocky:")
        body.pack_start(self._pop_item(
            "Buka", ("media-playback-start-symbolic",), act(lambda: self.activate_app(app))),
            False, False, 0)
        if not is_power:
            fav = app.id in self.favorites
            body.pack_start(self._pop_item(
                "Lepas dari Favorit" if fav else "Sematkan ke Favorit",
                ("non-starred-symbolic" if fav else "starred-symbolic",),
                act(lambda: self._toggle_favorite(app.id))), False, False, 0)
            for aid, text, _cmd in app.actions[:6]:
                body.pack_start(self._pop_item(
                    text, (), act(lambda a=aid: self.activate_app(app, a))), False, False, 0)
        pop.add(body)
        body.show_all()
        pop.connect("show", lambda *_: self._set_popover(True))
        pop.connect("closed", lambda *_: (self._set_popover(False), GLib.idle_add(pop.destroy)))
        pop.popup()

    # ---------------------------------------------------------- aksi
    def activate_app(self, app: App, action_id: str = "") -> None:
        if app.id.startswith("pocky:"):
            self._ask_power(app.id[6:])
            return
        if launch_app(app, action_id):
            self._track_recent(app.id)
            self._after_launch()

    def _after_launch(self) -> None:
        if self.opts["close_on_launch"]:
            GLib.timeout_add(150, self.close_menu)
        elif self._category == "recent":
            self.refresh_view()

    def _toggle_favorite(self, app_id: str) -> None:
        self.favorites ^= {app_id}
        save_lines(FAVORITES_FILE, sorted(self.favorites))
        if self._category == "favorites" or self.search.get_text().strip():
            self.refresh_view()

    def _track_recent(self, app_id: str) -> None:
        if app_id in self.recent:
            self.recent.remove(app_id)
        self.recent.insert(0, app_id)
        del self.recent[MAX_RECENT:]
        save_lines(RECENT_FILE, self.recent)

    # ---------------------------------------------------------- handler pengaturan
    def _set_opt(self, key: str, value) -> None:
        self.opts[key] = value
        save_menu_opts(self.opts)
        if key in ("show_recent", "show_favorites"):
            self._rebuild_chips()
            self.refresh_view()
        elif key == "animations":
            ms = 140 if value else 0
            self.pages.set_transition_duration(ms)
            self.quick_rev.set_transition_duration(ms)

    def _set_theme(self, key: str) -> None:
        if key == self.theme:
            return
        self.theme = key
        write_prefs_theme(key)
        self._apply_css()
        for k, b in self._swatch_btns.items():
            ctx = b.get_style_context()
            (ctx.add_class if k == key else ctx.remove_class)("active")
        for a in self._swatch_areas:
            a.queue_draw()

    def _set_position(self, pk: str) -> None:
        self.opts["position"] = pk
        save_menu_opts(self.opts)
        for k, b in self._pos_buttons.items():
            ctx = b.get_style_context()
            (ctx.add_class if k == pk else ctx.remove_class)("active")
        self._apply_geometry()

    def _on_icon_size(self, scale: Gtk.Scale) -> None:
        val = int(scale.get_value())
        self.icon_size_lbl.set_label(f"{val} px")
        if self._icon_timer:
            GLib.source_remove(self._icon_timer)
        self._icon_timer = GLib.timeout_add(160, self._commit_icon_size, val)

    def _commit_icon_size(self, val: int) -> bool:
        self._icon_timer = 0
        if val != self.opts["icon_size"]:
            self.opts["icon_size"] = val
            save_menu_opts(self.opts)
            self._icons.clear()
            self._layout_key = None
            self._relayout(self.scroller.get_allocated_width() - 6)
            self.grid.queue_draw()
            trim_memory()
        return False

    # ---------------------------------------------------------- navigasi
    def toggle_settings(self) -> None:
        if self._page == "apps":
            if not self._settings_built:
                self.pages.add_named(self._build_settings(), "settings")
                self._settings_built = True
            self._page = "settings"
            self.btn_settings.get_style_context().add_class("active")
        else:
            self._page = "apps"
            self.btn_settings.get_style_context().remove_class("active")
            if self._settings_built:
                self.pages.set_visible_child_name("apps")
                # bebaskan widget pengaturan agar RAM kembali turun
                GLib.timeout_add(400, self._drop_settings)
                return
        self.pages.set_visible_child_name(self._page)

    def _drop_settings(self) -> bool:
        if self._page == "apps" and self._settings_built:
            w = self.pages.get_child_by_name("settings")
            if w is not None:
                self.pages.remove(w)
                w.destroy()
            self._settings_built = False
            self._swatch_areas.clear()
            self._swatch_btns.clear()
            self._pos_buttons.clear()
            trim_memory()
        return False

    def _on_search_changed(self) -> None:
        if self._page == "settings" and self.search.get_text():
            self.toggle_settings()
        self.refresh_view()

    def on_key_press(self, _w, ev: Gdk.EventKey) -> bool:
        name = Gdk.keyval_name(ev.keyval) or ""
        ctrl = bool(ev.state & Gdk.ModifierType.CONTROL_MASK)
        alt = bool(ev.state & Gdk.ModifierType.MOD1_MASK)
        focus = self.get_focus()

        if name == "Escape":
            if self.search.get_text():
                self.search.set_text("")
            elif self._page == "settings":
                self.toggle_settings()
            else:
                self.close_menu()
            return True
        if ctrl and name in ("comma", "KP_Separator"):
            self.toggle_settings()
            return True
        if ctrl and name in ("f", "F", "l", "L"):
            self.search.grab_focus()
            return True
        if self._page != "apps" and not ctrl:
            return False

        if name in ("Down", "Tab") and focus is self.search and self._view:
            self.grid.grab_focus()
            sel = self.grid.get_selected_items()
            self.grid.set_cursor(sel[0] if sel else Gtk.TreePath.new_first(), None, False)
            return True
        if name == "Up" and focus is self.grid:
            sel = self.grid.get_selected_items()
            if not sel or sel[0].get_indices()[0] < self._cols:
                self.search.grab_focus_without_selecting()
                return True
        # ketik langsung dari grid -> masuk ke kolom pencarian
        if focus is self.grid and not ctrl and not alt and ev.string \
                and ev.string.isprintable() and ev.string != " ":
            self.search.grab_focus_without_selecting()
            self.search.set_text(self.search.get_text() + ev.string)
            self.search.set_position(-1)
            return True
        return False

    # ---------------------------------------------------------- siklus hidup
    def on_map(self, *_a) -> None:
        self.search.grab_focus()
        if self.opts["animations"] and not self._flat:
            self.set_opacity(0.0)
            state = {"n": 0}

            def tick() -> bool:
                state["n"] += 1
                self.set_opacity(min(1.0, state["n"] / 7))
                return state["n"] < 7

            GLib.timeout_add(14, tick)

    def on_active_changed(self, *_a) -> None:
        if self.is_active():
            self._was_active = True
            if self._blur_timer:
                GLib.source_remove(self._blur_timer)
                self._blur_timer = 0
        elif self._was_active and not self._popover_open and not self._blur_timer:
            self._blur_timer = GLib.timeout_add(140, self._close_if_inactive)

    def _close_if_inactive(self) -> bool:
        self._blur_timer = 0
        if not self.is_active() and not self._popover_open:
            self.close_menu(by_blur=True)
        return False

    def close_menu(self, by_blur: bool = False) -> bool:
        if self._closing:
            return False
        self._closing = True
        if by_blur:
            atomic_write(BLUR_STAMP, f"{time.time():.3f}")
        self.destroy()      # jendela terakhir -> Gtk.Application keluar -> RAM bebas
        return False


# ============================================================
# APLIKASI (single instance)
# ============================================================
class PockyMenuApp(Gtk.Application):
    def __init__(self, args: argparse.Namespace) -> None:
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.args = args
        self.win: Optional[MenuWindow] = None

    def do_activate(self) -> None:
        if self.win is not None:              # dipicu lagi saat terbuka -> toggle tutup
            self.win.close_menu()
            return
        if recently_blurred():                # klik tombol saat menu baru ditutup oleh blur
            return
        self.win = MenuWindow(self, self.args)
        self.win.connect("destroy", self._on_destroy)
        self.win.show_all()
        self.win.present()

    def _on_destroy(self, *_a) -> None:
        self.win = None


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="PockyRaa Menu — menu aplikasi bergaya modern.")
    p.add_argument("--position", choices=("left", "right"), help="paksa posisi (tidak disimpan)")
    p.add_argument("--rescan", action="store_true", help="abaikan cache & pindai ulang aplikasi")
    p.add_argument("--debug", action="store_true", help="tampilkan log debug")
    p.add_argument("--version", action="version", version=f"pockyraa_menu {__version__}")
    args, _unknown = p.parse_known_args(argv)
    return args


def main(argv: Optional[Sequence[str]] = None) -> int:
    # fungsi GTK usang masih bekerja di GTK 3; peringatannya hanya mengotori log
    warnings.filterwarnings("ignore", category=DeprecationWarning)
    args = parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.debug else logging.WARNING,
                        format="%(name)s: %(message)s")
    if args.rescan:
        try:
            INDEX_FILE.unlink()
        except OSError:
            pass
    GLib.set_prgname("pockyraa-menu")
    GLib.set_application_name("PockyRaa Menu")
    return PockyMenuApp(args).run([sys.argv[0]])


if __name__ == "__main__":
    sys.exit(main())

