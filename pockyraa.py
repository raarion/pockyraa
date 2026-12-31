#!/usr/bin/env python3
"""
PockyRaa v1.0 — Dynamic Island GTK 3 + Python 3 untuk Linux Mint XFCE.
"""

import warnings
import math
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
from datetime import datetime, date
from pathlib import Path


# ============================================================
# 0. AUTO-DETACH DARI TERMINAL (AGAR TIDAK IKUT TERTUTUP)
# ============================================================
def detach_from_terminal_if_needed():
    """Melepaskan proses dari terminal agar tetap berjalan di latar belakang."""
    if "--foreground" in sys.argv:
        return
    if os.environ.get("POCKYRAA_DETACHED") == "1":
        return
    if sys.stdout.isatty() or sys.stdin.isatty() or "--daemon" in sys.argv:
        env = os.environ.copy()
        env["POCKYRAA_DETACHED"] = "1"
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
        print("PockyRaa berjalan di latar belakang. Terminal ini aman untuk ditutup.")
        sys.exit(0)


detach_from_terminal_if_needed()

# Mulai dari folder rumah, agar terminal dan aplikasi yang diluncurkan tidak mewarisi folder pemanggil.
os.chdir(os.path.expanduser("~"))
signal.signal(signal.SIGHUP, signal.SIG_IGN)

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, GLib, Gio
import cairo


# ============================================================
# 1. KONSTANTA, PATH & KONTRAK MODUL EKOSISTEM
# ============================================================
HOME = Path.home()
CACHE_DIR = HOME / ".cache" / "pockyraa"
STATE_DIR = HOME / ".local" / "state" / "pockyraa"
TODOS_FILE = CACHE_DIR / "todos.txt"
QUICK_FILE = CACHE_DIR / "quickcmd.txt"
NOTES_FILE = CACHE_DIR / "notes.txt"
SHELF_FILE = CACHE_DIR / "shelf.txt"
PREFS_FILE = STATE_DIR / "prefs.txt"
LOC_FILE = STATE_DIR / "location.txt"

DIM = {
    "open_w": 600,
    "idle_w": 232,
    "pill_max": 360,      # lebar terbesar pil saat ada aktivitas
    "idle_h": 36,
    "slime_pad_l": 64,
    "open_h": 620,      # batas tinggi panel; dikecilkan bila layar pendek
    "edge_gap": 10,
    "pad": 16,
    "radius": 28,
    "scroll_step": 88,
}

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
        "tx3": (0.498, 0.643, 0.553),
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
        "tx3": (0.443, 0.443, 0.486),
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
        "tx3": (0.553, 0.553, 0.596),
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
        "tx3": (0.812, 0.596, 0.647),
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
        "tx3": (0.345, 0.588, 0.541),
        "ac": (0.282, 1.0, 0.745),
        "onac": (0.027, 0.020, 0.059),
        "warn": (1.0, 0.745, 0.282),
    },
}

MODULE_SPECS = {
    "menu": {
        "label": "PockyRaa-Menu",
        "files": ("pockyraa_menu.py", "pockyraa-menu.py"),
        "bins": ("pockyraa-menu",),
        "docs": ("DOCS/INSTALL-MENU.md", "INSTALL-MENU.md", "README.md"),
        "url": "https://github.com/raarion/pockyraa#pockyraa-menu",
    },
    "dock": {
        "label": "PockyRaa-Dock",
        "files": ("pockyraa_dock.py", "pockyraa-dock.py"),
        "bins": ("pockyraa-dock",),
        "docs": ("DOCS/INSTALL-DOCK.md", "INSTALL-DOCK.md", "README.md"),
        "url": "https://github.com/raarion/pockyraa#pockyraa-dock",
    },
}

CITIES = [
    {"name": "Batam", "kec": "-", "kab": "Kepulauan Riau", "lat": 1.05, "lon": 104.03, "tz": 7},
    {"name": "Kab. Tangerang", "kec": "Pakuhaji", "kab": "Kabupaten Tangerang", "lat": -6.08, "lon": 106.92, "tz": 7},
    {"name": "Jakarta", "kec": "Menteng", "kab": "Jakarta Pusat", "lat": -6.20, "lon": 106.85, "tz": 7},
    {"name": "Bandung", "kec": "Coblong", "kab": "Bandung", "lat": -6.92, "lon": 107.61, "tz": 7},
    {"name": "Yogyakarta", "kec": "Gondokusuman", "kab": "Yogyakarta", "lat": -7.80, "lon": 110.37, "tz": 7},
    {"name": "Surabaya", "kec": "Genteng", "kab": "Surabaya", "lat": -7.25, "lon": 112.75, "tz": 7},
    {"name": "Medan", "kec": "Medan Kota", "kab": "Medan", "lat": 3.59, "lon": 98.67, "tz": 7},
    {"name": "Makassar", "kec": "Mariso", "kab": "Makassar", "lat": -5.15, "lon": 119.43, "tz": 8},
    {"name": "Denpasar", "kec": "Denpasar Selatan", "kab": "Denpasar", "lat": -8.65, "lon": 115.22, "tz": 8},
]

WEEKDAY_ID = ["Minggu", "Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu"]
WEEKDAY_SHORT = ["Min", "Sen", "Sel", "Rab", "Kam", "Jum", "Sab"]
MONTH_ID = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember"
]
MONTH_SHORT = [
    "Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
    "Jul", "Agu", "Sep", "Okt", "Nov", "Des"
]
HIJRI_MONTH = [
    "Muharram", "Safar", "Rabiul Awal", "Rabiul Akhir",
    "Jumadil Awal", "Jumadil Akhir", "Rajab", "Syaaban", "Ramadhan", "Syawal",
    "Zulkaidah", "Zulhijah"
]

ACCESSORIES = ["none", "kopiah", "headset", "kacamata", "pita", "kupluk"]
ACC_LABEL = {
    "none": "Polos",
    "kopiah": "Kopiah",
    "headset": "Headset",
    "kacamata": "Kacamata",
    "pita": "Pita",
    "kupluk": "Kupluk",
}

POSITIONS = ["top", "left", "right", "notch"]
POS_LABEL = {"top": "Atas", "left": "Kiri", "right": "Kanan", "notch": "Notch"}
FONT_FAMILY = "Nunito"


