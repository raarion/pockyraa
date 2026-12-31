# INVENTARIS PockyRaa

Catatan serah terima untuk sesi atau AI mana pun. **Baca seluruh berkas ini sebelum mengubah kode.**

## 1. Aturan kerja (wajib)

- Bahasa komunikasi: Indonesia.
- Tahap sekarang: **Python 3 + GTK 3**. Migrasi Rust + Slint ditunda.
- AI memberikan **file patch** (`git diff`); pengguna yang menerapkan, commit, dan push.
- Setiap patch dibuat di atas patch sebelumnya yang sudah diterapkan.
- **Setiap patch wajib memperbarui berkas ini** (lihat bagian 8).
- Pakai kode repo terbaru dari pengguna. Jangan menebak isi berkas.
- Lingkungan uji pengguna: Linux Mint XFCE. Target lain: Debian, Ubuntu, turunannya.

## 2. Tujuan

Tampilan dan perilaku seperti dynamic island: ramping, premium, dinamis, fleksibel. Acuan: Poni (poni.web.id), hanya perilakunya. Poni closed source, jadi kode, aset, dan namanya tidak dipakai.
Rencana jangka panjang: Rust + Slint, lintas platform, plugin `pockyraa` (semua), `-island` (wajib), `-dock`, `-menu`.

## 3. Keadaan sekarang

| Bagian | Status |
|---|---|
| Tema default "PoKo Malam" (`poko`) | Selesai di island, dock, menu |
| Maskot kepala kucing PoKo | Island dan dock (saat hover) |
| Island bertab: Beranda, Jadwal, Fokus, Catatan, Alat, Gaya | Selesai |
| Pil hidup (aktivitas) | Berjalan; jenis aktivitas bisa dipilih (P15, belum diuji) |
| Pengaturan tab island | Tampil/sembunyi dan urutan di tab Gaya (P15, belum diuji) |
| Tab Gaya berbasis kartu dan sakelar, animasi hover/klik/tab | P16, belum diuji |
| Pil saat login (P14) dan pencahayaan (P13) | Lolos uji pengguna |
| Input teks GTK asli | Selesai |
| Player MPRIS + cadangan `pactl` | Selesai, kontrol perlu diuji lebih luas |
| Menu | Mengikuti mockup: tab garis bawah, ikon dalam kotak, Aksi cepat, foto profil; belum diuji |
| Dock | Mengikuti mockup: sembunyi / FAB / terbuka, dua lengan atau L, klik = kunci; belum diuji |

## 4. Peta kode

| Berkas | Isi |
|---|---|
| `pockyraa.py` | Island. `DIM` ukuran, `THEMES` warna, `draw_poko_head`, `TAB_KEYS`, `PILL_ITEMS`, `TABS`, `_tabs`, `_ease`, `_card`, `_switch`, `_toggle_row`, `_draw_style_card`, `_draw_custom_cards`, `_draw_module_card`, `sync_prefs`, `_sections`, `_draw_idle`, `_activity`, `_draw_activity`, `_build_editor`, `refresh_media`, `on_tick` |
| `pockyraa_dock.py` | Dock. Salinan `THEMES` dan `draw_poko_head` |
| `pockyraa_menu.py` | Menu. Salinan `THEMES`, `generate_css`, `_relayout` |
| `installers/`, `src/common.sh`, `build.sh` | Pemasang |

- `THEMES["poko"]` ada di **tiga berkas**, `draw_poko_head` di **dua berkas**: ubah bersamaan.
- Preferensi: `~/.local/state/pockyraa/prefs.txt`. Dipakai bersama menu, dock, dan installer; island memantau perubahan berkas dan mempertahankan baris yang tidak dikenalnya.
- Kunci baru: `tab_order`, `tab_hidden`, `pill_off` (dipisah koma).
- Salinan terpasang: `~/.local/share/pockyraa/` (ini yang dijalankan dari menu dan dock).
- Prioritas pil: baterai lemah, charger, sholat (15 menit), fokus, media.

## 5. Pasang dan uji

```bash
git apply NAMA.patch
python3 -m py_compile pockyraa*.py
cp pockyraa*.py ~/.local/share/pockyraa/
pkill -f 'pockyraa.*\.py'
python3 ~/.local/share/pockyraa/pockyraa.py
```

Sandbox AI sejauh ini tidak bisa menjalankan GTK: pengujian hanya sintaks dan GTK tiruan.

## 6. Belum diverifikasi di perangkat

