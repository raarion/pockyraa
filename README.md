<div align="center">

# 🐾 PockyRaa

### Desktop XFCE-mu, sekarang punya teman.

Dynamic Island, menu aplikasi, dan dock mengambang untuk **Linux Mint XFCE**,
ditemani **Poko**, si slime mungil. Python 3 + GTK 3, tanpa Electron.

![License](https://img.shields.io/badge/license-MIT-60d891) ![Platform](https://img.shields.io/badge/Linux%20Mint-XFCE-87cf3e) ![GTK](https://img.shields.io/badge/GTK-3-4a86cf)

<img src="docs/img/panel.png" width="420" alt="Panel PockyRaa: kalender, jadwal sholat, media">

</div>

## ⚡ Pasang dalam satu baris

Tidak perlu clone. Pilih satu, tempel di terminal (**tanpa** `sudo`):

```bash
# Lengkap (disarankan): PockyRaa + Menu + Dock
curl -fsSL https://raw.githubusercontent.com/raarion/pockyraa/main/installers/install-full.sh | bash
```

| Paket | Isi | Berkas |
|---|---|---|
| Inti | Dynamic Island | `install-core.sh` |
| + Menu | Inti + menu aplikasi | `install-menu.sh` |
| + Dock | Inti + dock cakar | `install-dock.sh` |
| **Lengkap** | Semuanya | `install-full.sh` |

Ganti nama berkas di perintah di atas sesuai pilihan. Ingin membaca skripnya dulu (kebiasaan baik)?

```bash
curl -fsSLO https://raw.githubusercontent.com/raarion/pockyraa/main/installers/install-full.sh
less install-full.sh
bash install-full.sh --dry-run   # lihat rencananya
bash install-full.sh
```

Installer memasang hanya dependensi yang belum ada, memverifikasi unduhan, menyiapkan config, menu aplikasi dan autostart, lalu menjalankan PockyRaa. Aman dijalankan ulang, sekaligus cara memperbarui. Paket bersifat **menambah**: memasang paket lain tidak menghapus komponen sebelumnya.

## ✨ Yang kamu dapat

**PockyRaa (inti)**: pulau mengambang (atas, kiri, kanan, notch) berisi jam, kalender Masehi & Hijriyah, jadwal sholat yang dihitung lokal, kontrol volume/Wi-Fi/Bluetooth, media player, rak berkas, tugas, catatan, perintah cepat, dan 5 tema (Mint, Shadow, Gosh, Pastel, Neon). Klik pulau untuk membukanya. Poko bisa ganti gaya: kopiah, headset, kacamata, pita, kupluk.

## PockyRaa-Menu

Menu aplikasi dengan pencarian, kategori, favorit, riwayat, kalkulator, dan tombol daya. Arahkan kursor ke pulau, lalu klik tombol di tangan slime.

<img src="docs/img/menu.png" width="260" alt="PockyRaa Menu">

## PockyRaa-Dock

Tombol cakar yang mekar menjadi bar: pin aplikasi, daftar jendela, pencarian (komputer atau web), dan perintah cepat. Kalau malam, Poko mengantuk.

<img src="docs/img/dock.png" width="480" alt="PockyRaa Dock">

## 🧰 Perintah & opsi

```text
pockyraa [--restart|--stop]        pockyraa-menu        pockyraa-dock [--restart|--stop]
```

| Opsi installer | Fungsi |
|---|---|
| `--dry-run` | Tampilkan rencana saja |
| `--no-autostart` / `--no-start` | Jangan autostart / jangan langsung jalan |
| `--minimal` | Lewati dependensi opsional & font |
| `--no-compositor` | Jangan ubah compositor XFCE |
| `--uninstall` / `--purge` | Copot semua komponen / beserta datanya |

Lewat pipe: `curl -fsSL <url> | bash -s -- --no-autostart`

## 📁 Letak berkas

| Lokasi | Isi |
|---|---|
| `~/.local/share/pockyraa/` | Aplikasi |
| `~/.local/bin/` | Perintah `pockyraa*` |
| `~/.local/state/pockyraa/` | Preferensi (`prefs.txt`, `dock_config.json`) |
| `~/.cache/pockyraa/` | Tugas, catatan, pin, favorit. **Cadangkan sebelum membersihkan `~/.cache`** |
| `~/.config/autostart/` | Autostart |

## 🩺 Kalau ada kendala

- **Kotak hitam di sekeliling jendela:** aktifkan *Settings → Window Manager Tweaks → Compositor*.
- **Tidak muncul:** jalankan `pockyraa --stop`, lalu `pockyraa --foreground` dan baca pesannya.
- **Wi-Fi / Bluetooth diam:** perlu `nmcli` dan `bluetoothctl` (bawaan Mint).
- **Perintah tidak ditemukan:** logout lalu login lagi.

Diuji otomatis di Ubuntu 24.04 (dasar Mint 22) dengan X11 virtual dan `xfwm4`. Debian/Ubuntu lain kemungkinan bisa; distro non-apt perlu dependensi dipasang manual. Wayland belum didukung.

## 🤝 Kontribusi

Issue dan PR diterima. Installer dibangun dari `src/common.sh`: edit di sana, lalu jalankan `./build.sh`. Rencana berikutnya ada di [ROADMAP.md](ROADMAP.md).

## 📄 Lisensi

[MIT](LICENSE). Font Nunito diunduh terpisah dan berlisensi SIL OFL.
