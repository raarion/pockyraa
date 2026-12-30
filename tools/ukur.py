#!/usr/bin/env python3
"""Pengukur performa PockyRaa. Tanpa dependensi: semua data dibaca dari /proc.

    python3 tools/ukur.py                      # terpandu, 5 skenario x 60 detik
    python3 tools/ukur.py --skenario diam --durasi 600
    python3 tools/ukur.py --durasi 3600 --skenario lama   # cari kebocoran memori

Hasil: ~/pockyraa-ukur/laporan-<waktu>.md (ringkasan) dan .csv (data mentah).
"""
import argparse
import csv
import os
import platform
import subprocess
import time
from pathlib import Path

HZ = os.sysconf("SC_CLK_TCK")
SKENARIO = {
    "diam": "Tutup panel, menu, dan dock. Jangan sentuh mouse dan keyboard.",
    "musik": "Putar musik atau video, biarkan pil melebar, panel tertutup.",
    "island": "Buka panel island dan berpindah-pindah tab selama pengukuran.",
    "dock": "Arahkan kursor ke FAB berulang kali, atau klik FAB agar terkunci.",
    "menu": "Buka menu, gulir, cari aplikasi, tutup, lalu ulangi.",
    "lama": "Pakai komputer seperti biasa.",
    "tanpa": "Matikan PockyRaa (pkill -f 'pockyraa.*\\.py'). Ini angka pembanding desktop kosong.",
}
BAWAAN = ["diam", "musik", "island", "dock", "menu"]
# skrip PockyRaa, plus server tampilan sebagai pembanding (biaya menggambar ikut ke sana)
SKRIP = {"pockyraa.py": "island", "pockyraa_dock.py": "dock", "pockyraa_menu.py": "menu"}
PEMBANDING = {"Xorg": "Xorg", "xfwm4": "xfwm4"}


def baca(path):
    try:
        return Path(path).read_text(errors="replace")
    except OSError:
        return ""


def cari_proses():
    """{pid: nama} untuk proses PockyRaa dan pembanding."""
    hasil = {}
    for d in Path("/proc").iterdir():
        if not d.name.isdigit() or int(d.name) == os.getpid():
            continue
        argv = baca(d / "cmdline").split("\0")
        if not argv or not argv[0]:
            continue
        nama = PEMBANDING.get(Path(argv[0]).name)
        if "python" in Path(argv[0]).name:
            nama = next((SKRIP[Path(a).name] for a in argv[1:] if Path(a).name in SKRIP), nama)
        if nama:
            hasil[int(d.name)] = nama
    return hasil


def potret(pid):
    """Angka mentah satu proses, atau None bila sudah berhenti."""
    stat = baca(f"/proc/{pid}/stat")
    if not stat:
        return None
    f = stat.rsplit(")", 1)[1].split()  # f[0] = kolom ke-3 (state)
    mem = {"Rss": 0, "Pss": 0, "Private_Clean": 0, "Private_Dirty": 0}
    for baris in baca(f"/proc/{pid}/smaps_rollup").splitlines():
        k, _, v = baris.partition(":")
        if k in mem:
            mem[k] = int(v.split()[0])
    if not mem["Rss"]:  # proses milik root (Xorg): smaps tidak bisa dibaca
        for baris in baca(f"/proc/{pid}/status").splitlines():
            if baris.startswith("VmRSS:"):
                mem["Rss"] = int(baris.split()[1])
    bangun = 0
    for tugas in Path(f"/proc/{pid}/task").glob("*/status"):
        for baris in baca(tugas).splitlines():
            if baris.startswith("voluntary_ctxt_switches:"):
                bangun += int(baris.split()[1])
    return {
        "induk": int(f[1]),
        "cpu": int(f[11]) + int(f[12]),    # utime + stime
        "anak": int(f[13]) + int(f[14]),   # perintah luar (wmctrl, pactl, nmcli, dst.)
        "thread": int(f[17]),
        "rss": mem["Rss"] / 1024,
        "pss": mem["Pss"] / 1024,
        "uss": (mem["Private_Clean"] + mem["Private_Dirty"]) / 1024,
        "bangun": bangun,
    }


def ukur(nama_skenario, durasi, jeda, tulis):
    lama, waktu_lalu, data, titip = {}, time.monotonic(), {}, {}
    selesai = waktu_lalu + durasi
    for pid in cari_proses():
        lama[pid] = potret(pid)
    while time.monotonic() < selesai:
        time.sleep(jeda)
        kini = time.monotonic()
        dt, waktu_lalu = kini - waktu_lalu, kini
        jumlah, ada = {}, cari_proses()
        # anak yang juga diukur (menu dari island) jangan dihitung dua kali saat ia selesai
        for pid in [p for p in lama if p not in ada]:
            mati = lama.pop(pid)
            if mati:
                titip[mati["induk"]] = titip.get(mati["induk"], 0) + mati["cpu"] + mati["anak"]
        for pid, nama in ada.items():
            p = potret(pid)
            if p is None:
                continue
            q, lama[pid] = lama.get(pid), p
            if q is None:
                continue
            s = jumlah.setdefault(nama, dict.fromkeys(("cpu", "anak", "bangun", "rss", "pss", "uss", "thread"), 0.0))
            anak = max(0, p["anak"] - q["anak"])
            potong = min(anak, titip.get(pid, 0))
            if potong:
                titip[pid] -= potong
            s["cpu"] += 100.0 * max(0, p["cpu"] - q["cpu"]) / HZ / dt
            s["anak"] += 100.0 * (anak - potong) / HZ / dt
            s["bangun"] += max(0, p["bangun"] - q["bangun"]) / dt
            for k in ("rss", "pss", "uss", "thread"):
                s[k] += p[k]
        for nama, s in jumlah.items():
            data.setdefault(nama, []).append(s)
            tulis.writerow([nama_skenario, f"{durasi - (selesai - kini):.1f}", nama]
                           + [f"{s[k]:.2f}" for k in ("cpu", "anak", "bangun", "rss", "pss", "uss", "thread")])
        print(f"\r  sisa {max(0, selesai - kini):4.0f} detik ", end="", flush=True)
    print()
    return data


