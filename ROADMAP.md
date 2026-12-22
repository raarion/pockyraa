# Rencana PockyRaa v2

Urut prioritas. Tiap fase bisa dirilis sendiri.

## Fase 0: v1.1, keamanan & keandalan
- [ ] Password Wi-Fi saat ini masuk ke argumen `nmcli` (terlihat di daftar proses). Pakai D-Bus NetworkManager atau `nmcli --ask` lewat stdin.
- [ ] Single-instance bawaan untuk pulau dan dock (`Gtk.Application`, seperti menu).
- [ ] Ganti `pkill` pada toggle dock dengan pesan D-Bus.
- [ ] Penulisan atomik untuk semua berkas data (menu sudah punya `atomic_write`).
- [ ] Log berkas dengan rotasi; sekarang keluaran dibuang saat berjalan di latar.
- [ ] Sapaan "Raa" tertanam di kode: jadikan nama pengguna yang bisa diatur.
- [ ] Samakan versi (menu `2.0.0`, header `v1.0`); satu sumber versi, tag rilis, SHA256 untuk installer.

## Fase 1: fondasi kode
- [ ] Pecah tiga berkas besar (±2.000 sampai 3.500 baris) menjadi paket `pockyraa/{core,island,menu,dock,services}`.
- [ ] Satukan kode kembar: detach, spawn, path, tema, pembacaan `.desktop`.
- [ ] Satu `config.toml` di `~/.config/pockyraa`, data di `~/.local/share`, dengan migrasi dari v1.
- [ ] Pindahkan tugas & catatan dari `~/.cache` (folder yang boleh dihapus kapan saja).
- [ ] pytest untuk jadwal sholat, Hijriyah, kalkulator, parser config; ruff + shellcheck di GitHub Actions; uji asap dengan Xvfb.

## Fase 2: performa & platform
- [ ] Daftar jendela berbasis event (libwnck) menggantikan pemanggilan `xprop` berulang.
- [ ] PipeWire/PulseAudio, MPRIS, NetworkManager, BlueZ lewat D-Bus.
- [ ] Ukur RAM/CPU idle dan jadikan target rilis.
- [ ] Bersihkan API GDK usang; dukungan multi-monitor dan HiDPI.
- [ ] Kajian Wayland (gtk-layer-shell).

## Fase 3: fitur
- [ ] Jendela pengaturan terpadu dan wizard pertama kali.
- [ ] Notifikasi desktop di pulau, pengingat sholat & minum, timer fokus.
- [ ] Lokasi sholat: cari kota, metode hitung, koreksi menit.
- [ ] Tema & aksesori Poko sebagai berkas yang bisa dibagikan.
- [ ] Sistem plugin widget.
- [ ] i18n (Indonesia, Inggris) dan aksesibilitas keyboard.

## Fase 4: distribusi
- [ ] Paket `.deb` + repo APT (Releases / Pages), perintah `pockyraa doctor` dan `pockyraa update` dengan rollback.
- [ ] CONTRIBUTING, template issue, CHANGELOG, video demo.
