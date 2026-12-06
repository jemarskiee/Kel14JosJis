# AI_LOG — Kelompok 14

Satu baris per pemakaian AI yang bermakna (ChatGPT, Claude, Copilot, Bravais, dan sejenisnya).
Ringkas dan jujur; transkrip penuh tidak diminta. Yang dinilai bukan "pakai AI atau tidak",
melainkan "mengerti atau tidak" — isi kolom terakhir dengan apa yang Anda ubah dari keluarannya.

| Tanggal | Siapa (NIM) | Alat | Untuk apa | Apa yang diubah dari keluarannya |
|---|---|---|---|---|
| 2026-11-08 | 124450034 | Claude | Membantu membuat kerangka awal pembaca data ekstraksi (Tahap 1). | Menyesuaikan fungsi `jalankan()` agar bisa membaca file CSV dan JSON BPS secara otomatis, serta mengekstrak metadata `_berkas_raw` dan `_sha256_raw`. |
| 2026-11-19 | 124450034 | Claude | Membantu analisis statistik deskriptif dan deteksi anomali awal (Tahap 2). | Menyesuaikan perhitungan IQR dan *z-score* pada skrip profil, memastikan batas wajar nilai untuk `var1161` (laju) dan `var1344` (rupiah) tidak salah tafsir. |
| 2026-11-22 | 124450111 | Deepseek | kerangka aturan validasi Silver (src/validasi) | koreksi daftar kode wilayah Papua dari data Silver, ganti nama laporan jadi validasi.md |
| 2026-11-22 | 124450111 | Claude | skrip profil Silver | cocokkan angka kamus dengan output profil, cek judul var1214 di manifest_asal.json |
| 2026-11-22 | 124450034 | Claude | Menganalisis *missing data* dan membedakan sel kosong pada grid provinsi (Tahap 3). | Memisahkan sel kosong menjadi `belum_berdiri`, `belum_terbit` (Papua 2022-2024), dan `missing` asli. Mengoreksi logika agar tidak menghitung `belum_terbit` sebagai *missing*. |
| 2026-11-22 | 124450034 | Claude | Membuat klasifikasi anomali (outlier asli vs patahan seri vs galat input). | Menyesuaikan logika *robust z-score* (MAD) untuk mendeteksi patahan seri. Dari 149 anomali, terbukti 100% adalah `outlier_asli` (0 patahan, 0 galat). |
| 2026-11-29 | 124450077 | ChatGPT | Meninjau pembentukan Panel Gold provinsi dan integrasinya ke `pipeline.py` | Memeriksa pemanggilan fungsi pembentukan panel, menyesuaikan implementasi dengan struktur pipeline, dan menguji hasil pembentukan panel |
| 2026-11-28 | 124450034 | Claude | Membantu implementasi aturan pemilihan Gold (snapshot, rincian, periode) dan perbaikan error DuckDB/Silver. | Menambahkan fungsi `terapkan_aturan_gold` yang mencetak jumlah baris ditolak, menyinkronkan pemanggilan di `__init__.py`, dan memastikan pipeline berjalan tanpa error (lolos 32/32 validasi). |
| 2026-11-30 | 124450034 | Claude | Membantu menyelaraskan deskripsi aturan periode di `log-keputusan.csv` dan `reports/tim.md` dengan output kode `src/gold/pemilihan.py`. | Menyesuaikan teks laporan agar persis dengan output terminal `[GOLD] Dampak Aturan Periode: 0 baris dibuang...` dan memastikan logika filter tahunan terdokumentasi. |
| 2026-11-30 | 124450077 | ChatGPT | Membantu pengujian ulang pipeline di branch `main`, pemeriksaan database SQLite, rekonsiliasi, dan validasi | Menjalankan pengujian secara mandiri, memeriksa hasil pembentukan Silver dan Gold, memastikan 32/32 aturan validasi lolos, serta memverifikasi jumlah baris SQLite |
| 2026-11-30 | 124450034 | Claude | Menyusun dokumentasi alasan pemilihan SQL (vs JSON mentah) di `reports/tim.md` dan memverifikasi kesamaan jumlah baris SQL vs Parquet. | Menjalankan skrip perbandingan DuckDB vs Pandas, memastikan angka baris cocok (Silver: 1621, Gold: 1748, Nasional: 204), dan merapikan narasi laporan. |