def rata(baris, k):
    return sum(b[k] for b in baris) / len(baris)


def tabel(data):
    out = ["| Proses | CPU rata-rata | CPU p95 | CPU maks | CPU perintah luar | Bangun/detik | PSS MB | USS MB | RSS MB | Thread | Ubah PSS MB |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    urut = [n for n in ("island", "dock", "menu", "Xorg", "xfwm4") if n in data]
    for n in urut:
        b = data[n]
        cpu = sorted(x["cpu"] for x in b)
        sepersepuluh = max(1, len(b) // 10)
        ubah = rata(b[-sepersepuluh:], "pss") - rata(b[:sepersepuluh], "pss")
        out.append(f"| {n} | {rata(b, 'cpu'):.2f}% | {cpu[int(0.95 * (len(cpu) - 1))]:.1f}% | {cpu[-1]:.1f}% "
                   f"| {rata(b, 'anak'):.2f}% | {rata(b, 'bangun'):.1f} | {rata(b, 'pss'):.1f} | {rata(b, 'uss'):.1f} "
                   f"| {rata(b, 'rss'):.1f} | {rata(b, 'thread'):.0f} | {ubah:+.1f} |")
    milik = [n for n in urut if n in SKRIP.values()]
    if milik:
        cpu = sum(rata(data[n], "cpu") + rata(data[n], "anak") for n in milik)
        pss = sum(rata(data[n], "pss") for n in milik)
        out.append(f"\n**Total PockyRaa:** CPU {cpu:.2f}% (termasuk perintah luar), PSS {pss:.1f} MB.")
    return "\n".join(out)


def info_sistem():
    cpu = next((b.split(":", 1)[1].strip() for b in baca("/proc/cpuinfo").splitlines() if b.startswith("model name")), "?")
    ram = next((int(b.split()[1]) / 1048576 for b in baca("/proc/meminfo").splitlines() if b.startswith("MemTotal")), 0)
    distro = next((b.split("=", 1)[1].strip('"') for b in baca("/etc/os-release").splitlines() if b.startswith("PRETTY_NAME")), "?")
    try:
        commit = subprocess.run(["git", "-C", str(Path(__file__).resolve().parent), "log", "-1", "--format=%h %s"],
                                capture_output=True, text=True, timeout=3).stdout.strip() or "?"
    except (OSError, subprocess.SubprocessError):
        commit = "?"
    return (f"- Sistem: {distro}, kernel {platform.release()}, desktop {os.environ.get('XDG_CURRENT_DESKTOP', '?')}\n"
            f"- Perangkat: {cpu}, {os.cpu_count()} inti, RAM {ram:.1f} GB\n- Kode: {commit}")


def main():
    ap = argparse.ArgumentParser(description="Ukur performa PockyRaa.")
    ap.add_argument("--skenario", nargs="+", choices=list(SKENARIO), default=BAWAAN)
    ap.add_argument("--durasi", type=float, default=60, help="detik per skenario")
    ap.add_argument("--jeda", type=float, default=1.0, help="detik antar sampel")
    ap.add_argument("--tanpa-tanya", action="store_true", help="langsung mulai")
    ap.add_argument("--keluaran", default=str(Path.home() / "pockyraa-ukur"))
    a = ap.parse_args()
    if a.durasi < a.jeda * 2:
        ap.error("--durasi minimal dua kali --jeda")
    if a.skenario != ["tanpa"] and not set(cari_proses().values()) & set(SKRIP.values()):
        raise SystemExit("PockyRaa belum berjalan. Jalankan dulu, lalu ulangi.")

    folder = Path(a.keluaran)
    folder.mkdir(parents=True, exist_ok=True)
    cap = time.strftime("%Y%m%d-%H%M%S")
    laporan, mentah = folder / f"laporan-{cap}.md", folder / f"laporan-{cap}.csv"
    laporan.write_text(f"# Laporan performa PockyRaa\n\n- Waktu: {time.strftime('%Y-%m-%d %H:%M')}\n{info_sistem()}\n"
                       f"- CPU dihitung terhadap satu inti. PSS = memori nyata (bagian bersama dibagi rata).\n")
    with open(mentah, "w", newline="") as f:
        tulis = csv.writer(f)
        tulis.writerow(["skenario", "detik", "proses", "cpu", "cpu_anak", "bangun", "rss", "pss", "uss", "thread"])
        for nama in a.skenario:
            print(f"\n[{nama}] {SKENARIO[nama]}")
            if not a.tanpa_tanya:
                input("  Tekan Enter, lalu Anda punya 5 detik untuk bersiap...")
                time.sleep(5)
            data = ukur(nama, a.durasi, a.jeda, tulis)
            f.flush()
            with open(laporan, "a") as md:  # ditulis per skenario, aman bila dihentikan
                md.write(f"\n## {nama} ({a.durasi:.0f} detik)\n\n{SKENARIO[nama]}\n\n{tabel(data)}\n")
    print(f"\nSelesai.\nLaporan : {laporan}\nMentah  : {mentah}")


if __name__ == "__main__":
    main()
