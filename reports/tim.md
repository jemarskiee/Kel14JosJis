# Laporan tim — Kelompok 14, kasus 14 (Produktivitas tenaga kerja dan industri)

Satu dokumen bersama, enam bagian. Angka dapat ditarik ulang dari `data/silver`, `data/gold`, dan `log-keputusan.csv` yang sudah di-*commit*.

## 1. Ringkasan
**Kasus:** 14 (Produktivitas tenaga kerja dan industri).
**Seri yang ditangani:** `var1161` (SDG 8.2.1), `var1344` (SDG 2.3.1a), `var1214` (SDG 9.2.1), `var2755` (SDG 9.2.2), serta pembanding dari ILOSTAT dan WDI.
**Temuan utama:** Kualitas data BPS sangat baik dari sisi konsistensi (0 revisi antar-snapshot, 0 konflik format CSV/JSON). Namun, terdapat tantangan pada kelengkapan panel di mana 173 sel bukan terisi dari 1.748 sel panel (137 belum berdiri, 12 belum terbit, 24 kosong; dominan karena provinsi pemekaran baru) serta 149 nilai ekstrem yang terkonfirmasi sebagai *outlier asli* (bukan galat input) akibat karakteristik ekonomi daerah.

## 2. Data dan lineage
- **Sumber dan format:** Data BPS diekstraksi dari 10 berkas (5 CSV dan 5 JSON) dari dua snapshot (17 dan 20 Oktober 2026). Data pembanding berasal dari 12 berkas WDI, ILOSTAT, dan metadata.
- **Lineage:** Setiap baris dipetakan dengan `_berkas_raw` (jalur file) dan `_sha256_raw` (hash validasi integritas) untuk memastikan data yang masuk ke Silver adalah data yang sah dari sumber.
- **Hasil tarik ulang API (Snapshot):** Perbandingan snapshot 17 dan 20 Oktober pada seri `var2755` (280 pasangan provinsi-periode) menunjukkan **0 perubahan** (identik). Tidak ada revisi data BPS dalam rentang waktu tersebut.

### Skema SQL dan Perbandingan dengan JSON Mentah
Kami membangun skema DDL SQL pada file `sql/schema_kasus14.sql` yang memuat tabel untuk Silver (`silver_indikator`), panel Gold (`gold_panel_provinsi`), tabel nasional (`gold_tabel_nasional`), dan tabel rekonsiliasi. Masing-masing tabel diberi kunci primer (Primary Key) komposit dan tipe data yang tegas (TEXT, INTEGER, REAL) untuk menjamin integritas data.

**Mengapa memilih SQL dibanding JSON Mentah?**
Menyimpan JSON mentah sebagai dokumen memang bagus untuk arsip (mempertahankan struktur asli API), namun JSON tidak memiliki skema yang seragam, tipe data yang tegas, dan rawan duplikasi. Dengan basis data SQL (DuckDB/SQLite), kami dapat melakukan kueri relasional, memvalidasi jumlah baris secara deterministik, dan mencegah data ganda pada kunci unik.

**Alasan Pilihan Basis Data:**
Kami memilih **SQLite** (data/sql/kasus14.db) yang digenerasi otomatis oleh `pipeline.py` dari skrip DDL `sql/schema_kasus14.sql`. SQLite tidak memerlukan layanan server terpisah sehingga mudah dijalankan ulang oleh seluruh anggota tim, sambil tetap menegakkan integritas kunci primer.