- Pil: lebar berubah mulus, klik tembus di kiri-kanan pil, lengan menu di posisi atas/kiri/kanan/notch.
- Pil: charger dan baterai lemah, pengingat sholat, hitung mundur fokus, judul panjang bergeser.
- Jendela input: fokus keyboard dan posisinya.
- Pengaturan tab dan aktivitas pil; tema dari menu langsung terpakai di island (P15).
- Dock: deteksi desktop aktif, lengkung di tepi/sudut, klik kunci, dua lengan/L, flyout, seret.
- Menu: Aksi cepat (nmcli, bluetoothctl, pactl, brightnessctl), dialog foto profil.
- Menu 4 kolom. Kostum PoKo di kepala. Enam pilihan tema di menu.

## 7. Antrean pekerjaan (urut prioritas)

1. Perbaiki temuan uji pil hidup.
2. Lanjutkan menu (animasi, chip yang terpotong) dan dock (penanda aplikasi aktif) sesuai tangkapan layar.
3. Pengaturan tahap 2: ukuran, opasitas, buka saat hover, dock selalu tampil atau sembunyi.
4. Ekspresi PoKo mengikuti keadaan.
5. Installer, README, tangkapan layar; uji Debian/Ubuntu.
6. Rust + Slint.

## 8. Riwayat patch

Format tetap, entri baru ditambahkan **paling bawah**, entri lama tidak diubah. Bagian 3, 4, 6, 7 diperbarui agar sesuai.

```
### P<nomor> | <tanggal> | <nama berkas patch>
- Permintaan:
- Perubahan:
- Berkas:
- Pengujian:
- Status:
```

### P1 | 2026-12-29 | pockyraa-ui-poko-malam.patch
- Permintaan: tampilan lebih baik, tema pastel gelap, maskot PoKo baru.
- Perubahan: tema `poko`, maskot kucing, animasi pegas, pembesaran ikon dock.
- Berkas: tiga berkas `.py`.
- Pengujian: sintaks; tangkapan layar pengguna.
- Status: diterapkan.

### P2 | 2026-12-29 | pockyraa-island-tab.patch
- Permintaan: island bertab, ramping, premium; menu ikut tema.
- Perubahan: enam tab, pil 36 px, panel 600 px dengan tinggi mengikuti isi, latar lebih gelap.
- Berkas: tiga berkas `.py`.
- Pengujian: GTK tiruan; tangkapan layar pengguna.
- Status: diterapkan.

### P3 | 2026-12-29 | pockyraa-perbaikan-bug.patch
- Permintaan: bug timer, catatan tidak membungkus, input kurang wajar, player tidak terbaca.
- Perubahan: perbaikan jalur Cairo, `wrap_text`, jendela input GTK, MPRIS + `pactl`, grid menu.
- Berkas: `pockyraa.py`, `pockyraa_menu.py`.
- Pengujian: GTK dan D-Bus tiruan; pengguna menyatakan "mantap".
- Status: diterapkan.

### P4 | 2026-12-29 | pockyraa-pil-hidup.patch
- Permintaan: pil hidup; berkas inventaris. Mulai sekarang tiap patch langsung di-commit dan push.
- Perubahan: pil melebar untuk media, fokus, sholat, charger, baterai lemah; klik membuka tab terkait; `INVENTARIS.md`.
- Berkas: `pockyraa.py`, `INVENTARIS.md`.
- Pengujian: sintaks dan GTK tiruan.
- Status: menunggu uji pengguna.

### P5 | 2026-12-29 | pockyraa-menu-dock.patch
- Permintaan: melanjutkan antrean, menu dan dock senada dengan island.
- Perubahan: menu maks. 600 px menempel bawah, jarak dirapatkan, chip aktif terisi, ikon default 44 px; dock ramping dengan garis tepi halus.
- Berkas: `pockyraa_menu.py`, `pockyraa_dock.py`, `INVENTARIS.md`.
- Pengujian: sintaks saja. P4 belum ada laporan hasil uji.
- Status: menunggu uji pengguna.

### P6 | 2026-12-29 | pockyraa-tinggi-menu.patch
- Permintaan: tinggi menu kadang pendek dan turun ke bawah (akibat P5).
- Perubahan: tinggi dan posisi vertikal menu dikembalikan seperti semula. Jangan batasi tinggi menu lagi.
- Berkas: `pockyraa_menu.py`, `INVENTARIS.md`.
- Pengujian: sintaks. Pengguna melaporkan P4 dan P5 berjalan; perubahan visual menu dan dock dinilai belum signifikan.
- Status: menunggu uji pengguna.

### P7 | 2026-12-29 | pockyraa-mockup.patch
- Permintaan: ikuti mockup menu dan dock; foto profil bisa dipilih (default inisial).
- Perubahan: dock tiga keadaan (`_arms`, `_hidden_center`, `locked`, `hide_prog`), flyout daftar; menu tab garis bawah, `_tile`, `_build_quick_panel`, `_draw_avatar`. FAB memakai cakar sesuai mockup (mata PoKo tidak lagi tampil di dock).
- Berkas: `pockyraa_dock.py`, `pockyraa_menu.py`, `INVENTARIS.md`.
- Pengujian: sintaks dan geometri dengan GTK tiruan.
- Status: menunggu uji pengguna.