# ============================================================
# 2. ALGORITMA SHOLAT (NOAA + Kemenag) & HIJRIYAH
# ============================================================
def julian_day(year: int, month: int, day: int, hour_utc: float = 0.0) -> float:
    """Menghitung nilai Julian Day dari tanggal Masehi."""
    if month <= 2:
        year -= 1
        month += 12
    a = year // 100
    b = 2 - a + (a // 4)
    jd = int(365.25 * (year + 4716)) + int(30.6001 * (month + 1)) + day + b - 1524.5
    return jd + hour_utc / 24.0


def sun_position(jd: float):
    """Menghitung deklinasi matahari dan equation of time pada Julian Day tertentu."""
    d = jd - 2451545.0
    g = (357.529 + 0.98560028 * d) % 360.0
    q = (280.459 + 0.98564736 * d) % 360.0
    l_deg = q + 1.915 * math.sin(math.radians(g)) + 0.020 * math.sin(math.radians(2 * g))
    e = 23.439 - 3.6e-7 * d
    ra_hr = math.degrees(
        math.atan2(math.cos(math.radians(e)) * math.sin(math.radians(l_deg)),
                   math.cos(math.radians(l_deg)))
    ) / 15.0
    ra_hr = (ra_hr + 24.0) % 24.0
    eqt = q / 15.0 - ra_hr
    eqt = ((eqt + 12.0) % 24.0 + 24.0) % 24.0 - 12.0
    decl = math.degrees(math.asin(math.sin(math.radians(e)) * math.sin(math.radians(l_deg))))
    return decl, eqt


def time_angle(lat: float, decl: float, altitude: float) -> float:
    """Menghitung sudut waktu (jam) untuk ketinggian matahari tertentu."""
    lat_r = math.radians(lat)
    dec_r = math.radians(decl)
    alt_r = math.radians(altitude)
    num = math.sin(alt_r) - math.sin(lat_r) * math.sin(dec_r)
    den = math.cos(lat_r) * math.cos(dec_r)
    val = max(-1.0, min(1.0, num / den))
    return math.degrees(math.acos(val)) / 15.0


def asr_altitude(lat: float, decl: float, factor: float = 1.0) -> float:
    """Menghitung sudut ketinggian matahari untuk waktu Asar."""
    lat_r = math.radians(lat)
    dec_r = math.radians(decl)
    return math.degrees(math.atan(1.0 / (factor + math.tan(abs(lat_r - dec_r)))))


def compute_prayer(lat: float, lon: float, tz: float, year: int, month: int, day: int):
    """Menghitung 6 jadwal waktu (Subuh, Terbit, Zuhur, Asar, Magrib, Isya)."""
    jd0 = julian_day(year, month, day)
    decl, eqt = sun_position(jd0)
    dhuhr = 12.0 + tz - lon / 15.0 - eqt / 60.0 + 65.0 / 3600.0
    fajr_t = dhuhr - time_angle(lat, decl, -20.0)
    sunrise_t = dhuhr - time_angle(lat, decl, -0.833)
    asr_t = dhuhr + time_angle(lat, decl, asr_altitude(lat, decl, 1.0))
    maghrib_t = dhuhr + time_angle(lat, decl, -0.833)
    isha_t = dhuhr + time_angle(lat, decl, -18.0)
    return [
        {"name": "Subuh", "t": fajr_t},
        {"name": "Terbit", "t": sunrise_t},
        {"name": "Zuhur", "t": dhuhr},
        {"name": "Asar", "t": asr_t},
        {"name": "Magrib", "t": maghrib_t},
        {"name": "Isya", "t": isha_t},
    ]


def fmt_hm(hours: float) -> str:
    """Memformat nilai jam desimal menjadi string HH:MM."""
    h = hours % 24.0
    if h < 0:
        h += 24.0
    total_m = int(round(h * 60.0)) % 1440
    return f"{total_m // 60:02d}:{total_m % 60:02d}"


def countdown_str(mins: float) -> str:
    """Memformat sisa menit menjadi string hitung mundur (mis. '1j 15m')."""
    m = max(0, int(round(mins)))
    if m >= 60:
        return f"{m // 60}j {m % 60}m"
    return f"{m}m"


def to_hijri(year: int, month: int, day: int):
    """Mengonversi tanggal Masehi menjadi tuple Hijriyah (tahun, bulan, hari)."""
    jd = julian_day(year, month, day)
    l1 = jd - 1948439.5
    n = int(math.floor(l1 / 10631.0))
    rem = l1 - 10631 * n
    if rem >= 30 * 354:
        j = int(math.floor((rem - 30 * 354 + 1) / 355.0))
    else:
        j = int(math.floor(rem / 354.0))
    l2 = rem - 354 * j - int(math.floor((j + 2) / 11.0))
    if l2 < 0:
        l2 += 354
        j -= 1
    hy = 30 * n + j + 1
    doy = int(math.floor(l2 + 0.5))
    lens = [30, 29, 30, 29, 30, 29, 30, 29, 30, 29, 30, 29]
    cyc = ((hy - 1) % 30) + 1
    if cyc in (2, 5, 7, 10, 13, 16, 18, 21, 24, 26, 29):
        lens[11] = 30
    hm_idx = 1
    d = doy
    for i in range(12):
        if d <= lens[i]:
            hm_idx = i + 1
            break
        d -= lens[i]
    return hy, hm_idx, max(1, d)


def hijri_str(dt: datetime) -> str:
    """Mengembalikan tanggal Hijriyah terformat sebagai string."""
    hy, hm, hd = to_hijri(dt.year, dt.month, dt.day)
    return f"{hd} {HIJRI_MONTH[hm - 1]} {hy} H"


def days_in_month(year: int, month: int) -> int:
    """Mengembalikan jumlah hari pada bulan & tahun tertentu (mendukung kabisat)."""
    if month == 2:
        leap = (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)
        return 29 if leap else 28
    return [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1]


# ============================================================
# 3. UTILITAS SISTEM, RESOLVER MODUL, WIFI, MEDIA & LAUNCHER
# ============================================================
def run_cmd(cmd: str, timeout: float = 2.5) -> str:
    """Menjalankan perintah shell secara sinkron dan mengembalikan output stdout."""
    try:
        out = subprocess.check_output(
            ["bash", "-c", cmd],
            stderr=subprocess.DEVNULL,
            timeout=timeout,
            text=True,
        )
        return out.strip()
    except Exception:
        return ""


def spawn_detached(cmd: str):
    """Menjalankan perintah shell secara terpisah (detached) di latar belakang."""
    try:
        subprocess.Popen(
            ["bash", "-c", cmd],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            close_fds=True,
        )
    except Exception:
        pass


def resolve_module_path(module_key: str):
    """Mencari berkas skrip atau biner modul opsional (menu/dock) di direktori standar."""
    spec = MODULE_SPECS.get(module_key)
    if not spec:
        return None
    base_dir = Path(__file__).resolve().parent
    search_dirs = [
        base_dir,
        HOME / ".local/share/pockyraa",
        HOME / ".local/lib/pockyraa",
    ]
    for d in search_dirs:
        for fname in spec["files"]:
            candidate = d / fname
            if candidate.is_file():
                return candidate
    for bname in spec["bins"]:
        found = shutil.which(bname)
        if found:
            return Path(found)
    return None


def resolve_module_guide(module_key: str):
    """Mengembalikan URI panduan lokal atau URL GitHub untuk modul tertentu."""
    spec = MODULE_SPECS.get(module_key)
    if not spec:
        return None
    base_dir = Path(__file__).resolve().parent
    search_dirs = [base_dir, HOME / ".local/share/pockyraa", HOME / ".config/pockyraa"]
    for d in search_dirs:
        for doc in spec["docs"]:
            p = d / doc
            if p.is_file():
                return p.as_uri()
    return spec["url"]


def scan_desktop_apps():
    """Memindai berkas .desktop sistem & pengguna untuk menu launcher aplikasi."""
    dirs = [
        Path("/usr/share/applications"),
        Path("/usr/local/share/applications"),
        HOME / ".local/share/applications",
    ]
    apps = []
    seen = set()
    for d in dirs:
        if not d.exists():
            continue
        for fp in sorted(d.glob("*.desktop")):
            if fp.name in seen:
                continue
            seen.add(fp.name)
            try:
                name = ""
                exec_cmd = ""
                no_display = False
                categories = ""
                for line in fp.read_text(encoding="utf-8", errors="ignore").splitlines():
                    if line.startswith("[") and line != "[Desktop Entry]":
                        break
                    if line.startswith("Name=") and not name:
                        name = line.split("=", 1)[1].strip()
                    elif line.startswith("Exec=") and not exec_cmd:
                        raw = line.split("=", 1)[1].strip()
                        exec_cmd = re.sub(r"\s+%[fFuUdDnNickvm]", "", raw).strip()
                    elif line.startswith("NoDisplay=true") or line.startswith("Hidden=true"):
                        no_display = True
                    elif line.startswith("Categories="):
                        categories = line.split("=", 1)[1].strip()
                if name and exec_cmd and not no_display:
                    apps.append({
                        "name": name,
                        "exec": exec_cmd,
                        "cat": categories.split(";")[0] if categories else "App",
                    })
            except Exception:
                continue
    apps.sort(key=lambda x: x["name"].lower())
    return apps


class SystemMonitor:
    """Memantau status sistem (volume, Wi-Fi, Bluetooth, baterai, media, CPU/RAM/NET)."""

    def __init__(self):
        """Inisialisasi cache metrik sistem dan riwayat grafik."""
        self.last_refresh = 0.0
        self.vol = 50
        self.vol_mute = False
        self.wifi = False
        self.wifi_ssid = ""
        self.wifi_list = []
        self.wifi_scanning = False
        self.wifi_status_msg = ""
        self.bt = False

        self.media_status = "Stopped"
        self.media_title = ""
        self.media_artist = ""

        self.cpu_cur = 0.0
        self.ram_cur = 0.0
        self.net_cur = 0.0
        self.bat = "AC"
        self.cpu_hist = []
        self.ram_hist = []
        self.net_hist = []
        self._prev_cpu = None
        self._prev_net = None
        self._prev_net_t = None

    def _read_cpu_pct(self) -> float:
        """Membaca persentase penggunaan CPU dari /proc/stat."""
        try:
            with open("/proc/stat", "r") as f:
                parts = f.readline().split()[1:]
            vals = [int(x) for x in parts[:8]]
            idle = vals[3] + vals[4]
            total = sum(vals)
            if self._prev_cpu is not None:
                dt = total - self._prev_cpu[0]
                di = idle - self._prev_cpu[1]
                if dt > 0:
                    self._prev_cpu = (total, idle)
                    return max(0.0, min(100.0, (dt - di) * 100.0 / dt))
            self._prev_cpu = (total, idle)
        except Exception:
            pass
        return self.cpu_cur

    def _read_ram_pct(self) -> float:
        """Membaca persentase penggunaan RAM dari /proc/meminfo."""
        try:
            info = {}
            with open("/proc/meminfo", "r") as f:
                for line in f:
                    if line.startswith(("MemTotal:", "MemAvailable:")):
                        k, v = line.split(":")
                        info[k] = float(v.strip().split()[0])
            total = info.get("MemTotal", 0.0)
            avail = info.get("MemAvailable", 0.0)
            if total > 0:
                return max(0.0, min(100.0, (total - avail) * 100.0 / total))
        except Exception:
            pass
        return self.ram_cur

    def _read_net_kbs(self) -> float:
        """Menghitung kecepatan trafik jaringan total (KB/s) dari /proc/net/dev."""
        now_t = time.monotonic()
        rx_tx = 0
        try:
            with open("/proc/net/dev", "r") as f:
                for line in f.readlines()[2:]:
                    iface, data = line.split(":", 1)
                    if iface.strip() == "lo":
                        continue
                    fields = data.split()
                    rx_tx += int(fields[0]) + int(fields[8])
            if self._prev_net is not None and self._prev_net_t is not None:
                elapsed = max(0.1, now_t - self._prev_net_t)
                diff = max(0, rx_tx - self._prev_net)
                self._prev_net = rx_tx
                self._prev_net_t = now_t
                return (diff / 1024.0) / elapsed
            self._prev_net = rx_tx
            self._prev_net_t = now_t
        except Exception:
            pass
        return self.net_cur

    def _read_battery(self) -> str:
        """Membaca kapasitas baterai dari /sys/class/power_supply atau mengembalikan 'AC'."""
        bat_root = Path("/sys/class/power_supply")
        if not bat_root.exists():
            return "AC"
        for p in sorted(bat_root.iterdir()):
            if p.name.startswith("BAT"):
                cap = p / "capacity"
                if cap.exists():
                    return cap.read_text().strip()
        return "AC"

    def _dbus(self, name, path, iface, method, args=None):
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        return bus.call_sync(name, path, iface, method, args, None, Gio.DBusCallFlags.NONE, 400, None)

    def _mpris_player(self):
        """(nama bus, status, metadata) pemutar MPRIS; yang sedang memutar diutamakan."""
        best = None
        try:
            names = self._dbus("org.freedesktop.DBus", "/org/freedesktop/DBus",
                               "org.freedesktop.DBus", "ListNames").unpack()[0]
        except Exception:
            return None
        for name in names:
            if not name.startswith("org.mpris.MediaPlayer2."):
                continue
            try:
                props = self._dbus(name, "/org/mpris/MediaPlayer2", "org.freedesktop.DBus.Properties", "GetAll",
                                   GLib.Variant("(s)", ("org.mpris.MediaPlayer2.Player",))).unpack()[0]
            except Exception:
                continue
            item = (name, props.get("PlaybackStatus", "Stopped"), props.get("Metadata", {}))
            if item[1] == "Playing":
                return item
            if item[1] == "Paused" and best is None:
                best = item
        return best

    def _pulse_stream(self) -> str:
        """Nama aplikasi yang sedang mengeluarkan suara, untuk pemutar tanpa MPRIS."""
        out = run_cmd("LC_ALL=C pactl list sink-inputs 2>/dev/null", timeout=0.6)
        for block in out.split("Sink Input #"):
            if "Corked: no" in block:
                found = re.search(r'application\.name = "(.*)"', block)
                if found:
                    return found.group(1)
        return ""

    def refresh_media(self):
        """Memperbarui status, judul, dan artis dari MPRIS, lalu PulseAudio."""
        player = self._mpris_player()
        app = ""
        if not (player and player[1] == "Playing"):
            if time.monotonic() - getattr(self, "_pulse_at", -9.0) >= 6.0:
                self._pulse_at, self._pulse_app = time.monotonic(), self._pulse_stream()
            app = self._pulse_app
        if player and not app:
            name, status, meta = player
            url = str(meta.get("xesam:url", ""))
            self.media_status = status
            self.media_title = meta.get("xesam:title") or url.rstrip("/").rsplit("/", 1)[-1] or "Media Aktif"
            self.media_artist = ", ".join(meta.get("xesam:artist", [])) or name.split(".")[3].title()
            self.media_bus = name
        elif app:
            self.media_status, self.media_title, self.media_artist = "Playing", app, "Tanpa kontrol pemutar"
            self.media_bus = ""
        else:
            self.media_status, self.media_title, self.media_artist = "Stopped", "", ""
            self.media_bus = ""

    def media_command(self, method: str):
        """Previous, PlayPause, atau Next pada pemutar yang sedang tampil."""
        if getattr(self, "media_bus", ""):
            try:
                self._dbus(self.media_bus, "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player", method)
            except Exception:
                pass

    def refresh(self, force: bool = False, is_open: bool = False):
        """Menyegarkan seluruh metrik sistem dengan interval adaptif (idle vs open)."""
        now = time.monotonic()
        # media murah (D-Bus) dan harus sigap; sisanya memanggil perintah luar, jadi jarang
        if force or (now - getattr(self, "_media_at", 0.0)) >= (1.5 if is_open else 3.0):
            self._media_at = now
            self.refresh_media()
        interval = 4.0 if is_open else 15.0
        if not force and (now - self.last_refresh) < interval:
            return
        self.last_refresh = now

        v_str = run_cmd("pactl get-sink-volume @DEFAULT_SINK@ 2>/dev/null | grep -oE '[0-9]+%' | head -1", timeout=0.6)
        if v_str.endswith("%"):
            try:
                self.vol = int(v_str[:-1])
            except ValueError:
                pass
        m_str = run_cmd("pactl get-sink-mute @DEFAULT_SINK@ 2>/dev/null | grep -oE 'yes|no'", timeout=0.6)
        if m_str:
            self.vol_mute = (m_str == "yes")

        self.wifi = (run_cmd("nmcli -t -f WIFI g 2>/dev/null", timeout=0.6) == "enabled")
        if self.wifi:
            active_line = run_cmd("nmcli -t -f ACTIVE,SSID dev wifi list --rescan no 2>/dev/null | grep '^yes:' | head -1", timeout=0.8)
            self.wifi_ssid = active_line.split(":", 1)[1] if ":" in active_line else ""
        else:
            self.wifi_ssid = ""

        self.bt = ("Powered: yes" in run_cmd("bluetoothctl show 2>/dev/null", timeout=0.6))
        self.bat = self._read_battery()

        if is_open:
            self.cpu_cur = round(self._read_cpu_pct(), 1)
            self.ram_cur = round(self._read_ram_pct(), 1)
            self.net_cur = round(self._read_net_kbs(), 1)

            for arr, val in (
                (self.cpu_hist, self.cpu_cur),
                (self.ram_hist, self.ram_cur),
                (self.net_hist, self.net_cur),
            ):
                arr.append(val)
                if len(arr) > 40:
                    arr.pop(0)

    def scan_wifi_async(self, done_cb=None):
        """Memindai jaringan Wi-Fi secara asinkron di thread latar belakang."""
        if self.wifi_scanning:
            return
        self.wifi_scanning = True
        self.wifi_status_msg = "Memindai jaringan Wi-Fi..."

        def worker():
            out = run_cmd(
                "nmcli -t -f ACTIVE,SSID,SIGNAL,SECURITY dev wifi list --rescan auto 2>/dev/null",
                timeout=6.0,
            )
            nets = []
            seen = set()
            for line in out.splitlines():
                parts = line.split(":")
                if len(parts) < 4:
                    continue
                active = parts[0] == "yes"
                sec = parts[-1].strip()
                sig = parts[-2].strip()
                ssid = ":".join(parts[1:-2]).strip()
                if not ssid or ssid in seen:
                    continue
                seen.add(ssid)
                try:
                    sig_i = int(sig)
                except ValueError:
                    sig_i = 0
                nets.append({
                    "ssid": ssid,
                    "active": active,
                    "signal": sig_i,
                    "secure": bool(sec and sec != "--"),
                })
            nets.sort(key=lambda x: (not x["active"], -x["signal"]))
            self.wifi_list = nets[:8]
            self.wifi_scanning = False
            self.wifi_status_msg = "" if nets else "Tidak ada jaringan Wi-Fi terdeteksi."
            if done_cb:
                GLib.idle_add(done_cb)

        threading.Thread(target=worker, daemon=True).start()

    def connect_wifi_async(self, ssid: str, password: str = "", done_cb=None):
        """Menyambungkan ke jaringan Wi-Fi secara asinkron via nmcli."""
        self.wifi_status_msg = f"Menyambungkan ke {ssid}..."

        def worker():
            q_ssid = shlex.quote(ssid)
            if password:
                q_pass = shlex.quote(password)
                cmd = f"nmcli dev wifi connect {q_ssid} password {q_pass}"
            else:
                cmd = f"nmcli con up id {q_ssid} || nmcli dev wifi connect {q_ssid}"
            proc = subprocess.run(
                ["bash", "-c", cmd],
                capture_output=True,
                text=True,
                timeout=15.0,
            )
            if proc.returncode == 0:
                self.wifi_status_msg = f"Terhubung ke {ssid}"
                self.wifi_ssid = ssid
            else:
                err = (proc.stderr or proc.stdout or "Gagal terhubung").strip().splitlines()
                self.wifi_status_msg = f"Gagal: {err[-1][:46]}" if err else "Gagal terhubung"
            self.scan_wifi_async(done_cb)
            if done_cb:
                GLib.idle_add(done_cb)

        threading.Thread(target=worker, daemon=True).start()

    def set_volume(self, val: int):
        """Mengatur volume output audio (0-100%)."""
        val = max(0, min(100, int(val)))
        self.vol = val
        spawn_detached(
            f"pactl set-sink-volume @DEFAULT_SINK@ {val}% 2>/dev/null "
            f"|| amixer -q -D pulse sset Master {val}% 2>/dev/null"
        )

    def toggle_mute(self):
        """Mengaktifkan/mematikan mode bisu (mute) pada audio utama."""
        self.vol_mute = not self.vol_mute
        spawn_detached(
            "pactl set-sink-mute @DEFAULT_SINK@ toggle 2>/dev/null "
            "|| amixer -q -D pulse sset Master toggle 2>/dev/null"
        )

    def toggle_wifi(self, done_cb=None):
        """Menyalakan atau mematikan radio Wi-Fi melalui nmcli."""
        target = "off" if self.wifi else "on"
        self.wifi = not self.wifi
        spawn_detached(f"nmcli radio wifi {target} 2>/dev/null")
        if self.wifi:
            GLib.timeout_add(1200, lambda: (self.scan_wifi_async(done_cb), False)[1])
        else:
            self.wifi_list = []
            self.wifi_ssid = ""

    def toggle_bt(self):
        """Menyalakan atau mematikan adaptor Bluetooth melalui bluetoothctl."""
        target = "off" if self.bt else "on"
        self.bt = not self.bt
        spawn_detached(f"bluetoothctl power {target} 2>/dev/null")


# ============================================================
# 4. STATE APLIKASI & FILE I/O
# ============================================================
FONT_SIZES = (("kecil", "Huruf kecil", 0.92), ("sedang", "Sedang", 1.0), ("besar", "Besar", 1.08))
FONT_SCALE = 0.92  # diubah lewat pengaturan di tab Gaya
TAB_KEYS = ("home", "day", "focus", "notes", "tools", "look")
FIXED_TAB = "look"  # tab Gaya memuat pengaturan, jadi tidak bisa disembunyikan
PILL_ITEMS = (("media", "Media"), ("focus", "Fokus"), ("prayer", "Sholat"),
              ("charger", "Charger"), ("battery", "Baterai lemah"))


class PockyState:
    """Menyimpan seluruh state UI, preferensi, data pengguna, dan status modul."""

    def __init__(self):
        """Inisialisasi state awal dan memuat preferensi serta data lokal."""
        self.theme = "poko"
        self.position = "top"
        self.auto_hide_fs = True
        self.city_idx = 1
        self.custom_loc = None
        self.open = False
        self.tab = "home"
        self.tab_order = list(TAB_KEYS)
        self.tab_hidden = set()
        self.pill_off = set()
        self.set_font("kecil")
        self._prefs_seen = {}
        self._prefs_mtime = 0

        # Status modul ekosistem opsional & notifikasi pintar
        self.menu_enabled = False
        self.dock_enabled = False
        self.module_notice = None

        self.popover = None
        self.wifi_target_ssid = ""
        self.app_query = ""
        self.all_apps = []

        self.cur_w = float(DIM["idle_w"])
        self.cur_h = float(DIM["idle_h"])
        self.tgt_w = float(DIM["idle_w"])
        self.tgt_h = float(DIM["idle_h"])

        self.view_x = 0.0
        self.view_y = 0.0
        self.view_w = 0.0
        self.view_h = 0.0
        self.scroll_y = 0.0
        self.scroll_tgt = 0.0
        self.content_h = 0.0

        self.mouse_x = 0.0
        self.mouse_y = 0.0
        self.mouse_in = False
        self.hover_id = None
        self.hitboxes = []

        self.accessory = "kacamata"
        self.blink_timer = 2.8
        self.blink_phase = 0.0
        self.poko_bounce = 0.0
        self.poko_mood = "idle"
        self.anim_t = 0.0
        self.slime_prog = 0.0
        self.slime_hover_active = False
        self.slime_cmd = "xfce4-popup-whiskermenu || xfce4-appfinder &"

        self.focus_mode = "focus"
        self.focus_tot = 1500
        self.focus_left = 1500
        self.focus_run = False
        self.focus_until = 0.0

        self.water = 0
        self.todos = []
        self.quickcmd = []
        self.notes = ""
        self.shelf = []
        self.cal_offset = 0

        self.input_mode = None
        self.input_buf = ""
        self.input_selected = False
        self._draft_loc = None

        self.sys = SystemMonitor()
        self.load_all()

    def theme_colors(self):
        """Mengembalikan palet warna RGB untuk tema yang sedang aktif."""
        t = THEMES.get(self.theme, THEMES["poko"])
        # di dalam kartu, ubin berwarna "sf" dinaikkan agar tidak menyatu dengan latar kartu
        return {**t, "sf": t["sf2"]} if getattr(self, "in_card", False) else t

    def active_location(self):
        """Mengembalikan lokasi aktif (kustom atau preset kota)."""
        if self.custom_loc:
            return self.custom_loc
        return CITIES[max(0, min(len(CITIES) - 1, self.city_idx))]

    def next_prayer(self):
        """Menghitung waktu sholat berikutnya beserta sisa menitnya."""
        loc = self.active_location()
        now = datetime.now()
        now_min = now.hour * 60.0 + now.minute + now.second / 60.0
        times = compute_prayer(loc["lat"], loc["lon"], loc["tz"], now.year, now.month, now.day)
        for p in times:
            m = p["t"] * 60.0
            if p["name"] != "Terbit" and m > now_min:
                return p["name"], m - now_min, times
        return "Subuh", times[0]["t"] * 60.0 + 1440.0 - now_min, times

    def ensure_files(self):
        """Memastikan direktori & berkas default cache/state sudah tersedia."""
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        STATE_DIR.mkdir(parents=True, exist_ok=True)
        if not TODOS_FILE.exists():
            TODOS_FILE.write_text("Rapikan naskah & layout|0\nCek PockyRaa XFCE|0\nSeduh kopi|0\n", encoding="utf-8")
        if not QUICK_FILE.exists():
            QUICK_FILE.write_text(
                "Terminal|x-terminal-emulator &\n"
                "Files (Thunar)|thunar &\n"
                "Web Browser|x-www-browser &\n"
                "Text Editor|xed &\n"
                "Task Manager|xfce4-taskmanager &\n"
                "Settings|xfce4-settings-manager &\n",
                encoding="utf-8",
            )
        if not NOTES_FILE.exists():
            NOTES_FILE.write_text("Catatan cepat PockyRaa di Linux Mint XFCE.\n", encoding="utf-8")
        if not SHELF_FILE.exists():
            SHELF_FILE.write_text("", encoding="utf-8")
        if not PREFS_FILE.exists():
            self.save_prefs()

    def set_font(self, key: str):
        global FONT_SCALE
        for k, _, scale in FONT_SIZES:
            if k == key:
                self.font_size, FONT_SCALE = k, scale

    def visible_tabs(self) -> list:
        return [k for k in self.tab_order if k not in self.tab_hidden]

    def ensure_visible_tab(self):
        if self.tab not in self.visible_tabs():
            self.tab = self.visible_tabs()[0]

    def prefs_values(self) -> dict:
        """Preferensi milik island dalam bentuk teks, persis seperti di prefs.txt."""
        return {
            "theme": self.theme,
            "font": self.font_size,
            "position": self.position,
            "autohide": "1" if self.auto_hide_fs else "0",
            "city": str(self.city_idx),
            "water": str(self.water),
            "accessory": self.accessory,
            "slime_cmd": self.slime_cmd,
            "menu_enabled": "1" if self.menu_enabled else "0",
            "dock_enabled": "1" if self.dock_enabled else "0",
            "tab_order": ",".join(self.tab_order),
            "tab_hidden": ",".join(k for k in TAB_KEYS if k in self.tab_hidden),
            "pill_off": ",".join(k for k, _ in PILL_ITEMS if k in self.pill_off),
        }

    def apply_pref(self, k: str, v: str):
        """Menerapkan satu baris preferensi; nilai tidak dikenal diabaikan."""
        if k == "theme" and v in THEMES:
            self.theme = v
        elif k == "font":
            self.set_font(v)
        elif k == "position" and v in POSITIONS:
            self.position = v
        elif k == "autohide":
            self.auto_hide_fs = (v == "1")
        elif k == "city" and v.isdigit() and int(v) < len(CITIES):
            self.city_idx = int(v)
        elif k == "water" and v.isdigit():
            self.water = min(8, int(v))
        elif k == "accessory" and v in ACCESSORIES:
            self.accessory = v
        elif k == "slime_cmd" and v:
            self.slime_cmd = v
        elif k == "menu_enabled":
            self.menu_enabled = (v == "1")
        elif k == "dock_enabled":
            self.dock_enabled = (v == "1")
        elif k == "tab_order":
            known = [x for x in dict.fromkeys(v.split(",")) if x in TAB_KEYS]
            self.tab_order = known + [x for x in TAB_KEYS if x not in known]
        elif k == "tab_hidden":
            self.tab_hidden = {x for x in v.split(",") if x in TAB_KEYS and x != FIXED_TAB}
        elif k == "pill_off":
            self.pill_off = {x for x in v.split(",") if x in dict(PILL_ITEMS)}

    def read_prefs(self) -> dict:
        try:
            text = PREFS_FILE.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return {}
        pairs = (line.split("=", 1) for line in text.splitlines() if "=" in line)
        return {k.strip(): v.strip() for k, v in pairs}

    def prefs_stamp(self) -> int:
        try:
            return PREFS_FILE.stat().st_mtime_ns
        except OSError:
            return 0

    def sync_prefs(self) -> set:
        """Mengambil perubahan dari luar (menu, installer). Perubahan lokal yang belum disimpan menang."""
        self._prefs_mtime = self.prefs_stamp()
        changed = set()
        for k, v in self.read_prefs().items():
            if v == self._prefs_seen.get(k):
                continue
            current = self.prefs_values()
            if k in current and current[k] == self._prefs_seen.get(k):
                self.apply_pref(k, v)
                if self.prefs_values()[k] != current[k]:
                    changed.add(k)
            self._prefs_seen[k] = v
        return changed

    def save_prefs(self):
        """Menyimpan preferensi tanpa menimpa perubahan dari luar atau membuang baris lain."""
        self.sync_prefs()
        data = self.read_prefs()
        data.update(self.prefs_values())
        tmp = PREFS_FILE.with_name("prefs.txt.island.tmp")
        tmp.write_text("".join(f"{k}={v}\n" for k, v in data.items()), encoding="utf-8")
        tmp.replace(PREFS_FILE)
        self._prefs_seen = data
        self._prefs_mtime = self.prefs_stamp()

    def save_location(self):
        """Menyimpan konfigurasi lokasi kustom ke location.txt."""
        if not self.custom_loc:
            if LOC_FILE.exists():
                LOC_FILE.unlink()
            return
        loc = self.custom_loc
        LOC_FILE.write_text(
            f"name={loc.get('name', '')}\n"
            f"kec={loc.get('kec', '')}\n"
            f"kab={loc.get('kab', '')}\n"
            f"lat={loc.get('lat', 0.0)}\n"
            f"lon={loc.get('lon', 0.0)}\n"
            f"tz={loc.get('tz', 7)}\n",
            encoding="utf-8",
        )

    def load_location(self):
        """Memuat konfigurasi lokasi kustom dari location.txt."""
        if not LOC_FILE.exists():
            self.custom_loc = None
            return
        loc = {"name": "", "kec": "-", "kab": "", "lat": 0.0, "lon": 0.0, "tz": 7}
        for line in LOC_FILE.read_text(encoding="utf-8").splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                k, v = k.strip(), v.strip()
                if k in ("name", "kec", "kab"):
                    loc[k] = v
                elif k in ("lat", "lon", "tz"):
                    try:
                        loc[k] = float(v)
                    except ValueError:
                        pass
        self.custom_loc = loc if loc["name"] else None

    def load_todos(self):
        """Memuat daftar tugas dari todos.txt."""
        items = []
        if TODOS_FILE.exists():
            for line in TODOS_FILE.read_text(encoding="utf-8").splitlines():
                if "|" in line:
                    txt, done = line.rsplit("|", 1)
                    if txt.strip():
                        items.append({"text": txt.strip(), "done": done.strip() == "1"})
        return items

    def save_todos(self):
        """Menyimpan daftar tugas ke todos.txt."""
        lines = [f"{item['text']}|{'1' if item['done'] else '0'}\n" for item in self.todos]
        TODOS_FILE.write_text("".join(lines), encoding="utf-8")

    def load_quickcmd(self):
        """Memuat daftar Quick Commands dari quickcmd.txt."""
        cmds = []
        if QUICK_FILE.exists():
            for line in QUICK_FILE.read_text(encoding="utf-8").splitlines():
                if "|" in line:
                    lbl, cmd = line.split("|", 1)
                    if lbl.strip() and cmd.strip():
                        cmds.append({"label": lbl.strip(), "cmd": cmd.strip()})
        return cmds

    def save_notes(self):
        """Menyimpan isi catatan cepat ke notes.txt."""
        NOTES_FILE.write_text(self.notes, encoding="utf-8")

    def load_shelf(self):
        """Memuat daftar path berkas di Rak Berkas dari shelf.txt."""
        if not SHELF_FILE.exists():
            return []
        paths = []
        for line in SHELF_FILE.read_text(encoding="utf-8").splitlines():
            p = line.strip()
            if p and Path(p).exists() and p not in paths:
                paths.append(p)
        return paths

    def save_shelf(self):
        """Menyimpan daftar path berkas Rak Berkas ke shelf.txt."""
        SHELF_FILE.write_text("\n".join(self.shelf) + ("\n" if self.shelf else ""), encoding="utf-8")

    def add_to_shelf(self, paths):
        """Menambahkan berkas baru (maks 12) ke Rak Berkas."""
        added = 0
        for p in paths:
            p_clean = p.strip()
            if p_clean and Path(p_clean).exists() and p_clean not in self.shelf:
                self.shelf.insert(0, p_clean)
                added += 1
        if added:
            self.shelf = self.shelf[:12]
            self.save_shelf()
            self.trigger_poko_react("happy")

    def load_all(self):
        """Memuat preferensi, lokasi, tugas, perintah cepat, catatan, dan rak berkas."""
        self.ensure_files()
        data = self.read_prefs()
        for k, v in data.items():
            self.apply_pref(k, v)
        self._prefs_seen = {**self.prefs_values(), **data}
        self._prefs_mtime = self.prefs_stamp()
        self.ensure_visible_tab()
        self.load_location()
        self.todos = self.load_todos()
        self.quickcmd = self.load_quickcmd()
        self.notes = NOTES_FILE.read_text(encoding="utf-8") if NOTES_FILE.exists() else ""
        self.shelf = self.load_shelf()

    def set_open(self, is_open: bool):
        """Mengubah state jendela antara mode kapsul (idle) dan panel penuh (open)."""
        self.open = bool(is_open)
        if self.open:
            self.ensure_visible_tab()
            self.slime_hover_active = False
            self.slime_prog = 0.0
            self.tgt_w = float(DIM["open_w"])
            self.tgt_h = float(DIM["open_h"])
            self.scroll_y = 0.0
            self.scroll_tgt = 0.0
        else:
            self.popover = None
            self.input_mode = None
            self.input_buf = ""
            self.input_selected = False
            self.tgt_w = float(DIM["idle_w"])
            self.tgt_h = float(DIM["idle_h"])

    def trigger_poko_react(self, mood: str = "happy"):
        """Memicu animasi pantul dan ekspresi singkat pada maskot Poko."""
        self.poko_bounce = 1.0
        self.poko_mood = mood


# ============================================================
# 5. HELPER CAIRO, IKON KECIL & GAMBAR MASKOT POKO
# ============================================================
def set_color(cr: cairo.Context, rgb, alpha: float = 1.0):
    """Mengatur warna sumber Cairo dari tuple RGB dan nilai alpha."""
    cr.set_source_rgba(rgb[0], rgb[1], rgb[2], alpha)


def rounded_rect(cr: cairo.Context, x: float, y: float, w: float, h: float, r: float):
    """Membentuk path persegi panjang dengan sudut membulat di keempat sisi."""
    if w <= 0 or h <= 0:
        return
    r = min(r, w / 2.0, h / 2.0)
    if r < 0.5:
        cr.rectangle(x, y, w, h)
        return
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2.0, 0.0)
    cr.arc(x + w - r, y + h - r, r, 0.0, math.pi / 2.0)
    cr.arc(x + r, y + h - r, r, math.pi / 2.0, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def rounded_rect_bottom(cr: cairo.Context, x: float, y: float, w: float, h: float, r: float):
    """Membentuk path persegi sudut bawah membulat, sisi atas rata (mode notch)."""
    if w <= 0 or h <= 0:
        return
    r = min(r, w / 2.0, h)
    if r < 0.5:
        cr.rectangle(x, y, w, h)
        return
    cr.new_sub_path()
    cr.move_to(x, y)
    cr.line_to(x + w, y)
    cr.line_to(x + w, y + h - r)
    cr.arc(x + w - r, y + h - r, r, 0.0, math.pi / 2.0)
    cr.arc(x + r, y + h - r, r, math.pi / 2.0, math.pi)
    cr.line_to(x, y)
    cr.close_path()


def stroke_notch_border(cr: cairo.Context, x: float, y: float, w: float, h: float, r: float):
    """Menggambar garis tepi mode notch (kiri, bawah, kanan; sisi atas terbuka)."""
    r = min(r, w / 2.0, h)
    cr.new_sub_path()
    cr.move_to(x, y)
    cr.line_to(x, y + h - r)
    cr.arc_negative(x + r, y + h - r, r, math.pi, math.pi / 2.0)
    cr.line_to(x + w - r, y + h)
    cr.arc_negative(x + w - r, y + h - r, r, math.pi / 2.0, 0.0)
    cr.line_to(x + w, y)
    cr.stroke()


def draw_text(cr: cairo.Context, text: str, x: float, y: float, size: float = 12,
              color=(1, 1, 1), alpha: float = 1.0, bold: bool = False,
              italic: bool = False, align: str = "left"):
    """Menggambar teks Cairo dengan dukungan rata kiri/tengah/kanan dan mengembalikan lebarnya."""
    slant = cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL
    weight = cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL
    cr.select_font_face(FONT_FAMILY, slant, weight)
    cr.set_font_size(size * FONT_SCALE)
    ext = cr.text_extents(str(text))
    if align == "center":
        x = x - ext.width / 2.0
    elif align == "right":
        x = x - ext.width
    set_color(cr, color, alpha)
    cr.move_to(x, y)
    cr.show_text(str(text))
    cr.new_path()
    return ext.width


def wrap_text(cr, text: str, width: float, size: float = 11) -> list:
    """Membungkus teks per baris; kata yang terlalu panjang dipotong per huruf."""
    lines = []
    for para in text.split("\n"):
        cur = ""
        for word in para.split():
            trial = f"{cur} {word}" if cur else word
            if text_width(cr, trial, size=size) <= width:
                cur = trial
                continue
            if cur:
                lines.append(cur)
            cur = ""
            for ch in word:
                if cur and text_width(cr, cur + ch, size=size) > width:
                    lines.append(cur)
                    cur = ""
                cur += ch
        lines.append(cur)
    return lines


def text_width(cr: cairo.Context, text: str, size: float = 12, bold: bool = False, italic: bool = False) -> float:
    """Menghitung lebar piksel suatu teks pada ukuran dan gaya font tertentu."""
    slant = cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL
    weight = cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL
    cr.select_font_face(FONT_FAMILY, slant, weight)
    cr.set_font_size(size * FONT_SCALE)
    return cr.text_extents(str(text)).width


def draw_wifi_icon(cr: cairo.Context, cx: float, cy: float, size: float, active: bool, t: dict):
    """Menggambar ikon Wi-Fi vektor simetris dengan titik fokal di bagian bawah."""
    cr.save()
    cr.translate(cx, cy)
    col = t["ac"] if active else t["tx3"]
    alpha = 0.95 if active else 0.45
    set_color(cr, col, alpha)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.set_line_width(max(1.2, size * 0.13))

    fy = size * 0.30
    dot_r = max(1.2, size * 0.085)
    a0 = math.radians(225)
    a1 = math.radians(315)

    for rad in (size * 0.34, size * 0.64):
        cr.new_sub_path()
        cr.arc(0, fy, rad, a0, a1)
        cr.stroke()

    cr.arc(0, fy, dot_r, 0, 2 * math.pi)
    cr.fill()
    cr.restore()


def draw_battery_icon(cr: cairo.Context, x: float, cy: float, w: float, h: float, bat_str: str, t: dict):
    """Menggambar ikon baterai vektor lengkap dengan indikator level pengisian."""
    cr.save()
    y = cy - h / 2.0
    is_ac = (bat_str == "AC")
    try:
        pct = 100 if is_ac else max(0, min(100, int(bat_str)))
    except ValueError:
        pct = 100

    rounded_rect(cr, x, y, w, h, 2.2)
    set_color(cr, t["tx2"], 0.78)
    cr.set_line_width(1.2)
    cr.stroke()

    rounded_rect(cr, x + w + 1.0, cy - h * 0.22, 1.8, h * 0.44, 0.8)
    set_color(cr, t["tx2"], 0.78)
    cr.fill()

    fill_max = max(1.0, w - 3.2)
    fill_w = fill_max * (pct / 100.0)
    fill_col = t["warn"] if (not is_ac and pct <= 20) else t["ac"]
    if fill_w > 0.5:
        rounded_rect(cr, x + 1.6, y + 1.6, fill_w, h - 3.2, 1.0)
        set_color(cr, fill_col, 0.92)
        cr.fill()
    cr.restore()


def draw_macos_menu_icon(cr: cairo.Context, cx: float, cy: float, size: float, color, alpha: float = 1.0):
    """Menggambar ikon menu grid 2x2 bergaya macOS."""
    cr.save()
    cr.translate(cx, cy)
    half = size * 0.44
    box = size * 0.36
    r = box * 0.26
    set_color(cr, color, alpha)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx = -box if sx < 0 else (half - box)
            by = -box if sy < 0 else (half - box)
            offset = (half - box) * 0.5
            rounded_rect(cr, bx + (offset if sx < 0 else -offset), by + (offset if sy < 0 else -offset), box, box, r)
            cr.fill()
    cr.restore()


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


def draw_poko(cr: cairo.Context, state: PockyState, cx: float, cy: float, size: float):
    """Menggambar maskot Poko dengan mata mengikuti kursor, animasi kedip, dan aksesori."""
    t = state.theme_colors()
    s = size / 100.0
    acc = "headset" if (state.sys.media_status == "Playing" and state.accessory == "none") else state.accessory

    music_bob = abs(math.sin(state.anim_t * 5.5)) * 3.0 * s if state.sys.media_status == "Playing" else 0.0
    bounce_offset = -math.sin(state.poko_bounce * math.pi) * 10.0 * s - music_bob
    sway_angle = (
        math.sin(state.anim_t * 2.4) * 0.035
        + math.sin(state.poko_bounce * math.pi * 2.0) * 0.08
        + (math.sin(state.anim_t * 5.5) * 0.05 if state.sys.media_status == "Playing" else 0.0)
    )
    cy = cy + bounce_offset

    cr.save()
    cr.translate(cx, cy)
    cr.rotate(sway_angle)

    look = (0.0, 0.0)
    if state.mouse_in:
        dx, dy = state.mouse_x - cx, state.mouse_y - cy
        dist = math.hypot(dx, dy) + 1e-4
        k = min(dist / (75.0 * s), 1.0) * 3.0 * s
        look = (dx / dist * k, dy / dist * k)
    hour = time.localtime().tm_hour
    if state.poko_mood == "happy" or state.poko_bounce > 0.25:
        mood = "happy"
    elif state.focus_run:
        mood = "focus"
    elif (hour >= 22 or hour < 5) and not state.mouse_in:
        mood = "sleepy"
    else:
        mood = "idle"
    draw_poko_head(cr, 0.0, 0.0, 105.0 * s, state.blink_phase, look, mood)
    by = -20.0 * s  # dahi di antara dua telinga
    cs, ey = 1.0, 9.0 * s

    # Aksesori
    if acc == "kopiah":
        rounded_rect(cr, -22.0 * s, by - 13.0 * s, 44.0 * s, 16.0 * s, 7.0 * s)
        set_color(cr, (0.97, 0.97, 0.95))
        cr.fill()
    elif acc == "headset":
        cr.set_line_width(4.0 * s)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        set_color(cr, t["tx2"])
        cr.arc(0.0, 8.0 * s, 48.0 * s, math.pi * 1.08, math.pi * 1.92)
        cr.stroke()
        for side in (-1.0, 1.0):
            cup_x = -55.0 * s if side < 0 else 43.0 * s
            rounded_rect(cr, cup_x, -8.0 * s, 12.0 * s, 18.0 * s, 4.0 * s)
            set_color(cr, t["ac"])
            cr.fill()
        cr.set_line_width(2.0 * s)
        set_color(cr, t["tx2"])
        cr.move_to(32.0 * s, 8.0 * s)
        cr.line_to(40.0 * s, 18.0 * s)
        cr.stroke()
        cr.arc(40.0 * s, 18.0 * s, 2.5 * s, 0.0, 2.0 * math.pi)
        set_color(cr, t["tx3"])
        cr.fill()
    elif acc == "kacamata":
        cr.set_line_width(2.0 * s)
        set_color(cr, t["warn"])
        for side in (-1.0, 1.0):
            cr.new_sub_path()
            cr.arc(side * 12.0 * s, ey, 11.0 * s, 0.0, 2.0 * math.pi)
        cr.stroke()
        cr.move_to(-1.5 * s, ey)
        cr.line_to(1.5 * s, ey)
        cr.stroke()
    elif acc == "pita":
        px, py = -18.0 * s, by - 2.0 * s
        set_color(cr, t["warn"])
        cr.move_to(px, py)
        cr.line_to(px - 14.0 * s, py - 8.0 * s)
        cr.line_to(px - 14.0 * s, py + 8.0 * s)
        cr.close_path()
        cr.fill()
        cr.move_to(px, py)
        cr.line_to(px + 14.0 * s, py - 8.0 * s)
        cr.line_to(px + 14.0 * s, py + 8.0 * s)
        cr.close_path()
        cr.fill()
        cr.arc(px, py, 4.0 * s, 0.0, 2.0 * math.pi)
        cr.fill()
    elif acc == "kupluk":
        kp_w, kp_h = 52.0 * s, 22.0 * s
        kp_x, kp_y = -kp_w / 2.0, by - 12.0 * s
        cr.save()
        rounded_rect(cr, kp_x, kp_y, kp_w, kp_h, 14.0 * s)
        cr.clip()
        set_color(cr, t["ac"])
        cr.rectangle(kp_x, kp_y, kp_w, kp_h)
        cr.fill()
        cr.restore()
        rounded_rect(cr, kp_x, kp_y + kp_h - 6.0 * s, kp_w, 8.0 * s, 3.0 * s)
        set_color(cr, t["sf2"])
        cr.fill()
        cr.arc(0.0, kp_y - 2.0 * s, 5.0 * s, 0.0, 2.0 * math.pi)
        set_color(cr, t["tx"])
        cr.fill()

    cr.restore()


# ============================================================
# 6. JENDELA DYNAMIC ISLAND GTK 3
# ============================================================
class PockyRaaIsland(Gtk.Window):
    """Jendela utama Dynamic Island PockyRaa berbasis GTK 3 + Cairo."""

    # ----------------------------------------------------------
    # 6A. Inisialisasi & Pengelolaan Geometri Jendela
    # ----------------------------------------------------------
    def __init__(self):
        """Inisialisasi jendela transparan, sinyal GTK, drag-and-drop, dan loop animasi."""
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.state = PockyState()

        self.set_title("PockyRaa")
        self.set_decorated(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_keep_above(True)
        self.stick()
        self.set_app_paintable(True)
        self.set_can_focus(True)
        self.add_events(
            Gdk.EventMask.POINTER_MOTION_MASK
            | Gdk.EventMask.LEAVE_NOTIFY_MASK
            | Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.SCROLL_MASK
            | Gdk.EventMask.KEY_PRESS_MASK
        )

        self.drag_dest_set(Gtk.DestDefaults.ALL, [], Gdk.DragAction.COPY)
        self.drag_dest_add_uri_targets()
        self.drag_dest_add_text_targets()
        self.connect("drag-data-received", self.on_drag_data_received)

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None:
            self.set_visual(visual)

        self.win_w = DIM["pill_max"] + DIM["slime_pad_l"]
        DIM["open_h"] = min(DIM["open_h"], self.get_screen().get_height() - 48)
        self.win_h = DIM["idle_h"] + DIM["edge_gap"] + 16
        self.set_default_size(self.win_w, self.win_h)
        self.resize(self.win_w, self.win_h)
        self._apply_window_position()
        # Saat baru login, xfwm4/compositor/panel bisa belum siap dan ukuran awal
        # tidak terpakai: atur ulang beberapa kali dan setiap layar berubah.
        for delay in (2, 5, 10, 20, 40):
            GLib.timeout_add_seconds(delay, self._settle_window)
        for signal_name in ("size-changed", "monitors-changed", "composited-changed"):
            self.get_screen().connect(signal_name, lambda *_: GLib.timeout_add_seconds(1, self._settle_window))

        self.connect("draw", self.on_draw)
        self.connect("motion-notify-event", self.on_motion)
        self.connect("leave-notify-event", self.on_leave)
        self.connect("button-press-event", self.on_button_press)
        self.connect("scroll-event", self.on_scroll)
        self.connect("key-press-event", self.on_key_press)
        self.connect("realize", self.on_realize)

        self._last_tick = time.monotonic()
        self._last_region = None
        self._last_fs_check = 0.0
        self._hidden_by_fs = False
        self._tick_source_id = GLib.timeout_add(33, self.on_tick)

    def _wake_loop(self):
        """Membangunkan loop animasi ke mode responsif (33ms / ~30 FPS)."""
        if self._tick_source_id:
            GLib.source_remove(self._tick_source_id)
            self._tick_source_id = 0
        self._tick_source_id = GLib.timeout_add(33, self.on_tick)

    def _settle_window(self) -> bool:
        """Paksa jendela ke ukuran dan posisi yang benar (seperti buka lalu tutup panel)."""
        if not self.state.open:
            self.resize(self.win_w, self.win_h + 1)
            GLib.timeout_add(120, self._restore_window)
        return False

    def _restore_window(self) -> bool:
        self.resize(self.win_w, self.win_h)
        self._apply_window_position()
        self._update_input_region(force=True)
        self.queue_draw()
        return False

    def _apply_window_position(self):
        """Memindahkan jendela ke posisi atas/kiri/kanan/notch sesuai preferensi."""
        screen = self.get_screen()
        sw = screen.get_width()
        pos = self.state.position
        if pos == "left":
            self.move(DIM["edge_gap"], 0)
        elif pos == "right":
            self.move(max(0, sw - self.win_w - DIM["edge_gap"]), 0)
        else:
            s = self.state
            settled_idle = not s.open and s.cur_w <= DIM["pill_max"] + 1 and abs(s.cur_h - DIM["idle_h"]) < 1.0
            offset = DIM["slime_pad_l"] // 2 if settled_idle else 0
            self.move(max(0, (sw - self.win_w) // 2 - offset), 0)

    def _sync_window_geometry(self):
        """Menyesuaikan ukuran jendela GTK dengan ukuran animasi kapsul saat ini."""
        s = self.state
        settled_idle = (
            not s.open
            and s.cur_w <= DIM["pill_max"] + 1
            and abs(s.cur_h - DIM["idle_h"]) < 1.0
        )
        if s.position == "notch":
            if settled_idle:
                target_w = DIM["pill_max"] + DIM["slime_pad_l"]
                target_h = DIM["idle_h"] + 4
            else:
                target_w = DIM["open_w"]
                target_h = DIM["open_h"] + 4
        else:
            if settled_idle:
                target_w = DIM["pill_max"] + DIM["slime_pad_l"]
                target_h = DIM["idle_h"] + DIM["edge_gap"] + 16
            else:
                target_w = DIM["open_w"]
                target_h = DIM["open_h"] + DIM["edge_gap"] + 20

        if (target_w, target_h) != (self.win_w, self.win_h):
            self.win_w = target_w
            self.win_h = target_h
            self.resize(self.win_w, self.win_h)
            self._apply_window_position()
            self._update_input_region(force=True)
        elif tuple(self.get_size()) != (self.win_w, self.win_h):
            # ukuran nyata beda dari yang diminta: minta lagi, paling sering sekali sedetik
            now = time.monotonic()
            if now - getattr(self, "_resize_at", 0.0) > 1.0:
                self._resize_at = now
                self._restore_window()

    def _check_fullscreen_autohide(self):
        """Menyembunyikan pulau otomatis ketika jendela lain sedang fullscreen."""
        if not self.state.auto_hide_fs or self.state.open:
            if self._hidden_by_fs:
                self._hidden_by_fs = False
                self.set_opacity(1.0)
            return
        screen = self.get_screen()
        active_win = screen.get_active_window()
        is_fs = False
        if active_win is not None and active_win != self.get_window():
            try:
                st = active_win.get_state()
                is_fs = bool(st & Gdk.WindowState.FULLSCREEN)
            except Exception:
                is_fs = False
        if is_fs and not self._hidden_by_fs:
            self._hidden_by_fs = True
            self.set_opacity(0.0)
            self._update_input_region(force=True)
        elif not is_fs and self._hidden_by_fs:
            self._hidden_by_fs = False
            self.set_opacity(1.0)
            self._update_input_region(force=True)

    def _card_rect(self):
        """Menghitung koordinat (x, y, w, h) kartu utama di dalam jendela GTK."""
        card_w = self.state.cur_w
        card_h = self.state.cur_h
        pos = self.state.position
        settled_idle = not self.state.open and self.win_w == DIM["pill_max"] + DIM["slime_pad_l"]
        if settled_idle:
            free = DIM["pill_max"] - card_w
            card_x = DIM["slime_pad_l"] + (0.0 if pos == "left" else free if pos == "right" else free / 2.0)
        elif pos == "left":
            card_x = 0.0
        elif pos == "right":
            card_x = float(self.win_w - card_w)
        else:
            card_x = (self.win_w - card_w) / 2.0
        card_y = 0.0 if pos == "notch" else float(DIM["edge_gap"])
        return card_x, card_y, card_w, card_h

    def _update_input_region(self, force: bool = False):
        """Membatasi area klik/input X11 agar area transparan bisa diklik tembus."""
        gdk_win = self.get_window()
        if gdk_win is None:
            return
        if self._hidden_by_fs:
            region = cairo.Region(cairo.RectangleInt(0, 0, 1, 1))
            gdk_win.input_shape_combine_region(region, 0, 0)
            self._last_region = (0, 0, 1, 1)
            return

        cx, cy, cw, ch = self._card_rect()
        if self.state.open:
            rect = (0, 0, self.win_w, self.win_h)
        elif self.state.menu_enabled and self.state.slime_prog > 0.08:
            ext_x = max(0, int(math.floor(cx - 56)))
            rect = (
                ext_x,
                max(0, int(math.floor(cy))),
                max(1, int(math.ceil(cx + cw - ext_x))),
                max(1, int(math.ceil(ch))),
            )
        else:
            rect = (
                max(0, int(math.floor(cx))),
                max(0, int(math.floor(cy))),
                max(1, int(math.ceil(cw))),
                max(1, int(math.ceil(ch))),
            )

        if not force and rect == self._last_region:
            return
        self._last_region = rect
        region = cairo.Region(cairo.RectangleInt(*rect))
        gdk_win.input_shape_combine_region(region, 0, 0)

    def _add_hitbox(self, x: float, y: float, w: float, h: float, cb, hb_id: str,
                    layer: str = "scroll", right_cb=None):
        """Mendaftarkan area klik interaktif (hitbox) pada layer tertentu."""
        if layer == "scroll":
            x += getattr(self, "_hb_dx", 0.0)
        self.state.hitboxes.append({
            "x": x,
            "y": y,
            "w": w,
            "h": h,
            "cb": cb,
            "right_cb": right_cb,
            "id": hb_id,
            "layer": layer,
        })

    def _hit_test(self, px: float, py: float, layer: str):
        """Mencari hitbox teratas yang mencakup koordinat (px, py) pada layer."""
        for hb in reversed(self.state.hitboxes):
            if hb["layer"] != layer:
                continue
            if hb["x"] <= px <= hb["x"] + hb["w"] and hb["y"] <= py <= hb["y"] + hb["h"]:
                return hb
        return None

    # ----------------------------------------------------------
    # 6B. Integrasi Modul Ekosistem (Smart Toggle) & Dialog
    # ----------------------------------------------------------
    def set_module_enabled(self, module_key: str, enabled: bool):
        """Smart toggle untuk mengaktifkan/menonaktifkan modul Menu atau Dock."""
        s = self.state
        spec = MODULE_SPECS[module_key]
        if not enabled:
            setattr(s, f"{module_key}_enabled", False)
            if module_key == "menu":
                s.slime_hover_active = False
                s.slime_prog = 0.0
            elif module_key == "dock":
                spawn_detached("pkill -f 'pockyraa[_-]dock\\.py' 2>/dev/null || true")
            s.save_prefs()
            return

        mod_path = resolve_module_path(module_key)
        if mod_path is None:
            setattr(s, f"{module_key}_enabled", False)
            s.save_prefs()
            s.module_notice = {
                "key": module_key,
                "title": f"{spec['label']} belum terdeteksi",
                "msg": (
                    "materialnya belum ada nih, Boss. unduh/install dulu gih! "
                    "dan pastiin file nya ada di direktori yang benar ya!"
                ),
                "guide": resolve_module_guide(module_key),
                "until": time.monotonic() + 18.0,
            }
            s.trigger_poko_react("idle")
            self._wake_loop()
            return

        setattr(s, f"{module_key}_enabled", True)
        s.module_notice = None
        s.save_prefs()
        s.trigger_poko_react("happy")
        if module_key == "dock":
            spawn_detached(f"{shlex.quote(sys.executable)} {shlex.quote(str(mod_path))} &")

    def _open_slime_cmd_editor(self):
        """Membuka dialog GTK ringan untuk mengubah perintah klik kiri tombol slime."""
        s = self.state
        dlg = Gtk.Dialog(
            title="Edit Perintah Tombol Menu",
            transient_for=self,
            flags=Gtk.DialogFlags.MODAL | Gtk.DialogFlags.DESTROY_WITH_PARENT,
        )
        dlg.add_buttons(
            Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
            Gtk.STOCK_SAVE, Gtk.ResponseType.OK,
        )
        dlg.set_default_size(400, 120)
        box = dlg.get_content_area()
        box.set_spacing(8)
        box.set_margin_start(14)
        box.set_margin_end(14)
        box.set_margin_top(12)
        box.set_margin_bottom(8)

        lbl = Gtk.Label(label="Perintah shell saat tombol ikon menu diklik kiri:")
        lbl.set_xalign(0.0)
        entry = Gtk.Entry()
        entry.set_text(s.slime_cmd)
        entry.set_activates_default(True)
        dlg.set_default_response(Gtk.ResponseType.OK)

        box.pack_start(lbl, False, False, 0)
        box.pack_start(entry, False, False, 0)
        dlg.show_all()

        resp = dlg.run()
        if resp == Gtk.ResponseType.OK:
            new_cmd = entry.get_text().strip()
            if new_cmd:
                s.slime_cmd = new_cmd
                s.save_prefs()
                s.trigger_poko_react("happy")
        dlg.destroy()
        self._wake_loop()

    def _copy_to_clipboard(self, text: str):
        """Menyalin teks ke clipboard sistem."""
        cb = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        cb.set_text(text, -1)
        cb.store()

    def _paste_from_clipboard(self, primary: bool = False):
        """Menempelkan teks dari clipboard (atau primary selection) ke buffer input."""
        s = self.state
        cb = Gtk.Clipboard.get(Gdk.SELECTION_PRIMARY if primary else Gdk.SELECTION_CLIPBOARD)
        txt = cb.get_text() or ""
        if txt:
            s.input_buf += txt.replace("\n", " " if s.input_mode != "notes" else "\n")

    def _start_location_wizard(self):
        """Memulai wizard 6 langkah untuk mengubah lokasi jadwal sholat."""
        s = self.state
        cur = s.active_location()
        s._draft_loc = {
            "name": cur.get("name", ""),
            "kec": cur.get("kec", "-"),
            "kab": cur.get("kab", ""),
            "lat": cur.get("lat", -6.20),
            "lon": cur.get("lon", 106.85),
            "tz": cur.get("tz", 7),
        }
        s.input_mode = "loc_name"
        s.input_buf = s._draft_loc["name"]
        s.input_selected = True
        self.grab_focus()

    INPUT_TITLES = {
        "notes": "Catatan cepat", "todo_add": "Tugas baru", "wifi_pass": "Kata sandi Wi-Fi",
        "app_search": "Cari aplikasi", "loc_name": "Lokasi 1/6: kota atau tempat",
        "loc_kec": "Lokasi 2/6: kecamatan (atau -)", "loc_kab": "Lokasi 3/6: kabupaten atau kota",
        "loc_lat": "Lokasi 4/6: latitude", "loc_lon": "Lokasi 5/6: longitude",
        "loc_tz": "Lokasi 6/6: zona waktu (mis. 7)",
    }

    def _sync_editor(self):
        """Membuka, mengganti, atau menutup jendela input sesuai `input_mode`."""
        mode = self.state.input_mode
        if mode == getattr(self, "_editor_mode", None):
            return
        old = getattr(self, "_editor", None)
        self._editor, self._editor_mode = None, mode
        if old is not None:
            old.destroy()
        if mode is not None:
            self._editor = self._build_editor(mode)

    def _build_editor(self, mode: str):
        s = self.state
        t = s.theme_colors()
        hexc = lambda c: "#%02x%02x%02x" % tuple(int(v * 255) for v in c[:3])
        css = Gtk.CssProvider()
        css.load_from_data((
            f".raa-edit {{ background: {hexc(t['bg'])}; border: 1px solid {hexc(t['sf2'])}; }}"
            f".raa-edit label {{ color: {hexc(t['tx2'])}; font-weight: bold; }}"
            f".raa-edit entry, .raa-edit textview text {{ background: {hexc(t['sf'])}; color: {hexc(t['tx'])}; caret-color: {hexc(t['ac'])}; }}"
            f".raa-edit entry {{ border: 1px solid {hexc(t['sf2'])}; border-radius: 10px; padding: 8px 10px; }}"
            f".raa-edit entry:focus {{ border-color: {hexc(t['ac'])}; }}"
            f".raa-edit button {{ background: {hexc(t['sf2'])}; color: {hexc(t['tx'])}; border: none; border-radius: 10px; padding: 6px 16px; }}"
            f".raa-edit button.save {{ background: {hexc(t['ac'])}; color: {hexc(t['onac'])}; }}"
        ).encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        win = Gtk.Window(title="PockyRaa")
        win.set_decorated(False)
        win.set_keep_above(True)
        win.set_skip_taskbar_hint(True)
        win.set_transient_for(self)
        win.set_default_size(380, -1)
        win.get_style_context().add_class("raa-edit")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_border_width(14)
        win.add(box)
        box.pack_start(Gtk.Label(label=self.INPUT_TITLES.get(mode, "Input"), xalign=0), False, False, 0)

        if mode == "notes":
            view = Gtk.TextView()
            view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
            view.set_left_margin(10)
            view.set_right_margin(10)
            view.set_top_margin(8)
            buf = view.get_buffer()
            buf.set_text(s.input_buf)
            read = lambda: buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False)
            scroll = Gtk.ScrolledWindow()
            scroll.set_size_request(-1, 110)
            scroll.add(view)
            box.pack_start(scroll, True, True, 0)
            field = view
        else:
            field = Gtk.Entry()
            field.set_text(s.input_buf)
            field.set_visibility(mode != "wifi_pass")
            read = field.get_text

            def live(_entry):
                s.input_buf = field.get_text()
                self.queue_draw()
            field.connect("changed", live)
            box.pack_start(field, False, False, 0)

        def save(*_):
            s.input_buf = read()
            self._commit_input()
            self.queue_draw()
            self._wake_loop()

        def cancel(*_):
            s.input_mode, s.input_buf = None, ""
            self._wake_loop()
            return True

        def key(_w, ev):
            if ev.keyval == Gdk.KEY_Escape:
                return cancel()
            enter = ev.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter)
            if enter and (mode != "notes" or ev.state & Gdk.ModifierType.CONTROL_MASK):
                save()
                return True
            return False

        row = Gtk.Box(spacing=8)
        ok = Gtk.Button(label="Simpan (Ctrl+Enter)" if mode == "notes" else "OK")
        ok.get_style_context().add_class("save")
        ok.connect("clicked", save)
        no = Gtk.Button(label="Batal")
        no.connect("clicked", cancel)
        row.pack_end(ok, False, False, 0)
        row.pack_end(no, False, False, 0)
        box.pack_start(row, False, False, 0)
        win.connect("key-press-event", key)
        win.connect("delete-event", cancel)

        px, py = self.get_position()
        win.move(px + max(0, (self.win_w - 380) // 2), py + int(s.cur_h) + DIM["edge_gap"] + 8)
        win.show_all()
        win.present()
        field.grab_focus()
        return win

    def _commit_input(self):
        """Menyimpan atau memproses isi buffer sesuai `input_mode` saat Enter ditekan."""
        s = self.state
        mode = s.input_mode
        buf = s.input_buf.strip()

        if mode == "notes":
            s.notes = s.input_buf
            s.save_notes()
            s.input_mode = None
            s.input_buf = ""
            s.trigger_poko_react("happy")
        elif mode == "todo_add":
            if buf:
                s.todos.append({"text": buf, "done": False})
                s.save_todos()
                s.trigger_poko_react("happy")
            s.input_mode = None
            s.input_buf = ""
        elif mode == "wifi_pass":
            ssid = s.wifi_target_ssid
            password = s.input_buf
            s.input_mode = None
            s.input_buf = ""
            s.sys.connect_wifi_async(ssid, password, self.queue_draw)
        elif mode == "app_search":
            ql = buf.lower()
            if s.all_apps:
                if ql:
                    filtered = [a for a in s.all_apps if ql in a["name"].lower() or ql in a["cat"].lower()]
                else:
                    filtered = s.all_apps
                if filtered:
                    spawn_detached(filtered[0]["exec"])
                    s.set_open(False)
        elif mode and mode.startswith("loc_"):
            d = s._draft_loc or {}
            if mode == "loc_name":
                if not buf:
                    return
                d["name"] = buf
                s.input_mode = "loc_kec"
                s.input_buf = d.get("kec", "-") if d.get("kec", "-") != "-" else ""
            elif mode == "loc_kec":
                d["kec"] = buf or "-"
                s.input_mode = "loc_kab"
                s.input_buf = d.get("kab", "")
            elif mode == "loc_kab":
                d["kab"] = buf
                s.input_mode = "loc_lat"
                s.input_buf = str(d.get("lat", -6.20))
            elif mode == "loc_lat":
                try:
                    d["lat"] = float(buf)
                except ValueError:
                    return
                s.input_mode = "loc_lon"
                s.input_buf = str(d.get("lon", 106.85))
            elif mode == "loc_lon":
                try:
                    d["lon"] = float(buf)
                except ValueError:
                    return
                s.input_mode = "loc_tz"
                s.input_buf = str(d.get("tz", 7))
            elif mode == "loc_tz":
                try:
                    d["tz"] = float(buf)
                except ValueError:
                    return
                s.custom_loc = d
                s.save_location()
                s.input_mode = None
                s.input_buf = ""
                s._draft_loc = None
                s.trigger_poko_react("happy")
            s.input_selected = True
            return

        s.input_selected = False

    # ----------------------------------------------------------
    # 6C. Loop Animasi & Render Komponen UI
    # ----------------------------------------------------------
    def on_tick(self):
        """Loop timer utama untuk animasi, hitung mundur fokus, dan kedip Poko."""
        now_m = time.monotonic()
        dt = min(0.5, max(0.01, now_m - self._last_tick))
        self._last_tick = now_m
        s = self.state
        s.anim_t += dt
        self._sync_editor()
        if now_m - getattr(self, "_last_prefs_check", 0.0) > 1.5:
            self._last_prefs_check = now_m
            if s.prefs_stamp() != s._prefs_mtime:
                changed = s.sync_prefs()
                if "position" in changed:
                    self._apply_window_position()
                if changed:
                    self._act_at = -9.0
                    s.ensure_visible_tab()
        if not s.open:
            act = self._activity()
            s.tgt_w = float(DIM["pill_max"] if act else DIM["idle_w"])
        if s.open:
            s.tgt_h = self._panel_h()

        if now_m - self._last_fs_check > 1.0:
            self._last_fs_check = now_m
            self._check_fullscreen_autohide()

        # Kedaluwarsa toast notifikasi modul
        if s.module_notice and now_m >= s.module_notice["until"]:
            s.module_notice = None

        if s.focus_run:
            now_epoch = time.time()
            if now_epoch >= s.focus_until:
                s.focus_mode = "break" if s.focus_mode == "focus" else "focus"
                s.focus_tot = 1500 if s.focus_mode == "focus" else 300
                s.focus_left = s.focus_tot
                s.focus_run = False
                s.trigger_poko_react("happy")
            else:
                s.focus_left = max(0, int(round(s.focus_until - now_epoch)))

        if s.blink_timer <= 0.0:
            s.blink_timer = random.uniform(2.4, 5.2)
            s.blink_phase = 0.0
        else:
            s.blink_timer -= dt
            if s.blink_timer < 0.16:
                s.blink_phase = 1.0 - max(0.0, s.blink_timer / 0.16)
            else:
                s.blink_phase = 0.0

        if s.poko_bounce > 0.0:
            s.poko_bounce = max(0.0, s.poko_bounce - dt * 2.2)
            if s.poko_bounce == 0.0:
                s.poko_mood = "idle"

        slime_tgt = 1.0 if (not s.open and s.menu_enabled and s.slime_hover_active) else 0.0
        lerp_sl = 1.0 - math.exp(-16.0 * dt)
        s.slime_prog += (slime_tgt - s.slime_prog) * lerp_sl
        if abs(slime_tgt - s.slime_prog) < 0.005:
            s.slime_prog = slime_tgt

        # Morph pegas: kecepatan dipertahankan saat target berubah di tengah jalan
        for cur, tgt, vel in (("cur_w", "tgt_w", "vel_w"), ("cur_h", "tgt_h", "vel_h")):
            x, v, goal = getattr(s, cur), getattr(s, vel, 0.0), getattr(s, tgt)
            left = min(dt, 0.1)
            while left > 0:
                h = min(left, 1.0 / 120.0)
                v += (320.0 * (goal - x) - 28.0 * v) * h
                x += v * h
                left -= h
            if abs(goal - x) < 0.5 and abs(v) < 8.0:
                x, v = goal, 0.0
            setattr(s, cur, x)
            setattr(s, vel, v)

        lerp_sc = 1.0 - math.exp(-18.0 * dt)
        s.scroll_y += (s.scroll_tgt - s.scroll_y) * lerp_sc

        self._sync_window_geometry()
        self._update_input_region()
        self.queue_draw()

        moving = (
            s.poko_bounce > 0.0
            or s.blink_phase > 0.0
            or abs(s.tgt_w - s.cur_w) > 0.5
            or abs(s.tgt_h - s.cur_h) > 0.5
            or getattr(s, "vel_w", 0.0) != 0.0
            or getattr(s, "vel_h", 0.0) != 0.0
            or abs(slime_tgt - s.slime_prog) > 0.005
            or s.slime_prog > 0.01
            or s.module_notice is not None
            or (s.open and getattr(self, "_ui_moving", False))
        )
        # 30 fps hanya saat bergerak; visualizer 15 fps; panel diam 8 fps
        next_ms = 33 if moving else 66 if s.sys.media_status == "Playing" else 125 if s.open else 500
        self._tick_source_id = GLib.timeout_add(next_ms, self.on_tick)
        return False

    def _section_header(self, cr: cairo.Context, y: float, w: float, title: str,
                        right_label: str = None, right_cb=None, hb_id: str = ""):
        """Menggambar header tiap bagian beserta tombol aksi opsional di kanan."""
        t = self.state.theme_colors()
        draw_text(cr, title, 18, y + 20, size=11, bold=True, color=t["ac"])

        if right_label and right_cb:
            rw = text_width(cr, right_label, size=10, bold=True) + 20
            bx = w - 18 - rw
            by = y + 8
            bh = 24
            is_hov = (self.state.hover_id == hb_id)
            rounded_rect(cr, bx, by, rw, bh, 12)
            set_color(cr, t["ac"] if is_hov else t["sf2"])
            cr.fill()
            draw_text(
                cr, right_label, bx + rw / 2.0, by + 16,
                size=10, bold=True, color=t["onac"] if is_hov else t["tx"], align="center"
            )
            self._add_hitbox(bx, by, rw, bh, right_cb, hb_id, layer="scroll")

    def _draw_slime_menu_arm(self, cr: cairo.Context, cx: float, cy: float, ch: float):
        """Menggambar tangan slime + tombol menu bulat (aktif hanya jika menu_enabled)."""
        s = self.state
        if not s.menu_enabled or s.slime_prog <= 0.01:
            return
        t = s.theme_colors()
        p = s.slime_prog
        mid_y = cy + ch / 2.0
        btn_r = 16.0
        reach = 30.0 * p
        btn_cx = cx - reach
        btn_cy = mid_y
        is_hov = (s.hover_id == "idle:slime_btn")

        cr.save()
        neck_top = mid_y - (13.0 - 6.0 * p)
        neck_bot = mid_y + (13.0 - 6.0 * p)
        cr.move_to(cx + 8, neck_top)
        cr.curve_to(cx - reach * 0.35, mid_y - 4.5,
                    btn_cx + btn_r * 0.4, btn_cy - btn_r * 0.95,
                    btn_cx, btn_cy - btn_r * p)
        cr.line_to(btn_cx, btn_cy + btn_r * p)
        cr.curve_to(btn_cx + btn_r * 0.4, btn_cy + btn_r * 0.95,
                    cx - reach * 0.35, mid_y + 4.5,
                    cx + 8, neck_bot)
        cr.close_path()
        set_color(cr, t["bg"], 0.97)
        cr.fill()

        if p > 0.05:
            cr.arc(btn_cx, btn_cy, btn_r * p, 0, 2 * math.pi)
            set_color(cr, t["ac"] if is_hov else t["sf2"], 0.98)
            cr.fill()

        if p > 0.35:
            icon_alpha = min(1.0, (p - 0.35) / 0.65)
            draw_macos_menu_icon(
                cr, btn_cx, btn_cy, 15.0 * p,
                t["onac"] if is_hov else t["tx"], icon_alpha
            )
        cr.restore()

        if p > 0.45:
            self._add_hitbox(
                btn_cx - btn_r - 2, btn_cy - btn_r - 2,
                (btn_r + 2) * 2, (btn_r + 2) * 2,
                lambda: (spawn_detached(s.slime_cmd), s.trigger_poko_react("happy")),
                "idle:slime_btn",
                layer="fixed",
                right_cb=self._open_slime_cmd_editor,
            )

    def _battery_state(self) -> str:
        for path in Path("/sys/class/power_supply").glob("BAT*/status"):
            try:
                return path.read_text().strip()
            except OSError:
                pass
        return ""

    def _activity(self):
        """Aktivitas yang tampil di pil: (tab tujuan, teks, warna, progres 0..1 atau None)."""
        s = self.state
        now = time.monotonic()
        if now - getattr(self, "_act_at", -9.0) < 0.5:
            return self._act
        self._act_at = now

        status = self._battery_state()
        if status == "Charging" and getattr(self, "_bat_status", status) != "Charging":
            self._charge_until = now + 4.0
        self._bat_status = status
        level = int(s.sys.bat) if str(s.sys.bat).isdigit() else None
        name, mins, _ = s.next_prayer()
        off = s.pill_off

        if "battery" not in off and level is not None and level <= 15 and status == "Discharging":
            act = ("home", f"Baterai lemah {level}%", "warn", None)
        elif "charger" not in off and now < getattr(self, "_charge_until", 0.0):
            act = ("home", "Mengisi daya" + (f" {level}%" if level is not None else ""), "ac", None)
        elif "prayer" not in off and 0 <= mins <= 15:
            act = ("day", f"{name} dalam {int(mins)} menit" if mins >= 1 else f"Waktu {name}", "warn", None)
        elif "focus" not in off and s.focus_run:
            left = max(0, s.focus_left)
            label = "Fokus" if s.focus_mode == "focus" else "Rehat"
            act = ("focus", f"{label} {left // 60:02d}:{left % 60:02d}", "ac", left / max(1, s.focus_tot))
        elif "media" not in off and s.sys.media_status == "Playing":
            parts = [s.sys.media_title, s.sys.media_artist]
            if s.sys.media_artist == "Tanpa kontrol pemutar":
                parts.pop()
            act = ("home", " · ".join(p for p in parts if p), "tx", None)
        else:
            act = None
        self._act = act
        return act

    def _draw_activity(self, cr: cairo.Context, cx: float, cy: float, cw: float, ch: float, act):
        s = self.state
        t = s.theme_colors()
        tab, text, color, progress = act
        mid_y = cy + ch / 2.0
        left, right = cx + 46, cx + cw - 62
        room = max(1.0, right - left)
        over = text_width(cr, text, size=11, bold=True) - room
        shift = 0.0
        if over > 0:  # teks panjang bergeser bolak-balik, berhenti sebentar di tiap ujung
            phase = (s.anim_t * 24.0) % (2 * over + 60)
            shift = min(over, max(0.0, phase - 15)) if phase < over + 30 else max(0.0, 2 * over + 45 - phase)
        cr.save()
        cr.rectangle(left, cy, room, ch)
        cr.clip()
        draw_text(cr, text, left - shift, mid_y + 4, size=11, bold=True, color=t[color])
        cr.restore()
        if "media" not in s.pill_off and s.sys.media_status == "Playing":
            for b in range(3):
                bh = 4.0 + abs(math.sin(s.anim_t * 7.0 + b * 1.4)) * 9.0
                rounded_rect(cr, cx + cw - 58 + b * 4.0, mid_y - bh / 2.0, 2.4, bh, 1.2)
                set_color(cr, t["ac"])
                cr.fill()
        draw_text(cr, datetime.now().strftime("%H:%M"), cx + cw - 14, mid_y + 4, size=10,
                  color=t["tx2"], align="right")
        if progress is not None:  # garis sisa waktu
            rounded_rect(cr, left, cy + ch - 5, max(2.0, room * min(1.0, progress)), 2, 1)
            set_color(cr, t["ac"])
            cr.fill()

    def _draw_idle(self, cr: cairo.Context, cx: float, cy: float, cw: float, ch: float):
        """Menggambar tampilan kapsul mini (mode idle) beserta Poko, jam, tanggal, Wi-Fi, dan baterai."""
        s = self.state
        t = s.theme_colors()
        s.sys.refresh(is_open=False)
        now = datetime.now()
        mid_y = cy + ch / 2.0

        draw_poko(cr, s, cx + 24, mid_y + 1.0, 25)
        self._add_hitbox(
            cx + 6, cy + 2, 36, ch - 4,
            lambda: (s.trigger_poko_react("happy"), s.set_open(True)),
            "idle:poko", layer="fixed"
        )
        act = self._activity()
        if act:
            self._draw_activity(cr, cx, cy, cw, ch, act)
            self._add_hitbox(cx + 44, cy, cw - 44, ch,
                             lambda: (setattr(s, "tab", act[0]), s.set_open(True)),
                             "idle:activity", layer="fixed")
            return

        draw_text(cr, now.strftime("%H:%M"), cx + cw / 2.0, mid_y + 5, size=12, bold=True,
                  color=t["tx"], align="center")

        if "media" not in s.pill_off and s.sys.media_status == "Playing":
            for b in range(3):
                bh = 4.0 + abs(math.sin(s.anim_t * 7.0 + b * 1.4)) * 9.0
                rounded_rect(cr, cx + cw - 76 + b * 4.0, mid_y - bh / 2.0, 2.4, bh, 1.2)
                set_color(cr, t["ac"])
                cr.fill()
        draw_wifi_icon(cr, cx + cw - 50, mid_y, 11.0, s.sys.wifi, t)
        draw_battery_icon(cr, cx + cw - 29, mid_y, 15.0, 8.0, s.sys.bat, t)

        self._add_hitbox(cx, cy, cw, ch, lambda: s.set_open(True), "idle:open", layer="fixed")

    def _draw_actionbar(self, cr: cairo.Context, y: float, w: float):
        """Menggambar bar kontrol cepat (volume, Wi-Fi, Bluetooth, Launcher Apps)."""
        s = self.state
        t = s.theme_colors()
        s.sys.refresh(is_open=True)

        sl_x, sl_y, sl_w, sl_h = 18, y + 14, 168, 22
        rounded_rect(cr, sl_x, sl_y, sl_w, sl_h, 11)
        set_color(cr, t["sf"])
        cr.fill()

        frac = max(0.0, min(1.0, s.sys.vol / 100.0))
        if frac > 0.0:
            rounded_rect(cr, sl_x + 2, sl_y + 2, (sl_w - 4) * frac, sl_h - 4, 9)
            set_color(cr, t["tx3"] if s.sys.vol_mute else t["ac"])
            cr.fill()

        v_label = f"{'Mute' if s.sys.vol_mute else 'Vol'} {s.sys.vol}%"
        draw_text(cr, v_label, sl_x + sl_w / 2.0, sl_y + 15, size=10, bold=True, color=t["tx"], align="center")
        self._add_hitbox(sl_x, sl_y, sl_w, sl_h, s.sys.toggle_mute, "vol:mute")

        bp_w = 24
        for idx, (lbl, delta) in enumerate((("-", -5), ("+", 5))):
            bx = sl_x + sl_w + 5 + idx * (bp_w + 4)
            rounded_rect(cr, bx, sl_y, bp_w, sl_h, 8)
            set_color(cr, t["sf2"])
            cr.fill()
            draw_text(cr, lbl, bx + bp_w / 2.0, sl_y + 15, size=13, bold=True, color=t["tx"], align="center")
            self._add_hitbox(bx, sl_y, bp_w, sl_h, lambda d=delta: s.sys.set_volume(s.sys.vol + d), f"vol:{lbl}")

        def open_wifi_modal():
            if s.popover == "wifi":
                s.popover = None
            else:
                s.popover = "wifi"
                if s.sys.wifi:
                    s.sys.scan_wifi_async(self.queue_draw)

        def open_launcher_modal():
            if s.popover == "launcher":
                s.popover = None
                s.input_mode = None
            else:
                s.popover = "launcher"
                if not s.all_apps:
                    s.all_apps = scan_desktop_apps()
                s.input_mode = "app_search"
                s.input_buf = ""
                s.input_selected = False
                self.grab_focus()

        wifi_lbl = (s.sys.wifi_ssid[:9] + "…") if (s.sys.wifi and len(s.sys.wifi_ssid) > 9) else (s.sys.wifi_ssid or "Wi-Fi")
        btn_w, btn_h, gap = 74, 34, 7
        toggles = [
            (wifi_lbl, s.sys.wifi or s.popover == "wifi", "tg:wifi", open_wifi_modal),
            ("BT", s.sys.bt, "tg:bt", s.sys.toggle_bt),
            ("Apps", s.popover == "launcher", "tg:menu", open_launcher_modal),
        ]
        start_x = w - 18 - (len(toggles) * btn_w + (len(toggles) - 1) * gap)
        for i, (lbl, active, hid, cb) in enumerate(toggles):
            bx = start_x + i * (btn_w + gap)
            by = y + 8
            is_hov = (s.hover_id == hid)
            rounded_rect(cr, bx, by, btn_w, btn_h, 11)
            set_color(cr, t["ac"] if active else (t["sf"] if is_hov else t["sf2"]))
            cr.fill()
            draw_text(
                cr, lbl, bx + btn_w / 2.0, by + 21,
                size=10, bold=True, color=t["onac"] if active else t["tx"], align="center"
            )
            self._add_hitbox(bx, by, btn_w, btn_h, cb, hid)

    def _draw_greeting(self, cr: cairo.Context, y: float, w: float):
        """Menggambar kartu sapaan, jam besar, tanggal Masehi/Hijriyah, dan Poko interaktif."""
        s = self.state
        t = s.theme_colors()
        now = datetime.now()
        hh = now.hour
        greet = (
            "Selamat pagi" if hh < 11 else
            "Selamat siang" if hh < 15 else
            "Selamat sore" if hh < 18 else
            "Selamat malam"
        )

        bx, by, bw, bh = 18, y + 10, 104, 112
        rounded_rect(cr, bx, by, bw, bh, 20)
        set_color(cr, t["sf"])
        cr.fill()
        rounded_rect(cr, bx, by, bw, bh, 20)
        set_color(cr, t["ln"], 0.7)
        cr.set_line_width(1.0)
        cr.stroke()

        draw_poko(cr, s, bx + bw / 2.0, by + bh / 2.0 + 4, 70)
        draw_text(cr, ACC_LABEL[s.accessory], bx + bw / 2.0, by + bh - 8, size=9, bold=True, color=t["tx3"], align="center")

        def cycle_acc():
            idx = ACCESSORIES.index(s.accessory) if s.accessory in ACCESSORIES else 0
            s.accessory = ACCESSORIES[(idx + 1) % len(ACCESSORIES)]
            s.trigger_poko_react("happy")
            s.save_prefs()

        self._add_hitbox(bx, by, bw, bh, cycle_acc, "poko:cycle")

        tx = bx + bw + 18
        draw_text(cr, f"{greet}, Boss!", tx, y + 38, size=18, bold=True, color=t["tx"])
        clk_main = now.strftime("%H:%M")
        sec_txt = now.strftime(":%S")
        cw = draw_text(cr, clk_main, tx, y + 78, size=30, bold=True, color=t["tx"])
        draw_text(cr, sec_txt, tx + cw + 6, y + 78, size=16, bold=True, color=t["ac"])
        draw_text(cr, f"Klik Poko ganti gaya · {ACC_LABEL[s.accessory]}", tx, y + 104, size=10, color=t["tx3"])

        wd_idx = (now.weekday() + 1) % 7
        date_str = f"{WEEKDAY_ID[wd_idx]}, {now.day} {MONTH_ID[now.month - 1]}"
        dw = text_width(cr, date_str, size=11, bold=True) + 20
        dx = w - 18 - dw
        dy = y + 14
        rounded_rect(cr, dx, dy, dw, 24, 12)
        set_color(cr, t["sf2"])
        cr.fill()
        draw_text(cr, date_str, dx + dw / 2.0, dy + 16, size=10, bold=True, color=t["tx"], align="center")

        h_str = hijri_str(now)
        hw = text_width(cr, h_str, size=10, bold=True) + 20
        hx = w - 18 - hw
        hy = dy + 30
        rounded_rect(cr, hx, hy, hw, 22, 11)
        set_color(cr, t["sf"])
        cr.fill()
        draw_text(cr, h_str, hx + hw / 2.0, hy + 15, size=10, bold=True, color=t["tx2"], align="center")

    def _draw_media_and_shelf(self, cr: cairo.Context, y: float, w: float):
        """Menggambar kartu kontrol Media Player dan Rak Berkas (drag & drop)."""
        s = self.state
        t = s.theme_colors()
        gap = 10
        col_w = (w - 28 - gap) / 2.0

        mx, my, mh = 14, y + 6, 98
        rounded_rect(cr, mx, my, col_w, mh, 14)
        set_color(cr, t["sf"])
        cr.fill()
        draw_text(cr, "Media Player", mx + 12, my + 20, size=10, bold=True, color=t["ac"])
        if s.sys.media_status != "Stopped" and s.sys.media_title:
            ttl = s.sys.media_title[:26] + ("…" if len(s.sys.media_title) > 26 else "")
            art = (s.sys.media_artist or "Pemutar Aktif")[:28]
            draw_text(cr, ttl, mx + 12, my + 40, size=11, bold=True, color=t["tx"])
            draw_text(cr, art, mx + 12, my + 56, size=9, color=t["tx3"])
        else:
            draw_text(cr, "Tidak ada media diputar", mx + 12, my + 44, size=10, italic=True, color=t["tx3"])

        btn_y = my + 66
        bw = (col_w - 24 - 12) / 3.0
        for idx, (lbl, cmd) in enumerate((
            ("Prev", "Previous"),
            ("Jeda" if s.sys.media_status == "Playing" else "Play", "PlayPause"),
            ("Next", "Next"),
        )):
            bx = mx + 12 + idx * (bw + 6)
            rounded_rect(cr, bx, btn_y, bw, 22, 7)
            set_color(cr, t["ac"] if idx == 1 and s.sys.media_status == "Playing" else t["sf2"])
            cr.fill()
            draw_text(
                cr, lbl, bx + bw / 2.0, btn_y + 15, size=9, bold=True,
                color=t["onac"] if (idx == 1 and s.sys.media_status == "Playing") else t["tx"], align="center"
            )
            self._add_hitbox(
                bx, btn_y, bw, 22,
                lambda c=cmd: (s.sys.media_command(c), GLib.timeout_add(300, lambda: (s.sys.refresh_media(), False)[1])),
                f"media:{idx}"
            )

        sx = mx + col_w + gap
        rounded_rect(cr, sx, my, col_w, mh, 14)
        set_color(cr, t["sf"])
        cr.fill()
        draw_text(cr, f"Rak Berkas ({len(s.shelf)})", sx + 12, my + 20, size=10, bold=True, color=t["ac"])
        if s.shelf:
            clr_w = 46
            rounded_rect(cr, sx + col_w - clr_w - 10, my + 7, clr_w, 18, 9)
            set_color(cr, t["sf2"])
            cr.fill()
            draw_text(cr, "Bersih", sx + col_w - clr_w / 2.0 - 10, my + 19, size=8, bold=True, color=t["tx2"], align="center")
            self._add_hitbox(sx + col_w - clr_w - 10, my + 7, clr_w, 18, lambda: (s.shelf.clear(), s.save_shelf()), "shelf:clear")

        if not s.shelf:
            draw_text(cr, "Tarik berkas dari Thunar", sx + 12, my + 46, size=10, italic=True, color=t["tx3"])
            draw_text(cr, "ke kapsul atau kotak ini", sx + 12, my + 62, size=9, color=t["tx3"])
        else:
            for idx, fp in enumerate(s.shelf[:3]):
                fy = my + 34 + idx * 20
                fname = Path(fp).name
                short_n = fname[:24] + ("…" if len(fname) > 24 else "")
                draw_text(cr, f"• {short_n}", sx + 12, fy + 10, size=9, bold=True, color=t["tx"])
                self._add_hitbox(sx + 10, fy - 2, col_w - 42, 18, lambda p=fp: spawn_detached(f"xdg-open {shlex.quote(p)}"), f"shelf:open:{idx}")
                draw_text(cr, "cp", sx + col_w - 22, fy + 10, size=8, bold=True, color=t["ac"], align="center")
                self._add_hitbox(sx + col_w - 32, fy - 2, 22, 18, lambda p=fp: self._copy_to_clipboard(p), f"shelf:cp:{idx}")

    def _draw_calendar(self, cr: cairo.Context, y: float, w: float):
        """Menggambar kalender bulanan interaktif dengan navigasi bulan sebelumnya/berikutnya."""
        s = self.state
        t = s.theme_colors()
        now = datetime.now()

        self._section_header(cr, y, w, "Kalender", "Bulan ini", lambda: setattr(s, "cal_offset", 0), "cal:reset")

        nm = now.month + s.cal_offset
        ny = now.year
        while nm > 12:
            nm -= 12
            ny += 1
        while nm < 1:
            nm += 12
            ny -= 1

        draw_text(cr, f"{MONTH_ID[nm - 1]} {ny}", w / 2.0, y + 48, size=12, bold=True, color=t["tx"], align="center")
        draw_text(cr, "<", 28, y + 48, size=14, bold=True, color=t["tx2"], align="center")
        self._add_hitbox(18, y + 34, 24, 22, lambda: setattr(s, "cal_offset", s.cal_offset - 1), "cal:prev")
        draw_text(cr, ">", w - 28, y + 48, size=14, bold=True, color=t["tx2"], align="center")
        self._add_hitbox(w - 42, y + 34, 24, 22, lambda: setattr(s, "cal_offset", s.cal_offset + 1), "cal:next")

        grid_x = 18
        grid_w = w - 36
        cell_w = grid_w / 7.0
        grid_y = y + 68
        cell_h = 21.0

        for i, dname in enumerate(WEEKDAY_SHORT):
            draw_text(cr, dname, grid_x + (i + 0.5) * cell_w, grid_y, size=9, bold=True, color=t["tx3"], align="center")

        first_wd_sun0 = (date(ny, nm, 1).weekday() + 1) % 7
        dim = days_in_month(ny, nm)
        for d in range(1, dim + 1):
            idx = d + first_wd_sun0 - 1
            col = idx % 7
            row = idx // 7 + 1
            cx = grid_x + (col + 0.5) * cell_w
            cy = grid_y + row * cell_h
            is_today = (s.cal_offset == 0 and d == now.day and nm == now.month and ny == now.year)
            if is_today:
                cr.arc(cx, cy - 4, 10.5, 0.0, 2.0 * math.pi)
                set_color(cr, t["ac"])
                cr.fill()
            draw_text(
                cr, str(d), cx, cy,
                size=11, bold=is_today, color=t["onac"] if is_today else t["tx"], align="center"
            )

    def _draw_prayer(self, cr: cairo.Context, y: float, w: float):
        """Menggambar jadwal sholat harian beserta hitung mundur waktu berikutnya."""
        s = self.state
        t = s.theme_colors()
        p_name, p_mins, times = s.next_prayer()
        loc = s.active_location()

        self._section_header(cr, y, w, "Jadwal Sholat", "Ubah lokasi", self._start_location_wizard, "loc:edit")

        loc_parts = [loc.get("name", "")]
        if loc.get("kec") and loc["kec"] not in ("", "-"):
            loc_parts.append(loc["kec"])
        loc_line = " · ".join(x for x in loc_parts if x)
        if loc.get("kab"):
            loc_line = f"{loc_line}, {loc['kab']}" if loc_line else loc["kab"]

        draw_text(cr, f"{p_name} dalam {countdown_str(p_mins)}", 18, y + 54, size=13, bold=True, color=t["tx"])
        draw_text(cr, loc_line, 18, y + 73, size=10, color=t["tx3"])
        draw_text(cr, f"TZ {loc.get('tz', 7):+g}", w - 18, y + 73, size=9, color=t["tx3"], align="right")

        grid_y = y + 88
        cell_w = (w - 36) / 6.0
        for i, p in enumerate(times):
            cx = 18 + i * cell_w
            is_next = (p["name"] == p_name)
            rounded_rect(cr, cx + 2, grid_y, cell_w - 4, 54, 10)
            set_color(cr, t["ac"] if is_next else t["sf"])
            cr.fill()
            fg = t["onac"] if is_next else t["tx"]
            sub_fg = t["onac"] if is_next else t["tx3"]
            draw_text(cr, p["name"], cx + cell_w / 2.0, grid_y + 18, size=9, bold=True, color=sub_fg, align="center")
            draw_text(cr, fmt_hm(p["t"]), cx + cell_w / 2.0, grid_y + 38, size=11, bold=True, color=fg, align="center")

    def _draw_quickcmd(self, cr: cairo.Context, y: float, w: float):
        """Menggambar grid tombol Quick Commands dari quickcmd.txt."""
        s = self.state
        t = s.theme_colors()
        self._section_header(cr, y, w, "Quick Commands", "Muat ulang", lambda: setattr(s, "quickcmd", s.load_quickcmd()), "qc:reload")

        cmds = s.quickcmd
        if not cmds:
            draw_text(cr, f"Tambahkan perintah di {QUICK_FILE}", 18, y + 54, size=10, color=t["tx3"])
            return

        cols, gap = 3, 8
        btn_w = (w - 36 - gap * (cols - 1)) / cols
        btn_h = 34
        for idx, item in enumerate(cmds):
            c = idx % cols
            r = idx // cols
            bx = 18 + c * (btn_w + gap)
            by = y + 38 + r * (btn_h + gap)
            hid = f"qc:{idx}"
            is_hov = (s.hover_id == hid)
            rounded_rect(cr, bx, by, btn_w, btn_h, 10)
            set_color(cr, t["sf"] if is_hov else t["sf2"])
            cr.fill()
            if is_hov:
                rounded_rect(cr, bx, by, btn_w, btn_h, 10)
                set_color(cr, t["ac"])
                cr.set_line_width(1.3)
                cr.stroke()
            draw_text(cr, item["label"], bx + btn_w / 2.0, by + btn_h / 2.0 + 4, size=10, bold=True, color=t["tx"], align="center")
            cmd_str = item["cmd"]
            self._add_hitbox(bx, by, btn_w, btn_h, lambda cstr=cmd_str: spawn_detached(cstr), hid)

    def _draw_focus(self, cr: cairo.Context, y: float, w: float):
        """Menggambar timer fokus Pomodoro dengan cincin progres dan tombol kontrol."""
        s = self.state
        t = s.theme_colors()
        self._section_header(cr, y, w, "Fokus")

        ring_sz = 104
        rcx = 18 + ring_sz / 2.0
        rcy = y + 42 + ring_sz / 2.0
        rr = ring_sz / 2.0 - 8

        cr.set_line_width(7.0)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        set_color(cr, t["sf2"])
        cr.arc(rcx, rcy, rr, 0.0, 2.0 * math.pi)
        cr.stroke()

        frac = max(0.0, min(1.0, 1.0 - (s.focus_left / max(1, s.focus_tot))))
        if frac > 0.0:
            set_color(cr, t["ac"])
            cr.arc(rcx, rcy, rr, -math.pi / 2.0, -math.pi / 2.0 + 2.0 * math.pi * frac)
            cr.stroke()

        m_left = max(0, s.focus_left // 60)
        s_left = max(0, s.focus_left % 60)
        draw_text(cr, f"{m_left:02d}:{s_left:02d}", rcx, rcy + 6, size=17, bold=True, color=t["tx"], align="center")

        info_x = 18 + ring_sz + 14
        draw_text(cr, "Sesi Fokus" if s.focus_mode == "focus" else "Waktu Rehat", info_x, y + 72, size=12, bold=True, color=t["tx"])
        draw_text(cr, "Berjalan" if s.focus_run else "Siap", info_x, y + 90, size=10, color=t["ac"] if s.focus_run else t["tx3"])

        btn_y, btn_h, gap = y + 160, 32, 8
        btn_w = (w - 36 - 2 * gap) / 3.0

        def toggle_focus():
            if s.focus_run:
                s.focus_run = False
            else:
                s.focus_until = time.time() + s.focus_left
                s.focus_run = True
                s.trigger_poko_react("focus")

        def reset_focus():
            s.focus_run = False
            s.focus_left = s.focus_tot

        def switch_mode():
            s.focus_mode = "break" if s.focus_mode == "focus" else "focus"
            s.focus_tot = 1500 if s.focus_mode == "focus" else 300
            s.focus_left = s.focus_tot
            s.focus_run = False

        btns = [
            ("Jeda" if s.focus_run else "Mulai", True, toggle_focus),
            ("Reset", False, reset_focus),
            ("Rehat" if s.focus_mode == "focus" else "Fokus", False, switch_mode),
        ]
        for idx, (lbl, primary, fn) in enumerate(btns):
            bx = 18 + idx * (btn_w + gap)
            rounded_rect(cr, bx, btn_y, btn_w, btn_h, 10)
            set_color(cr, t["ac"] if primary else t["sf2"])
            cr.fill()
            draw_text(cr, lbl, bx + btn_w / 2.0, btn_y + 20, size=10, bold=True, color=t["onac"] if primary else t["tx"], align="center")
            self._add_hitbox(bx, btn_y, btn_w, btn_h, fn, f"focus:{idx}")

    def _draw_water(self, cr: cairo.Context, y: float, w: float):
        """Menggambar pelacak air minum harian (target 8 gelas)."""
        s = self.state
        t = s.theme_colors()
        self._section_header(cr, y, w, "Air Minum")
        draw_text(cr, f"{s.water} / 8 gelas", w - 18, y + 20, size=10, bold=True, color=t["tx2"], align="right")

        gap = 5
        gw = (w - 36 - 7 * gap) / 8.0
        gh = 38
        gy = y + 38
        for i in range(8):
            gx = 18 + i * (gw + gap)
            filled = i < s.water
            rounded_rect(cr, gx, gy, gw, gh, 7)
            set_color(cr, t["ac"] if filled else t["sf2"])
            cr.fill()
            draw_text(cr, str(i + 1), gx + gw / 2.0, gy + 23, size=10, bold=True, color=t["onac"] if filled else t["tx3"], align="center")

            def set_glass(idx=i):
                s.water = idx if idx < s.water else idx + 1
                if s.water == 8:
                    s.trigger_poko_react("happy")
                s.save_prefs()

            self._add_hitbox(gx, gy, gw, gh, set_glass, f"water:{i}")

    def _draw_todos(self, cr: cairo.Context, y: float, w: float):
        """Menggambar daftar tugas (to-do list) dengan centang, tambah, dan hapus."""
        s = self.state
        t = s.theme_colors()

        def start_add_todo():
            s.input_mode = "todo_add"
            s.input_buf = ""
            s.input_selected = False
            self.grab_focus()

        self._section_header(cr, y, w, "Tugas", "+ Tugas", start_add_todo, "todo:add")

        if not s.todos:
            draw_text(cr, "Belum ada tugas. Klik + Tugas", 18, y + 54, size=10, color=t["tx3"])
            return

        for idx, item in enumerate(s.todos):
            ty = y + 36 + idx * 34
            hid = f"todo:{idx}"
            is_hov = (s.hover_id == hid)
            if is_hov:
                rounded_rect(cr, 16, ty + 2, w - 32, 28, 8)
                set_color(cr, t["sf"])
                cr.fill()

            cbx, cby = 20, ty + 7
            rounded_rect(cr, cbx, cby, 17, 17, 5)
            set_color(cr, t["ac"] if item["done"] else t["sf2"])
            cr.fill()
            if item["done"]:
                draw_text(cr, "v", cbx + 8.5, cby + 13, size=11, bold=True, color=t["onac"], align="center")

            def toggle_item(i=idx):
                s.todos[i]["done"] = not s.todos[i]["done"]
                s.save_todos()

            self._add_hitbox(18, ty + 2, w - 56, 28, toggle_item, hid)
            draw_text(cr, item["text"], cbx + 25, cby + 13, size=11, color=t["tx3"] if item["done"] else t["tx"])

            del_x = w - 38
            draw_text(cr, "x", del_x + 8, cby + 13, size=12, bold=True, color=t["tx3"], align="center")

            def del_item(i=idx):
                s.todos.pop(i)
                s.save_todos()

            self._add_hitbox(del_x, ty + 2, 20, 28, del_item, f"todo:del:{idx}")

    def _draw_notes(self, cr: cairo.Context, y: float, w: float):
        """Menggambar kotak Catatan Cepat yang dapat diedit dan disalin."""
        s = self.state
        t = s.theme_colors()

        def edit_notes():
            s.input_mode = "notes"
            s.input_buf = s.notes.strip()
            s.input_selected = False
            self.grab_focus()

        self._section_header(cr, y, w, "Catatan Cepat", "Ubah", edit_notes, "notes:edit")

        bx, by, bw, bh = 18, y + 38, w - 36, self._notes_box_h()
        rounded_rect(cr, bx, by, bw, bh, 12)
        set_color(cr, t["sf"])
        cr.fill()
        self._add_hitbox(bx, by, bw, bh, edit_notes, "notes:box")

        lines = self._notes_lines()
        if not lines:
            draw_text(cr, "(kosong, klik untuk menulis)", bx + 12, by + 22, size=10, italic=True, color=t["tx3"])
            return
        shown = lines[:10]
        if len(lines) > 10:
            shown[-1] += " …"
        for i, ln in enumerate(shown):
            draw_text(cr, ln, bx + 12, by + 22 + i * 18, size=11, color=t["tx"])

        cp_w = 50
        rounded_rect(cr, bx + bw - cp_w - 8, by + bh - 24, cp_w, 18, 9)
        set_color(cr, t["sf2"])
        cr.fill()
        draw_text(cr, "Salin", bx + bw - cp_w / 2.0 - 8, by + bh - 12, size=8, bold=True, color=t["tx2"], align="center")
        self._add_hitbox(bx + bw - cp_w - 8, by + bh - 24, cp_w, 18, lambda: self._copy_to_clipboard(s.notes), "notes:copy")

    def _draw_mini_graph(self, cr: cairo.Context, x: float, y: float, w: float, h: float,
                         data, color, max_val: float = None):
        """Menggambar grafik garis mini (sparkline) untuk kartu monitor sistem."""
        t = self.state.theme_colors()
        rounded_rect(cr, x, y, w, h, 8)
        set_color(cr, t["sf2"])
        cr.fill()
        if len(data) < 2:
            return
        top = max_val if max_val is not None else max(max(data), 10.0)
        step = w / (len(data) - 1)
        set_color(cr, color)
        cr.set_line_width(1.6)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        for i, val in enumerate(data):
            px = x + i * step
            py = y + h - max(0.0, min(1.0, val / top)) * (h - 6) - 3
            if i == 0:
                cr.move_to(px, py)
            else:
                cr.line_to(px, py)
        cr.stroke()

    def _draw_system(self, cr: cairo.Context, y: float, w: float):
        """Menggambar 3 kartu monitor sistem (CPU, RAM, NET) dan status baterai."""
        s = self.state
        t = s.theme_colors()
        s.sys.refresh(is_open=True)
        self._section_header(cr, y, w, "Sistem")

        gap = 8
        cw = (w - 36 - 2 * gap) / 3.0
        cards = [
            ("CPU", f"{s.sys.cpu_cur:.0f}%", s.sys.cpu_hist, t["ac"], 100.0),
            ("RAM", f"{s.sys.ram_cur:.0f}%", s.sys.ram_hist, t["warn"], 100.0),
            ("NET", f"{s.sys.net_cur:.0f} KB/s", s.sys.net_hist, t["tx2"], None),
        ]
        for i, (lbl, val, hist, col, mx) in enumerate(cards):
            cx = 18 + i * (cw + gap)
            rounded_rect(cr, cx, y + 38, cw, 82, 12)
            set_color(cr, t["sf"])
            cr.fill()
            draw_text(cr, lbl, cx + 10, y + 56, size=9, bold=True, color=t["tx3"])
            draw_text(cr, val, cx + 10, y + 73, size=12, bold=True, color=t["tx"])
            self._draw_mini_graph(cr, cx + 10, y + 81, cw - 20, 28, hist, col, mx)

        draw_text(cr, f"Baterai: {s.sys.bat}%", 18, y + 134, size=10, color=t["tx3"])

    # ----------------------------------------------------------
    # Komponen UI: animasi, kartu, sakelar
    # ----------------------------------------------------------
    def _ease(self, key: str, target: float, speed: float = 18.0) -> float:
        """Nilai yang mendekati target secara halus; langsung pas bila lama tidak digambar."""
        now = time.monotonic()
        store = self.__dict__.setdefault("_anim", {})
        value, last = store.get(key, (target, now))
        if now - last > 0.3:
            value = target
        else:
            value += (target - value) * (1.0 - math.exp(-speed * min(0.05, now - last)))
        if abs(target - value) < (0.5 if abs(target) > 2 else 0.005):
            value = target
        else:
            self._ui_moving = True
        store[key] = (value, now)
        return value

    def _press_scale(self, hid: str) -> float:
        pid, at = getattr(self, "_press", ("", 0.0))
        if pid == hid and time.monotonic() - at < 0.14:
            self._ui_moving = True
            return 0.92
        return 1.0

    def _card(self, cr, x, y, w, h, title: str):
        t = self.state.theme_colors()
        rounded_rect(cr, x, y, w, h, 14)
        set_color(cr, t["sf"])
        cr.fill()
        draw_text(cr, title, x + 12, y + 20, size=11, bold=True, color=t["ac"])

    def _hover_fill(self, cr, x, y, w, h, hid: str, r: float = 8):
        a = self._ease("hov:" + hid, 1.0 if self.state.hover_id == hid else 0.0)
        if a > 0.01:
            rounded_rect(cr, x, y, w, h, r)
            set_color(cr, self.state.theme_colors()["sf2"], a)
            cr.fill()

    def _switch(self, cr, x, y, on: bool, hid: str, enabled: bool = True):
        """Sakelar 32x18; knob meluncur dan warna berpindah halus."""
        t = self.state.theme_colors()
        p = self._ease("sw:" + hid, 1.0 if on else 0.0)
        k = self._press_scale(hid)
        alpha = 1.0 if enabled else 0.4
        cr.save()
        cr.translate(x + 16, y + 9)
        cr.scale(k, k)
        rounded_rect(cr, -16, -9, 32, 18, 9)
        set_color(cr, [a + (b - a) * p for a, b in zip(t["sf2"], t["ac"])], alpha)
        cr.fill()
        cr.new_sub_path()
        cr.arc(-7 + 14 * p, 0, 7, 0.0, 2.0 * math.pi)
        set_color(cr, t["onac"] if p > 0.5 else t["tx2"], alpha)
        cr.fill()
        cr.restore()

    def _toggle_row(self, cr, x, y, w, label: str, status: str, on: bool, hid: str, cb, extra: int = 0):
        """Baris kartu: label, status miring, sakelar. extra = ruang tombol urut di kiri sakelar."""
        t = self.state.theme_colors()
        self._hover_fill(cr, x + 4, y + 1, w - 8, 30, hid)
        lw = draw_text(cr, label, x + 12, y + 20, size=11, bold=True, color=t["tx"] if on else t["tx3"])
        draw_text(cr, status, x + 18 + lw, y + 20, size=9, italic=True, color=t["tx3"])
        self._switch(cr, x + w - 42, y + 7, on, hid, enabled=cb is not None)
        if cb is not None:  # seluruh baris bisa diklik, kecuali area tombol urut
            self._add_hitbox(x + 4, y + 1, w - 8 - (38 + extra if extra else 0), 30, cb, hid)
            if extra:
                self._add_hitbox(x + w - 46, y + 1, 42, 30, cb, hid)

    def _arrow(self, cr, x, y, direction: int, hid: str, cb):
        t = self.state.theme_colors()
        if cb is not None:
            self._hover_fill(cr, x, y, 22, 24, hid, 6)
            self._add_hitbox(x, y, 22, 24, cb, hid)
        k = self._press_scale(hid)
        mx, my = x + 11, y + 12
        cr.set_line_width(1.6)
        cr.move_to(mx - 4 * k, my - 2 * k * direction)
        cr.line_to(mx, my + 2 * k * direction)
        cr.line_to(mx + 4 * k, my - 2 * k * direction)
        set_color(cr, t["tx2"], 1.0 if cb else 0.25)
        cr.stroke()

    def _draw_style_card(self, cr: cairo.Context, y: float, w: float):
        """Tema (bulatan warna) dan posisi pulau (pilihan bersegmen)."""
        s = self.state
        t = s.theme_colors()
        x, cw = 14.0, w - 28.0
        self._card(cr, x, y + 4, cw, 160, "Tampilan")

        themes = (("poko", "PoKo"), ("mint", "Mint"), ("shadow", "Shadow"),
                  ("gosh", "Gosh"), ("pastel", "Pastel"), ("neon", "Neon"))
        item = (cw - 16) / len(themes)
        for i, (key, label) in enumerate(themes):
            hid, ix = f"theme:{key}", x + 8 + i * item
            self._hover_fill(cr, ix + 3, y + 30, item - 6, 50, hid, 10)
            mx, my = ix + item / 2.0, y + 48
            k = self._press_scale(hid)
            ring = self._ease("ring:" + key, 1.0 if s.theme == key else 0.0)
            cr.new_sub_path()
            cr.arc(mx, my, 9 * k, 0.0, 2.0 * math.pi)
            set_color(cr, THEMES[key]["ac"])
            cr.fill()
            if ring > 0.01:
                cr.new_sub_path()
                cr.arc(mx, my, 10 + 3 * ring, 0.0, 2.0 * math.pi)
                cr.set_line_width(1.6)
                set_color(cr, t["tx"], ring)
                cr.stroke()
            draw_text(cr, label, mx, y + 74, size=9, bold=s.theme == key,
                      color=t["tx"] if s.theme == key else t["tx2"], align="center")

            def pick_theme(k=key):
                s.theme = k
                s.trigger_poko_react("happy")
                s.save_prefs()

            self._add_hitbox(ix, y + 30, item, 50, pick_theme, hid)

        sx, sy, sw = x + 8, y + 88, cw - 16
        seg = sw / len(POSITIONS)
        rounded_rect(cr, sx, sy, sw, 30, 10)
        set_color(cr, t["bg"])
        cr.fill()
        thumb = self._ease("seg:pos", POSITIONS.index(s.position) * seg)
        rounded_rect(cr, sx + thumb + 3, sy + 3, seg - 6, 24, 8)
        set_color(cr, t["ac"])
        cr.fill()
        for i, key in enumerate(POSITIONS):
            draw_text(cr, POS_LABEL[key], sx + i * seg + seg / 2.0, sy + 19, size=10, bold=True,
                      color=t["onac"] if s.position == key else t["tx2"], align="center")

            def set_pos(pk=key):
                s.position = pk
                self._apply_window_position()
                s.save_prefs()

            self._add_hitbox(sx + i * seg, sy, seg, 30, set_pos, f"pos:{key}")

        fy, fseg = y + 124, sw / len(FONT_SIZES)
        rounded_rect(cr, sx, fy, sw, 30, 10)
        set_color(cr, t["bg"])
        cr.fill()
        index = [k for k, _, _ in FONT_SIZES].index(s.font_size)
        rounded_rect(cr, sx + self._ease("seg:font", index * fseg) + 3, fy + 3, fseg - 6, 24, 8)
        set_color(cr, t["ac"])
        cr.fill()
        for i, (key, label, _) in enumerate(FONT_SIZES):
            draw_text(cr, label, sx + i * fseg + fseg / 2.0, fy + 19, size=10, bold=True,
                      color=t["onac"] if s.font_size == key else t["tx2"], align="center")

            def set_size(k=key):
                s.set_font(k)
                self._act_at = -9.0
                s.save_prefs()

            self._add_hitbox(sx + i * fseg, fy, fseg, 30, set_size, f"font:{key}")

    def _move_tab(self, key: str, step: int):
        order = self.state.tab_order
        i = order.index(key)
        j = i + step
        if 0 <= j < len(order):
            order[i], order[j] = order[j], order[i]
            self.state.save_prefs()

    def _toggle_tab(self, key: str):
        if key != FIXED_TAB:
            self.state.tab_hidden ^= {key}
            self.state.save_prefs()

    def _toggle_pill(self, key: str):
        self.state.pill_off ^= {key}
        self._act_at = -9.0
        self.state.save_prefs()

    def _draw_custom_cards(self, cr: cairo.Context, y: float, w: float):
        """Dua kartu sejajar: Tab Island dan Aktivitas Pil."""
        s = self.state
        cw = (w - 28.0 - 8.0) / 2.0
        h = 30 + len(TAB_KEYS) * 32 + 8
        left, right = 14.0, 22.0 + cw
        self._card(cr, left, y + 4, cw, h, "Tab Island")
        self._card(cr, right, y + 4, cw, h, "Aktivitas Pil")

        labels = {key: label for key, label, _ in self.TABS}
        last = len(s.tab_order) - 1
        for i, key in enumerate(s.tab_order):
            ry = self._ease("row:" + key, i * 32.0) + y + 34
            shown = key not in s.tab_hidden
            fixed = key == FIXED_TAB
            status = "selalu" if fixed else "tampil" if shown else "sembunyi"
            self._toggle_row(cr, left, ry, cw, labels[key], status, shown, f"tabvis:{key}",
                             None if fixed else (lambda k=key: self._toggle_tab(k)), extra=50)
            self._arrow(cr, left + cw - 94, ry + 4, -1, f"tabup:{key}",
                        (lambda k=key: self._move_tab(k, -1)) if i > 0 else None)
            self._arrow(cr, left + cw - 70, ry + 4, 1, f"tabdn:{key}",
                        (lambda k=key: self._move_tab(k, 1)) if i < last else None)

        for i, (key, label) in enumerate(PILL_ITEMS):
            on = key not in s.pill_off
            self._toggle_row(cr, right, y + 34 + i * 32, cw, label, "tampil" if on else "sembunyi",
                             on, f"pill:{key}", lambda k=key: self._toggle_pill(k))

    def _draw_module_card(self, cr: cairo.Context, y: float, w: float):
        s = self.state
        x, cw = 14.0, w - 28.0
        rows = (
            ("Menu", s.menu_enabled, "mod:menu",
             lambda en=s.menu_enabled: self.set_module_enabled("menu", not en)),
            ("Dock", s.dock_enabled, "mod:dock",
             lambda en=s.dock_enabled: self.set_module_enabled("dock", not en)),
            ("Auto-sembunyi", s.auto_hide_fs, "pos:autohide",
             lambda: (setattr(s, "auto_hide_fs", not s.auto_hide_fs), s.save_prefs())),
        )
        self._card(cr, x, y + 4, cw, 72, "Modul dan Perilaku")
        col = cw / len(rows)
        for i, (label, on, hid, cb) in enumerate(rows):
            self._toggle_row(cr, x + i * col, y + 36, col, label, "aktif" if on else "mati", on, hid, cb)

    TABS = (
        ("home", "Beranda", ("actionbar", "greeting", "mediashelf")),
        ("day", "Jadwal", ("calendar", "prayer")),
        ("focus", "Fokus", ("focus", "water")),
        ("notes", "Catatan", ("todos", "notes")),
        ("tools", "Alat", ("quickcmd", "system")),
        ("look", "Gaya", ("style", "cards", "modules")),
    )
    TAB_H = 46

    def _set_tab(self, key: str):
        s = self.state
        s.tab, s.scroll_y, s.scroll_tgt, s.popover = key, 0.0, 0.0, None
        self._wake_loop()

    def _tabs(self) -> list:
        """Tab yang tampil, sesuai urutan pilihan pengguna."""
        by_key = {entry[0]: entry for entry in self.TABS}
        return [by_key[k] for k in self.state.visible_tabs()]

    def _step_tab(self, step: int):
        keys = self.state.visible_tabs()
        i = keys.index(self.state.tab) if self.state.tab in keys else 0
        self._set_tab(keys[(i + step) % len(keys)])

    def _panel_h(self) -> float:
        """Tinggi panel mengikuti isi tab aktif, dibatasi DIM["open_h"]."""
        s = self.state
        if s.popover or s.module_notice is not None:
            return float(min(500, DIM["open_h"]))
        body = sum(h for _, h, _ in self._sections())
        return float(min(DIM["open_h"], 2 * DIM["pad"] + self.TAB_H + body + 8))

    def _draw_tabs(self, cr: cairo.Context, cx: float, cy: float, cw: float):
        s = self.state
        t = s.theme_colors()
        x, y, h, close = cx + 14, cy + 12, 32, 32
        w = cw - 28 - close - 8
        rounded_rect(cr, x, y, w, h, h / 2.0)
        set_color(cr, t["sf"])
        cr.fill()
        tabs = self._tabs()
        item = w / len(tabs)
        keys = [k for k, _, _ in tabs]
        if s.tab in keys:
            ax = self._ease("tabpill", keys.index(s.tab) * item, 16.0)
            rounded_rect(cr, x + ax + 3, y + 3, item - 6, h - 6, (h - 6) / 2.0)
            set_color(cr, t["ac"])
            cr.fill()
        for i, (key, label, _) in enumerate(tabs):
            ix, active, hb = x + i * item, s.tab == key, f"tab:{key}"
            if not active:
                self._hover_fill(cr, ix + 3, y + 3, item - 6, h - 6, hb, (h - 6) / 2.0)
            draw_text(cr, label, ix + item / 2.0, y + 21, size=10, bold=True,
                      color=t["onac"] if active else t["tx2"], align="center")
            self._add_hitbox(ix, y, item, h, lambda k=key: self._set_tab(k), hb, layer="fixed")
        bx = cx + cw - 14 - close
        hov = s.hover_id == "close"
        rounded_rect(cr, bx, y, close, close, close / 2.0)
        set_color(cr, t["ac"] if hov else t["sf"])
        cr.fill()
        set_color(cr, t["onac"] if hov else t["tx2"])
        cr.set_line_width(1.6)
        for dx in (-1, 1):
            cr.move_to(bx + close / 2.0 - 4.5 * dx, y + close / 2.0 - 4.5)
            cr.line_to(bx + close / 2.0 + 4.5 * dx, y + close / 2.0 + 4.5)
            cr.stroke()
        self._add_hitbox(bx, y, close, close, lambda: s.set_open(False), "close", layer="fixed")

    def _notes_lines(self) -> list:
        raw = self.state.notes.strip()
        key = (raw, DIM["open_w"])
        if getattr(self, "_notes_cache", (None, None))[0] != key:
            cr = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
            width = DIM["open_w"] - 2 * DIM["pad"] - 60
            self._notes_cache = (key, wrap_text(cr, raw, width) if raw else [])
        return self._notes_cache[1]

    def _notes_box_h(self) -> int:
        return max(86, 22 + 18 * min(10, len(self._notes_lines())) + 28)

    def _sections(self):
        """Daftar terurut seluruh bagian UI beserta tinggi masing-masing (piksel)."""
        every = [
            ("actionbar", 52, self._draw_actionbar),
            ("greeting", 130, self._draw_greeting),
            ("mediashelf", 110, self._draw_media_and_shelf),
            ("calendar", 206, self._draw_calendar),
            ("prayer", 160, self._draw_prayer),
            ("quickcmd", 40 + max(1, (len(self.state.quickcmd) + 2) // 3) * 42, self._draw_quickcmd),
            ("focus", 202, self._draw_focus),
            ("water", 90, self._draw_water),
            ("todos", 42 + max(1, len(self.state.todos)) * 34, self._draw_todos),
            ("notes", 50 + self._notes_box_h(), self._draw_notes),
            ("system", 146, self._draw_system),
            ("style", 172, self._draw_style_card),
            ("cards", 30 + len(TAB_KEYS) * 32 + 16, self._draw_custom_cards),
            ("modules", 84, self._draw_module_card),
        ]
        wanted = next(ids for key, _, ids in self.TABS if key == self.state.tab)
        return [(sid, h + (self.CARD_GAP if sid in self.CARDED else 0), fn)
                for sid, h, fn in every if sid in wanted]

    CARD_GAP = 10
    CARDED = ("actionbar", "greeting", "calendar", "prayer", "quickcmd", "focus",
              "water", "todos", "notes", "system")

    def _draw_in_card(self, cr, y: float, w: float, h: float, fn):
        """Menggambar satu bagian di dalam kartu, sedikit masuk dari tepinya."""
        rounded_rect(cr, 14, y + 4, w - 28, h - 6, 14)
        set_color(cr, self.state.theme_colors()["sf"])
        cr.fill()
        cr.save()
        cr.translate(12, 2)
        self._hb_dx, self.state.in_card = 12.0, True
        try:
            fn(cr, y, w - 24)
        finally:
            self._hb_dx, self.state.in_card = 0.0, False
            cr.restore()
        # hitbox ikut turun 2 px bersama gambarnya
        for hb in self.state.hitboxes:
            if hb["layer"] == "scroll" and y <= hb["y"] < y + h - 2 and not hb.get("shifted"):
                hb["y"] += 2
                hb["shifted"] = True

    def _draw_touch_feedback(self, cr):
        """Sorotan halus saat tombol disorot atau diklik (tab selain Gaya)."""
        s = self.state
        pid, at = getattr(self, "_press", ("", 0.0))
        pressed = time.monotonic() - at < 0.14
        for hb in s.hitboxes:
            if hb["layer"] != "scroll":
                continue
            down = pressed and hb["id"] == pid
            a = self._ease("fx:" + hb["id"], 0.14 if down else 0.07 if hb["id"] == s.hover_id else 0.0)
            if down:
                self._ui_moving = True
            if a > 0.005:
                rounded_rect(cr, hb["x"], hb["y"], hb["w"], hb["h"], 9)
                set_color(cr, s.theme_colors()["tx"], a)
                cr.fill()

    def _draw_wifi_popover(self, cr: cairo.Context, cx: float, cy: float, cw: float):
        """Menggambar popover pengaturan dan pemindaian jaringan Wi-Fi."""
        s = self.state
        t = s.theme_colors()
        pw, ph = 330.0, 320.0
        px = cx + cw - pw - 22.0
        py = cy + 62.0

        rounded_rect(cr, px, py, pw, ph, 16)
        set_color(cr, t["bg"], 0.99)
        cr.fill()
        rounded_rect(cr, px, py, pw, ph, 16)
        set_color(cr, t["ac"], 0.85)
        cr.set_line_width(1.5)
        cr.stroke()

        draw_text(cr, "Pengaturan Wi-Fi", px + 16, py + 24, size=12, bold=True, color=t["tx"])

        tg_w, tg_h = 58, 24
        tg_x = px + pw - tg_w - 16
        tg_y = py + 10
        rounded_rect(cr, tg_x, tg_y, tg_w, tg_h, 12)
        set_color(cr, t["ac"] if s.sys.wifi else t["sf2"])
        cr.fill()
        draw_text(cr, "ON" if s.sys.wifi else "OFF", tg_x + tg_w / 2.0, tg_y + 16, size=10, bold=True, color=t["onac"] if s.sys.wifi else t["tx"], align="center")
        self._add_hitbox(tg_x, tg_y, tg_w, tg_h, lambda: s.sys.toggle_wifi(self.queue_draw), "wifi:toggle", layer="popover")

        sc_w = 78
        sc_x = tg_x - sc_w - 8
        rounded_rect(cr, sc_x, tg_y, sc_w, tg_h, 12)
        set_color(cr, t["sf2"])
        cr.fill()
        draw_text(cr, "Scan" if not s.sys.wifi_scanning else "Memindai…", sc_x + sc_w / 2.0, tg_y + 16, size=9, bold=True, color=t["tx2"], align="center")
        self._add_hitbox(sc_x, tg_y, sc_w, tg_h, lambda: s.sys.scan_wifi_async(self.queue_draw), "wifi:scan", layer="popover")

        if s.sys.wifi_status_msg:
            draw_text(cr, s.sys.wifi_status_msg[:44], px + 16, py + 48, size=9, color=t["ac"])

        if not s.sys.wifi:
            draw_text(cr, "Wi-Fi nonaktif. Klik ON untuk memindai.", px + 16, py + 84, size=10, color=t["tx3"])
            return

        list_y = py + 60
        for idx, net in enumerate(s.sys.wifi_list[:6]):
            ny = list_y + idx * 32
            rounded_rect(cr, px + 14, ny, pw - 28, 28, 8)
            set_color(cr, t["sf2"] if net["active"] else t["sf"])
            cr.fill()

            lock_mark = "[Sandi] " if net["secure"] else ""
            lbl = f"{'✓ ' if net['active'] else ''}{net['ssid'][:22]}"
            draw_text(cr, lbl, px + 22, ny + 18, size=10, bold=net["active"], color=t["ac"] if net["active"] else t["tx"])
            draw_text(cr, f"{lock_mark}{net['signal']}%", px + pw - 22, ny + 18, size=9, color=t["tx3"], align="right")

            def select_wifi(n=net):
                if n["active"]:
                    return
                if n["secure"]:
                    s.wifi_target_ssid = n["ssid"]
                    s.input_mode = "wifi_pass"
                    s.input_buf = ""
                    s.input_selected = False
                    self.grab_focus()
                else:
                    s.sys.connect_wifi_async(n["ssid"], "", self.queue_draw)

            self._add_hitbox(px + 14, ny, pw - 28, 28, select_wifi, f"wifi:net:{idx}", layer="popover")

        if s.input_mode == "wifi_pass":
            iy = py + ph - 56
            rounded_rect(cr, px + 14, iy, pw - 28, 44, 10)
            set_color(cr, t["sf2"])
            cr.fill()
            rounded_rect(cr, px + 14, iy, pw - 28, 44, 10)
            set_color(cr, t["ac"])
            cr.set_line_width(1.2)
            cr.stroke()
            draw_text(cr, f"Sandi untuk {s.wifi_target_ssid[:24]} (Enter sambung / Ctrl+V):", px + 22, iy + 16, size=8, bold=True, color=t["tx2"])
            masked = "*" * len(s.input_buf) if s.input_buf else ""
            draw_text(cr, f"{masked}_", px + 22, iy + 34, size=12, bold=True, color=t["tx"])

    def _draw_launcher_popover(self, cr: cairo.Context, cx: float, cy: float, cw: float):
        """Menggambar popover Launcher Aplikasi dengan pencarian cepat."""
        s = self.state
        t = s.theme_colors()
        pw, ph = 420.0, 410.0
        px = cx + (cw - pw) / 2.0
        py = cy + 62.0

        rounded_rect(cr, px, py, pw, ph, 18)
        set_color(cr, t["bg"], 0.99)
        cr.fill()
        rounded_rect(cr, px, py, pw, ph, 18)
        set_color(cr, t["ac"], 0.85)
        cr.set_line_width(1.5)
        cr.stroke()

        draw_text(cr, "Launcher Aplikasi PockyRaa", px + 16, py + 24, size=12, bold=True, color=t["tx"])
        draw_text(cr, "Esc tutup · Enter buka teratas", px + pw - 16, py + 24, size=9, color=t["tx3"], align="right")

        sb_x, sb_y, sb_w, sb_h = px + 16, py + 34, pw - 32, 34
        rounded_rect(cr, sb_x, sb_y, sb_w, sb_h, 10)
        set_color(cr, t["sf2"])
        cr.fill()
        rounded_rect(cr, sb_x, sb_y, sb_w, sb_h, 10)
        set_color(cr, t["ac"])
        cr.set_line_width(1.2)
        cr.stroke()

        q = s.input_buf if s.input_mode == "app_search" else ""
        disp = f"{q}_" if q else "Ketik nama aplikasi (atau Ctrl+V)…"
        draw_text(cr, disp, sb_x + 12, sb_y + 22, size=11, bold=bool(q), color=t["tx"] if q else t["tx3"])

        ql = q.lower().strip()
        filtered = [a for a in s.all_apps if ql in a["name"].lower() or ql in a["cat"].lower()] if ql else s.all_apps
        for idx, app in enumerate(filtered[:9]):
            ay = py + 78 + idx * 34
            hid = f"app:{idx}"
            is_hov = (s.hover_id == hid)
            rounded_rect(cr, px + 16, ay, pw - 32, 30, 8)
            set_color(cr, t["ac"] if (is_hov or (idx == 0 and ql)) else t["sf"])
            cr.fill()
            active_row = is_hov or (idx == 0 and bool(ql))
            draw_text(cr, app["name"][:34], px + 26, ay + 19, size=11, bold=True, color=t["onac"] if active_row else t["tx"])
            draw_text(cr, app["cat"][:16], px + pw - 26, ay + 19, size=9, color=t["onac"] if active_row else t["tx3"], align="right")

            def launch_app(cmd=app["exec"]):
                spawn_detached(cmd)
                s.set_open(False)

            self._add_hitbox(px + 16, ay, pw - 32, 30, launch_app, hid, layer="popover")

    def _draw_module_notice(self, cr: cairo.Context, vx: float, vy: float, vw: float, vh: float):
        """Menggambar kartu notifikasi pintar Poko saat modul belum tersedia."""
        s = self.state
        notice = s.module_notice
        if not notice:
            return
        t = s.theme_colors()

        nw = min(vw - 36.0, 440.0)
        nh = 112.0
        nx = vx + (vw - nw) / 2.0
        ny = vy + vh - nh - 16.0

        rounded_rect(cr, nx, ny, nw, nh, 14)
        set_color(cr, t["bg"], 0.99)
        cr.fill()
        rounded_rect(cr, nx, ny, nw, nh, 14)
        set_color(cr, t["warn"], 0.92)
        cr.set_line_width(1.6)
        cr.stroke()

        draw_text(cr, notice["title"], nx + 16, ny + 24, size=12, bold=True, color=t["warn"])

        # Bungkus teks pesan agar rapi maksimal 2 baris
        words = notice["msg"].split()
        lines, cur = [], ""
        for wd in words:
            trial = wd if not cur else f"{cur} {wd}"
            if text_width(cr, trial, size=10) > nw - 32:
                lines.append(cur)
                cur = wd
            else:
                cur = trial
        if cur:
            lines.append(cur)
        for i, ln in enumerate(lines[:2]):
            draw_text(cr, ln, nx + 16, ny + 44 + i * 16, size=10, color=t["tx"])

        # Tombol [Lihat Caranya] dan [Tutup]
        btn_y = ny + nh - 34
        guide_url = notice.get("guide", "")
        if guide_url:
            g_w = 114
            g_x = nx + 16
            g_hov = (s.hover_id == "notice:guide")
            rounded_rect(cr, g_x, btn_y, g_w, 24, 8)
            set_color(cr, t["ac"] if g_hov else t["sf2"])
            cr.fill()
            draw_text(
                cr, "Lihat Caranya", g_x + g_w / 2.0, btn_y + 16,
                size=10, bold=True, color=t["onac"] if g_hov else t["tx"], align="center"
            )
            self._add_hitbox(
                g_x, btn_y, g_w, 24,
                lambda u=guide_url: spawn_detached(f"xdg-open {shlex.quote(u)}"),
                "notice:guide", layer="fixed"
            )

        c_w = 70
        c_x = nx + nw - c_w - 16
        c_hov = (s.hover_id == "notice:close")
        rounded_rect(cr, c_x, btn_y, c_w, 24, 8)
        set_color(cr, t["warn"] if c_hov else t["sf2"])
        cr.fill()
        draw_text(
            cr, "Tutup", c_x + c_w / 2.0, btn_y + 16,
            size=10, bold=True, color=t["onac"] if c_hov else t["tx"], align="center"
        )
        self._add_hitbox(
            c_x, btn_y, c_w, 24,
            lambda: setattr(s, "module_notice", None),
            "notice:close", layer="fixed"
        )

    def _draw_open(self, cr: cairo.Context, cx: float, cy: float, cw: float, ch: float):
        """Menggambar seluruh konten panel penuh yang bisa di-scroll beserta overlay popover/toast."""
        s = self.state
        t = s.theme_colors()
        pad = float(DIM["pad"])
        vx, vy = cx + pad, cy + pad + self.TAB_H
        vw, vh = max(1.0, cw - 2.0 * pad), max(1.0, ch - 2.0 * pad - self.TAB_H)
        s.view_x, s.view_y, s.view_w, s.view_h = vx, vy, vw, vh

        secs = self._sections()
        s.content_h = sum(sh for _, sh, _ in secs) + 8.0
        max_scroll = max(0.0, s.content_h - vh)
        s.scroll_tgt = max(0.0, min(max_scroll, s.scroll_tgt))
        s.scroll_y = max(0.0, min(max_scroll, s.scroll_y))

        cr.save()
        rounded_rect(cr, vx, vy, vw, vh, max(4.0, DIM["radius"] - pad))
        cr.clip()
        cr.translate(vx, vy - s.scroll_y)

        cur_y = 0.0
        for sid, sh, fn in secs:
            if cur_y + sh >= s.scroll_y - 8 and cur_y <= s.scroll_y + vh + 8:
                if sid in self.CARDED:
                    self._draw_in_card(cr, cur_y, vw, sh, fn)
                else:
                    fn(cr, cur_y, vw)
            cur_y += sh
        if s.tab != "look" and s.popover is None and s.module_notice is None:
            self._draw_touch_feedback(cr)

        cr.restore()
        self._draw_tabs(cr, cx, cy, cw)

        if s.popover == "wifi":
            self._draw_wifi_popover(cr, cx, cy, cw)
        elif s.popover == "launcher":
            self._draw_launcher_popover(cr, cx, cy, cw)

        # Kartu notifikasi modul pintar (bila modul belum terpasang)
        if s.module_notice is not None:
            self._draw_module_notice(cr, vx, vy, vw, vh)

        # Scrollbar tipis di sisi kanan
        if s.content_h > vh + 2.0:
            sb_x = cx + cw - 7
            sb_y = vy + 4
            sb_h = vh - 8
            thumb_h = max(28.0, sb_h * (vh / s.content_h))
            ratio = s.scroll_y / max(1.0, max_scroll)
            thumb_y = sb_y + (sb_h - thumb_h) * ratio
            rounded_rect(cr, sb_x, sb_y, 3, sb_h, 1.5)
            set_color(cr, t["sf2"])
            cr.fill()
            rounded_rect(cr, sb_x, thumb_y, 3, thumb_h, 1.5)
            set_color(cr, t["ac"])
            cr.fill()


    # ----------------------------------------------------------
    # 6D. Event Handler GTK (Draw, Mouse, Scroll, Keyboard, DnD)
    # ----------------------------------------------------------
    def on_realize(self, _widget):
        """Memaksa pembaruan input shape saat jendela pertama kali direalisasikan."""
        self._update_input_region(force=True)

    def on_drag_data_received(self, _widget, _context, _x, _y, data, _info, _time):
        """Menangani berkas yang diseret (drag-and-drop) ke Rak Berkas PockyRaa."""
        uris = data.get_uris()
        paths = []
        if uris:
            for u in uris:
                try:
                    fname, _ = GLib.filename_from_uri(u)
                    if fname:
                        paths.append(fname)
                except Exception:
                    pass
        else:
            txt = data.get_text() or ""
            for line in txt.splitlines():
                line = line.strip()
                if line.startswith("file://"):
                    try:
                        fname, _ = GLib.filename_from_uri(line)
                        if fname:
                            paths.append(fname)
                    except Exception:
                        pass
                elif Path(line).exists():
                    paths.append(line)
        if paths:
            self.state.add_to_shelf(paths)
            self._wake_loop()
            self.queue_draw()

    def on_draw(self, _widget, cr: cairo.Context):
        """Event gambar utama Cairo: membersihkan latar, menggambar kartu, dan konten."""
        s = self.state
        t = s.theme_colors()
        s.hitboxes = []
        self._ui_moving = False

        cr.save()
        cr.set_operator(cairo.OPERATOR_CLEAR)
        cr.paint()
        cr.restore()

        cx, cy, cw, ch = self._card_rect()
        r = min(float(DIM["radius"]), cw / 2.0, ch / 2.0)
        is_notch = (s.position == "notch")

        if not s.open:
            self._draw_slime_menu_arm(cr, cx, cy, ch)

        if is_notch:
            rounded_rect_bottom(cr, cx, cy, cw, ch, r)
        else:
            rounded_rect(cr, cx, cy, cw, ch, r)
        set_color(cr, t["bg"], 0.97)
        cr.fill()

        cr.save()
        if is_notch:
            cr.rectangle(cx, cy, cw, min(48.0, ch))
            cr.clip()
        else:
            rounded_rect(cr, cx, cy, cw, min(48.0, ch), r)
            cr.clip()
        grad = cairo.LinearGradient(0, cy, 0, cy + 48.0)
        grad.add_color_stop_rgba(0.0, 1.0, 1.0, 1.0, 0.06)
        grad.add_color_stop_rgba(1.0, 1.0, 1.0, 1.0, 0.0)
        cr.set_source(grad)
        cr.rectangle(cx, cy, cw, 48.0)
        cr.fill()
        cr.restore()

        set_color(cr, t["tx"], 0.11)
        cr.set_line_width(1.0)
        if is_notch:
            stroke_notch_border(cr, cx + 0.5, cy + 0.5, cw - 1.0, ch - 1.0, r)
        else:
            rounded_rect(cr, cx + 0.5, cy + 0.5, cw - 1.0, ch - 1.0, r)
            cr.stroke()

        if s.open:
            self._draw_open(cr, cx, cy, cw, ch)
        else:
            self._draw_idle(cr, cx, cy, cw, ch)

        return False

    def on_motion(self, _widget, event):
        before = self.state.hover_id
        result = self._track_motion(event)
        if self.state.open and self.state.hover_id != before:
            self._wake_loop()
        return result

    def _track_motion(self, event):
        """Melacak posisi kursor, memicu tangan slime (jika aktif), dan status hover."""
        s = self.state
        s.mouse_x = float(event.x)
        s.mouse_y = float(event.y)
        s.mouse_in = True

        if not s.open and s.menu_enabled:
            cx, cy, cw, ch = self._card_rect()
            on_poko = (cx - 4 <= s.mouse_x <= cx + 54) and (cy <= s.mouse_y <= cy + ch)
            on_arm = s.slime_prog > 0.1 and (cx - 56 <= s.mouse_x <= cx + 6) and (cy <= s.mouse_y <= cy + ch)
            new_active = on_poko or on_arm
            if new_active != s.slime_hover_active:
                s.slime_hover_active = new_active
                self._wake_loop()

        if s.popover is not None:
            hp = self._hit_test(s.mouse_x, s.mouse_y, "popover")
            s.hover_id = hp["id"] if hp else None
            return False

        # Cek hitbox fixed lebih dulu (tombol tutup & tombol toast notifikasi)
        h_fixed = self._hit_test(s.mouse_x, s.mouse_y, "fixed")
        if h_fixed:
            s.hover_id = h_fixed["id"]
            return False

        if s.open:
            h1 = self._hit_test(s.mouse_x - s.view_x, s.mouse_y - s.view_y + s.scroll_y, "scroll")
            s.hover_id = h1["id"] if h1 else None
            return False

        s.hover_id = None
        return False

    def on_leave(self, _widget, _event):
        """Mereset status hover dan menarik tangan slime saat kursor keluar jendela."""
        self.state.mouse_in = False
        self.state.hover_id = None
        if self.state.slime_hover_active:
            self.state.slime_hover_active = False
            self._wake_loop()
        return False

    def on_button_press(self, _widget, event):
        """Menangani klik kiri, klik tengah (paste), dan klik kanan (edit slime cmd / tutup)."""
        s = self.state
        px, py = float(event.x), float(event.y)
        cx, cy, cw, ch = self._card_rect()
        inside_card = (cx <= px <= cx + cw) and (cy <= py <= cy + ch)

        if event.button == 2 and s.input_mode is not None:
            self._paste_from_clipboard(primary=True)
            self._wake_loop()
            return True

        if event.button == 3 and not s.open:
            h_idle = self._hit_test(px, py, "fixed")
            if h_idle and h_idle.get("right_cb") is not None:
                h_idle["right_cb"]()
                return True
            return False

        if event.button != 1:
            if s.popover is not None:
                s.popover = None
                if s.input_mode in ("wifi_pass", "app_search"):
                    s.input_mode = None
                self._wake_loop()
                return True
            if s.open:
                s.set_open(False)
                self._wake_loop()
                return True
            return False

        if s.open:
            if s.popover is not None:
                hp = self._hit_test(px, py, "popover")
                if hp:
                    hp["cb"]()
                    self._wake_loop()
                    self.queue_draw()
                    return True
                s.popover = None
                if s.input_mode in ("wifi_pass", "app_search"):
                    s.input_mode = None
                self._wake_loop()
                self.queue_draw()
                return True

            # Prioritaskan layer fixed (tombol close & tombol toast notifikasi)
            h_fixed = self._hit_test(px, py, "fixed")
            if h_fixed:
                h_fixed["cb"]()
                self._wake_loop()
                self.queue_draw()
                return True

            if s.input_mode is None:
                h_scroll = self._hit_test(px - s.view_x, py - s.view_y + s.scroll_y, "scroll")
                if h_scroll:
                    self._press = (h_scroll["id"], time.monotonic())
                    h_scroll["cb"]()
                    self._wake_loop()
                    self.queue_draw()
                    return True

            if not inside_card:
                s.set_open(False)
                self._wake_loop()
                return True
        else:
            h_idle = self._hit_test(px, py, "fixed")
            if h_idle:
                h_idle["cb"]()
                self._wake_loop()
                self.queue_draw()
                return True
            return False
        return False

    def on_scroll(self, _widget, event):
        """Menggulir konten panel penuh saat roda mouse diputar."""
        s = self.state
        if not s.open:
            return False
        if event.y < s.view_y and event.direction in (Gdk.ScrollDirection.UP, Gdk.ScrollDirection.DOWN):
            self._step_tab(-1 if event.direction == Gdk.ScrollDirection.UP else 1)
            return True
        if event.direction == Gdk.ScrollDirection.UP:
            s.scroll_tgt = max(0.0, s.scroll_tgt - DIM["scroll_step"])
        elif event.direction == Gdk.ScrollDirection.DOWN:
            s.scroll_tgt = min(max(0.0, s.content_h - s.view_h), s.scroll_tgt + DIM["scroll_step"])
        self._wake_loop()
        return True

    def on_key_press(self, _widget, event):
        """Menangani input keyboard untuk popover, catatan, tugas, lokasi, dan Esc."""
        s = self.state
        if s.open and s.input_mode is None and event.keyval in (Gdk.KEY_Left, Gdk.KEY_Right):
            self._step_tab(-1 if event.keyval == Gdk.KEY_Left else 1)
            return True
        keyval = event.keyval
        keyname = Gdk.keyval_name(keyval) or ""
        ctrl = bool(event.state & Gdk.ModifierType.CONTROL_MASK)

        if s.popover is not None:
            if keyname == "Escape":
                s.popover = None
                if s.input_mode in ("wifi_pass", "app_search"):
                    s.input_mode = None
                self._wake_loop()
                self.queue_draw()
                return True
            if s.input_mode in ("app_search", "wifi_pass"):
                if keyname in ("Return", "KP_Enter"):
                    self._commit_input()
                    self._wake_loop()
                    self.queue_draw()
                    return True
                if ctrl and keyname.lower() == "v":
                    self._paste_from_clipboard()
                    self._wake_loop()
                    self.queue_draw()
                    return True
                if keyname == "BackSpace":
                    s.input_buf = s.input_buf[:-1]
                    self._wake_loop()
                    self.queue_draw()
                    return True
                if len(keyname) == 1 and keyname.isprintable():
                    s.input_buf += keyname
                    self._wake_loop()
                    self.queue_draw()
                    return True

        if s.input_mode is not None:
            if keyname == "Escape":
                s.input_mode = None
                s.input_buf = ""
                s.input_selected = False
                s._draft_loc = None
                self._wake_loop()
                self.queue_draw()
                return True
            if keyname in ("Return", "KP_Enter"):
                self._commit_input()
                self._wake_loop()
                self.queue_draw()
                return True
            if ctrl and keyname.lower() == "a":
                s.input_selected = True
                self._wake_loop()
                self.queue_draw()
                return True
            if ctrl and keyname.lower() == "v":
                self._paste_from_clipboard()
                self._wake_loop()
                self.queue_draw()
                return True
            if ctrl and keyname.lower() == "c":
                self._copy_to_clipboard(s.input_buf)
                return True
            if ctrl and keyname.lower() == "x":
                self._copy_to_clipboard(s.input_buf)
                s.input_buf = ""
                s.input_selected = False
                self._wake_loop()
                self.queue_draw()
                return True
            if keyname == "BackSpace":
                if s.input_selected:
                    s.input_buf = ""
                    s.input_selected = False
                else:
                    s.input_buf = s.input_buf[:-1]
                self._wake_loop()
                self.queue_draw()
                return True
            if len(keyname) == 1 and keyname.isprintable() and not ctrl:
                if s.input_selected:
                    s.input_buf = ""
                    s.input_selected = False
                s.input_buf += keyname
                self._wake_loop()
                self.queue_draw()
                return True

        if keyname == "Escape" and s.open:
            s.set_open(False)
            self._wake_loop()
            return True
        return False


# ============================================================
# 7. ENTRY POINT
# ============================================================
def main():
    # fungsi GTK usang masih bekerja di GTK 3; peringatannya hanya mengotori log
    warnings.filterwarnings("ignore", category=DeprecationWarning)
    """Fungsi utama untuk menjalankan jendela GTK PockyRaa."""
    win = PockyRaaIsland()
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()