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

**PockyRaa (inti)**: pil ramping yang melebar sendiri untuk musik, hitung mundur fokus, pengingat sholat, charger, dan baterai lemah. Klik untuk membuka panel bertab: Beranda, Jadwal, Fokus, Catatan, Alat, Gaya. Tema bawaan *PoKo Malam*, dengan maskot kucing PoKo.

## PockyRaa-Menu

Pencarian, tab kategori, favorit, kalkulator, Aksi cepat (Wi-Fi, Bluetooth, volume, pencahayaan), tombol daya, dan foto profil.

## PockyRaa-Dock

Tombol cakar yang bersembunyi di tepi layar saat kamu memakai aplikasi. Arahkan kursor untuk membuka dock (dua sisi, atau bentuk L di sudut); klik untuk menguncinya.

## 🧰 Perintah & opsi

```text
pockyraa [--restart|--stop|--foreground]    pockyraa-menu    pockyraa-dock [--restart|--stop|--foreground]
```

Dari terminal, `pockyraa` berjalan di latar belakang; terminal boleh ditutup. Memasang dari folder lokal (untuk pengembang): `bash build.sh && POCKYRAA_SRC="$PWD" bash installers/install-full.sh`. Pengukuran performa: [docs/PERFORMA.md](docs/PERFORMA.md).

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
- **Tidak muncul:** jalankan `pockyraa --stop`, lalu `pockyraa --foreground` dan baca pesannya. Log tersimpan di `~/.local/state/pockyraa/`.
- **Slider pencahayaan tidak berpengaruh:** cek `ls /sys/class/backlight` dan jalankan `pockyraa-menu` dari terminal untuk membaca pesannya.
- **Wi-Fi / Bluetooth diam:** perlu `nmcli` dan `bluetoothctl` (bawaan Mint).
- **Perintah tidak ditemukan:** logout lalu login lagi.

Versi ini dipakai di Linux Mint 22.3 XFCE. Debian/Ubuntu lain kemungkinan bisa; distro non-apt perlu dependensi dipasang manual. Wayland belum didukung.

## 🤝 Kontribusi

Issue dan PR diterima. Installer dibangun dari `src/common.sh`: edit di sana, lalu jalankan `./build.sh`. Rencana berikutnya ada di [ROADMAP.md](ROADMAP.md).

## 📄 Lisensi

[MIT](LICENSE). Font Nunito diunduh terpisah dan berlisensi SIL OFL.