### P8 | 2026-12-30 | pockyraa-dock-stabil.patch
- Permintaan: dock kadang hilang padahal status hidup; PoKo menggantikan cakar saat hover.
- Perubahan: perangkap error X11 di `_desktop_active` (dugaan penyebab: BadWindow mematikan proses), `_safe_tick`, pemulihan bila diminimalkan, log `~/.local/state/pockyraa/dock.log`, PoKo di FAB saat terbuka.
- Berkas: `pockyraa_dock.py`, `INVENTARIS.md`.
- Pengujian: sintaks dan GTK tiruan. P7 dilaporkan berjalan lancar oleh pengguna.
- Status: menunggu uji pengguna. Bila dock masih hilang, minta isi `dock.log`.

### P9 | 2026-12-30 | pockyraa-ukur-performa.patch
- Permintaan: cara mengukur performa dengan hasil otomatis tertulis ke berkas.
- Perubahan: `tools/ukur.py` (CPU, perintah luar, bangun/detik, PSS/USS/RSS, thread; laporan `.md` + `.csv` di `~/pockyraa-ukur/`).
- Berkas: `tools/ukur.py`, `INVENTARIS.md`.
- Pengujian: dijalankan di Linux terhadap proses tiruan. P8 dan perbaikan sebelumnya dinyatakan lolos oleh pengguna dan sudah di-push.
- Status: menunggu laporan pengukuran pertama. Berikutnya: rapikan dan rilis (jalan di latar belakang + autostart, DeprecationWarning, installer, README).

### P10 | 2026-12-30 | pockyraa-hemat-cpu.patch
- Permintaan: menindaklanjuti laporan 20261230-134111 (AMD A6-7310, RAM 1,6 GB).
- Data awal (CPU termasuk perintah luar): diam 2,9%; musik 14,5%; island 22,2%; dock 27,0%; PSS 40-42 MB, menu terbuka 83 MB. Xorg 28% saat diam, penyebabnya belum diketahui.
- Perubahan: dock tick adaptif (`_wake`) dan gambar ulang sebagian (`_damage`); island fps adaptif, perintah luar lebih jarang; `ukur.py` tidak lagi menghitung ganda CPU menu, tambah skenario `tanpa`.
- Berkas: `pockyraa.py`, `pockyraa_dock.py`, `tools/ukur.py`, `INVENTARIS.md`.
- Pengujian: sintaks dan GTK tiruan.
- Status: menunggu pengukuran ulang. Periksa sisa gambar (jejak) di sekitar dock.

### P11 | 2026-12-30 | pockyraa-dok-performa.patch
- Permintaan: pakai hasil pengukuran kedua sebagai baseline, dokumentasikan jujur bahwa widget desktop aktif.
- Perubahan: `docs/PERFORMA.md`.
- Berkas: `docs/PERFORMA.md`, `INVENTARIS.md`.
- Pengujian: tidak ada perubahan kode.
- Status: pengguna menilai hasil cukup untuk tahap awal. Antrean berikutnya: rapikan dan rilis (autostart di latar belakang, DeprecationWarning, installer, README). Menunggu: profil gambar dock dan kolom swap di `ukur.py`.

### P12 | 2026-12-30 | pockyraa-rilis.patch
- Permintaan: mulai "rapikan dan rilis".
- Perubahan: perintah `pockyraa`/`pockyraa-dock` lepas dari terminal (`--foreground` untuk debug); ikon PoKo; DeprecationWarning disembunyikan (API belum dipindahkan); README diperbarui; installer dibuat ulang.
- Aturan: installer di `installers/` dibuat oleh `bash build.sh` dari `src/common.sh`. Jangan edit langsung. Pasang lokal: `POCKYRAA_SRC="$PWD" bash installers/install-full.sh` (menggantikan `cp` manual di bagian 5).
- Berkas: `src/common.sh`, `installers/*`, tiga berkas `.py`, `README.md`, `INVENTARIS.md`.
- Pengujian: sintaks; wrapper dan ikon diuji dengan HOME tiruan.
- Status: menunggu uji pengguna. Sisa antrean rilis: tangkapan layar baru di README, uji di Debian/Ubuntu. Kalimat README soal "diuji otomatis di Ubuntu 24.04" berasal dari versi lama dan belum diulang.

