# Performa PockyRaa (baseline tahap awal)

Versi Python 3 + GTK 3 sesudah patch hemat CPU (P10). Diukur 30 Desember 2026 pukul 15:39-15:40 dengan `tools/ukur.py`, 60 detik per skenario.

## Kondisi pengukuran (penting)

- Linux Mint 22.3 XFCE, kernel 7.0.0-28, AMD A6-7310 (4 inti), RAM 1,6 GB.
- **Sebuah widget desktop buatan sendiri (Python 3 + GTK 3) aktif selama semua pengukuran**, termasuk skenario `tanpa`.
- Widget itu diukur terpisah oleh pengguna: RAM sekitar 69,4 MiB (relatif stabil), CPU rata-rata 33,5% (berubah-ubah selama berjalan).
- Angka widget **tidak termasuk** dalam total PockyRaa di bawah, tetapi memengaruhi Xorg, xfwm4, dan sumber daya yang tersisa.
- Label commit di laporan mentah (`bf6e5f9`) lebih lama daripada kode yang diukur, karena P10 belum di-commit saat itu.

## Hasil

CPU terhadap satu inti, termasuk perintah luar. Memori = PSS.

| Skenario | CPU PockyRaa | PSS PockyRaa | CPU Xorg | CPU xfwm4 |
|---|---|---|---|---|
| tanpa (PockyRaa mati) | - | - | 42,75% | 1,26% |
| diam | 2,99% | 80,2 MB | 43,54% | 1,55% |
| musik | 6,19% | 76,1 MB | 54,46% | 5,98% |
| island | 10,04% | 80,2 MB | 58,70% | 2,67% |
| dock | 25,07% | 83,6 MB | 67,24% | 4,74% |
| menu | 34,10% | 122,9 MB | 57,27% | 5,44% |

## Cara membaca

- Saat diam, Xorg hanya naik sekitar 0,8 poin dibanding `tanpa`. Beban dasar Xorg berasal dari hal lain di desktop. Berapa bagian widget belum dipastikan, karena belum ada pengukuran dengan widget mati.
- Kenaikan Xorg pada skenario `musik` juga mencakup pemutar medianya.

## Yang belum beres

- Skenario dock masih sekitar 25%; memperkecil area gambar tidak banyak membantu. Perlu profil fungsi gambar.
- PSS pada pengukuran pertama (sekitar 40 MB) berbeda jauh dari sekarang (sekitar 80 MB). Dugaan: sebagian memori saat itu ada di swap, yang belum dicatat alat ukur.
- Xorg tanpa PockyRaa belum diukur dalam keadaan widget mati.

## Mengulang

```bash
python3 tools/ukur.py --skenario tanpa   # PockyRaa dimatikan dulu
python3 tools/ukur.py                    # PockyRaa berjalan
```

Bandingkan hanya pengukuran dengan kondisi desktop yang sama, dan tulis kondisinya.