**Bukti Kesamaan Jumlah Baris (SQL vs Parquet):**
Dari eksekusi `pipeline.py`, pemuatan ke SQL berjalan sukses dan jumlah barisnya identik dengan file Parquet (telah diverifikasi):
- Silver: SQL (`silver_indikator`) = 1621 baris | Parquet = 1621 baris.
- Gold Panel: SQL (`gold_panel_provinsi`) = 1748 baris | Parquet = 1748 baris.
- Tabel Nasional: SQL (`gold_tabel_nasional`) = 204 baris | Parquet = 204 baris.
## 3. Masalah data dan penanganannya
| Masalah | Jumlah Terdampak | Keputusan | Alternatif Ditolak | Log ID |
| :--- | :--- | :--- | :--- | :--- |
| **Celah Panel (Missing)** | 173 sel | Memisahkan sel `belum_berdiri` (137), `belum_terbit` (12), dan `kosong` (24). Sel kosong dibiarkan, tidak diimputasi. | Imputasi dari provinsi induk, interpolasi. | K-011 s/d K-015 |
| **Anomali / Outlier** | 149 baris | Dikategorikan 100% sebagai `outlier_asli` (kondisi ekonomi), ditandai tanpa diubah nilainya. | Menghapus data ekstrem, menganggapnya galat. | K-026 / K-030 |
| **Patahan Seri** | 0 baris | Tidak ada lonjakan serentak antarprovinsi yang memenuhi kriteria *robust z-score* (MAD). | Menganggap guncangan COVID-19 (2020) sebagai patahan. | K-033 |
| **Duplikasi Snapshot/Format** | 1.623 baris (dampak di log; Silver akhir 1.621) | Angka sama persis dianggap salinan sah (`sama_bukan_duplikat_salah`). | Menghapus salah satu snapshot tanpa pengecekan. | K-024 / K-031 |
| **Konflik Nilai** | 0 baris | Tidak ditemukan beda nilai antara CSV dan JSON pada hari yang sama. | Memilih salah satu format secara buta. | K-025 / K-032 |
| **Format & Katalog** | 1.623 baris (dampak di log; Silver akhir 1.621) | Melengkapi satuan yang kosong di BPS (Persen/Rupiah). Memperbaiki nama SDG B821. | Membiarkan satuan kosong (NaN). | K-002, K-020 |

## 4. Integrasi dan rekonsiliasi
- **Selisih & Penjelasan:** Seri BPS dibandingkan dengan seri pembanding (seperti ILOSTAT `SDG_0821` dan WDI `SL.GDP.PCAP.EM.KD`). WDI berupa *tingkat* (dolar PPP) harus dihitung lajunya terlebih dahulu untuk dibandingkan dengan `var1161` (yang sudah berupa laju persen). Perbedaan granularitas (BPS per provinsi, WDI/ILO per nasional) serta *vintage* data menjadi penjelas utama selisih nilai.
- **Hasil rekonsiliasi:** `data/gold/rekonsiliasi_nasional.csv` memuat 158 baris untuk 5 pasangan. Sebanyak 65 baris punya selisih (median bertanda 0,2426; median mutlak 0,6817), dikategorikan 'metode berbeda' (45) dan 'belum terjelaskan' (20). Dari 93 baris tanpa selisih, 91 tidak punya nilai seri BPS (tahun tidak beririsan dengan seri BPS) dan 3 tidak punya nilai pembanding (dapat tumpang tindih dengan yang pertama).
- **Analisis Revisi:** WDI dan ILO hanya tersedia pada satu snapshot (20 Oktober 2026), sehingga revisi antar-snapshot tidak dapat dinilai untuk keduanya. Analisis arsip WDI (tahap 7) dan perbandingan pandas vs DuckDB/Dask belum dikerjakan (tidak ada `src/skala` di repositori); ini dicatat sebagai keterbatasan. Angka ILO tahun 2027 dikategorikan sebagai *proyeksi* dan dikeluarkan dari rekonsiliasi Tahap 6 (Log: K-027).

## 5. Validasi dan reproduksibilitas
- **Skema Validasi:** Data yang dimuat ke Silver telah lolos uji skema (`python -m src.common.skema`) dengan memastikan tipe data (integer untuk wilayah, float untuk nilai) dan tidak ada kolom yang hilang.
- **Hasil validasi otomatis:** 32 aturan, 32 lolos (`python pipeline.py`, laporan di `reports/validasi.md`, metrik di `results/124450111/metrics.json`).

| Kelompok | Aturan | Memeriksa |
| :--- | :--- | :--- |
| Silver (13) | A1, B1-B3, C1-C2, D1-D3, E1-E2, F1-F2 | kolom wajib, kunci unik, sel kosong, nilai numerik, satu satuan per seri dan rincian, rentang nilai per satuan (persen 0-100, laju -50 sampai 50, tingkat positif), kode wilayah, format periode, penanda proyeksi ILO |
| Panel Gold (8) | G0-G7 | kolom panel, kunci unik, satu satuan per indikator, pasangan satu-satu dengan Silver, nilai dan sidik sama dengan Silver, status sel sah, rentang wajar, 38 provinsi |
| Tabel nasional (5) | N1-N5 | kunci unik, satuan terisi dan satu per seri, rentang per seri, penanda proyeksi ILO, 46 baris BPS cocok dengan Silver |
| Rekonsiliasi (6) | R0-R5 | berkas dan kolom wajib, kategori sah, selisih sama dengan nilai utama dikurangi nilai pembanding, ILO setelah 2026 tanpa selisih, lima pasangan lengkap, pembanding WDI untuk var1161 berupa laju |