### P13 | 2026-12-30 | pockyraa-pencahayaan.patch
- Permintaan: slider pencahayaan di menu tidak berfungsi walau `brightnessctl` terpasang.
- Perubahan: baca dari `/sys/class/backlight`, atur lewat logind `SetBrightness`, `brightnessctl` hanya cadangan; kegagalan dicetak. Dugaan penyebab: izin tulis (belum dikonfirmasi).
- Berkas: `pockyraa_menu.py`, `README.md`, `INVENTARIS.md`.
- Pengujian: sysfs dan D-Bus tiruan.
- Status: menunggu uji pengguna. Bila gagal, minta `ls /sys/class/backlight`, `id -nG`, dan pesan terminal. Tangkapan layar README ditunda atas permintaan pengguna.

### P14 | 2026-12-30 | pockyraa-pil-saat-login.patch
- Permintaan: setelah login, pil terpotong sekitar 30% sampai panel dibuka lalu ditutup.
- Perubahan: `_settle_window` pada detik 2/5/10/20/40 dan saat layar/compositor berubah; `_sync_window_geometry` mencocokkan ukuran nyata jendela.
- Berkas: `pockyraa.py`, `INVENTARIS.md`.
- Pengujian: sintaks saja; gejala login tidak bisa ditiru. Penyebab masih dugaan.
- Status: menunggu uji restart. Bila masih terpotong, minta `xwininfo -root -tree | grep -i pocky` sebelum pil diklik. P13 (pencahayaan) belum ada laporan.

### P15 | 2026-12-31 | pockyraa-kustomisasi-pil-island.patch
- Permintaan: pilih tab island beserta urutannya, pilih aktivitas pil; perbaiki island yang hanya membaca `prefs.txt` saat mulai. Pengguna menyatakan P13 dan P14 lolos uji.
- Perubahan: bagian "Tab Island" dan "Aktivitas Pil" di tab Gaya (Gaya selalu tampil); `sync_prefs` tiap 1,5 detik dan sebelum menyimpan; penulisan `prefs.txt` atomik. Media dimatikan juga menyembunyikan batang equalizer.
- Berkas: `pockyraa.py`, `INVENTARIS.md`.
- Pengujian: sintaks; logika preferensi, tab, dan pil dengan GTK tiruan. Tampilan belum diuji.
- Status: menunggu uji pengguna.

### P16 | 2026-12-31 | pockyraa-gaya-kartu.patch
- Permintaan: tab Gaya lebih ringkas dan premium: dua kartu sejajar, sakelar dengan status miring, animasi. Patch A dari dua tahap.
- Perubahan: komponen `_ease`, `_card`, `_switch`, `_toggle_row`; tema jadi bulatan warna, posisi jadi pilihan bersegmen, modul dan layar penuh jadi sakelar; penanda tab meluncur. Loop 30 fps hanya selama animasi. Patch B (tab lain) belum dikerjakan.
- Berkas: `pockyraa.py`, `INVENTARIS.md`.
- Pengujian: sintaks, callback dan hitbox dengan Cairo tiruan. Tampilan dan CPU belum diuji.
- Status: menunggu uji pengguna.

### P17 | 2026-12-31 | pockyraa-tinggi-dan-huruf.patch
- Permintaan: tab Gaya tanpa gulir; huruf island lebih kecil atau bisa diatur.
- Perubahan: batas tinggi panel 620 (mengikuti layar); Modul jadi tiga kolom; pengaturan ukuran huruf (kunci `font`: kecil/sedang/besar, bawaan kecil). Daftar tugas yang sangat panjang masih bisa digulir.
- Berkas: `pockyraa.py`, `INVENTARIS.md`.
- Pengujian: sintaks dan logika dengan GTK/Cairo tiruan. Tampilan belum diuji.
- Status: menunggu uji pengguna. Patch B (tab lain) belum dikerjakan.

### P18 | 2026-12-31 | pockyraa-kartu-semua-tab.patch
- Permintaan: Patch B, gaya kartu untuk Beranda, Jadwal, Fokus, Catatan, dan Alat.
- Perubahan: `_draw_in_card` membungkus tiap bagian; judul beraksen; `_draw_touch_feedback` memberi sorotan hover dan klik.
- Berkas: `pockyraa.py`, `INVENTARIS.md`.
- Pengujian: sintaks, tinggi tab, dan hitbox dengan GTK/Cairo tiruan. Tampilan belum diuji.
- Status: menunggu uji pengguna.

### P19 | 2027-01-01 | pockyraa-folder-rumah.patch
- Permintaan: terminal yang dibuka dari island, dock, dan menu selalu berada di `~/pockyraa`.
- Perubahan: ketiga program pindah ke folder rumah saat mulai; sebelumnya folder kerja pemanggil (installer di folder repo) ikut diwariskan.
- Berkas: `pockyraa.py`, `pockyraa_dock.py`, `pockyraa_menu.py`, `INVENTARIS.md`.
- Pengujian: sintaks. Belum diuji di perangkat.
- Status: menunggu uji pengguna.