- **Reproduksi dari klon bersih:** `main` (commit e674b5d), diuji 6 Desember 2026 pukul 18.02 WIB di Windows, Python 3.13. `python unduh_data.py --kasus 14` menghasilkan 24 berkas yang cocok dengan MANIFEST. `python pipeline.py` selesai dalam 11,66 detik tanpa galat (hanya waktu pipeline; pemasangan pustaka memakai cache lokal dan tidak diukur). Pemeriksa skema lolos (1.621 baris, 4 seri, 39 wilayah, 4 berkas sumber). Jumlah baris SQLite sama dengan Parquet (silver 1.621, panel 1.748, tabel nasional 204). Isi enam berkas Parquet hasil pipeline sama dengan yang di-commit setelah baris dan kolom diurutkan, tetapi git menandainya berubah (byte berbeda; penyebabnya belum diselidiki).
- **Perintah reproduksi:** `python unduh_data.py --kasus 14`, lalu `python pipeline.py`, lalu `python -m src.common.skema data/silver/silver.parquet`.
- **Keterbatasan:** (1) Aturan F1 lolos hampa karena Silver hanya berisi seri BPS; proyeksi ILO diperiksa di N4 dan R3. (2) Aturan memeriksa konsistensi dan kewajaran, bukan kebenaran substansi. (3) Batas laju -50 sampai 50 dan batas proyeksi 2026 buatan sendiri, bukan standar sumber (K-029, K-039). (4) Validasi ditulis dengan pandas, tidak memakai pandera atau Great Expectations. (5) Tahap 7 (arsip WDI) belum dikerjakan.

### Keterkaitan Pipeline dan Aturan Gold
Untuk menjawab validasi bahwa aturan pemilihan benar-benar dieksekusi oleh pipeline, saat `python pipeline.py` dijalankan, fungsi `terapkan_aturan_gold` di `src/gold/pemilihan.py` dipanggil secara eksplisit di dalam `src/gold/__init__.py`. 

Fungsi tersebut mencetak log eksekusi ke terminal secara *real-time* (terverifikasi dari output pipeline):
```text
[GOLD] Baris awal Silver: 1621
[GOLD] Dampak Aturan Periode: 0 baris dibuang (hanya pertahankan resolusi tahunan).
[GOLD] Dampak Aturan Rincian: 0 baris dibuang (hanya pertahankan rincian total).
[GOLD] Dampak Aturan Snapshot: 0 baris dibuang (hanya pertahankan snapshot terbaru).
[GOLD] Baris akhir terpilih ke Gold: 1621
```

## 6. Pembagian kerja
| Anggota | NIM | Komponen | Tugas sampingan | Bagian laporan (bahan dari anggota) |
| :--- | :--- | :--- | :--- | :--- |
| **Salsabila Nazwa Putri** | 124450002 | Ekstraksi dan lineage | Penjaga Data & Evaluasi | Data dan lineage |
| **Yollanda Agustina** | 124450024 | Integrasi, penyimpanan, dan skala | Reproduksi & Demo | Integrasi dan rekonsiliasi |
| **Suci Aulia** | 124450034 | Profil dan pembersihan | Analis Utama | Masalah data dan penanganannya |
| **Indah Khairunnisa** | 124450077 | Transformasi dan panel | Integrator | Satuan dan katalog seri (K-001 s/d K-009, K-019 s/d K-023) |
| **Jeremi Marolop Partogi Situmorang** | 124450111 | Validasi dan dokumentasi | Koordinator | Penyusun laporan; Ringkasan, Validasi dan reproduksibilitas, Pembagian kerja |

Laporan ini disusun koordinator dari hasil kerja anggota (log keputusan, laporan individu, keluaran pipeline, dan metrik), sesuai arahan pembimbing.
