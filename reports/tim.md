# Laporan tim — Kelompok 14, kasus 14 (Produktivitas tenaga kerja dan industri)

Satu dokumen bersama, enam bagian. Angka dapat ditarik ulang dari `data/silver`, `data/gold`, dan `log-keputusan.csv` yang sudah di-*commit*.

## 1. Ringkasan
**Kasus:** 14 (Produktivitas tenaga kerja dan industri).
**Seri yang ditangani:** `var1161` (SDG 8.2.1), `var1344` (SDG 2.3.1a), `var1214` (SDG 9.2.1), `var2755` (SDG 9.2.2), serta pembanding dari ILOSTAT dan WDI.
**Temuan utama:** Kualitas data BPS sangat baik dari sisi konsistensi (0 revisi antar-snapshot, 0 konflik format CSV/JSON). Namun, terdapat tantangan pada kelengkapan panel di mana 36 sel kosong (dominan karena provinsi pemekaran baru) serta 149 nilai ekstrem yang terkonfirmasi sebagai *outlier asli* (bukan galat input) akibat karakteristik ekonomi daerah.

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
| **Celah Panel (Missing)** | 36 sel | Memisahkan sel `belum_berdiri` (137), `belum_terbit` (12), dan `kosong` (24). Sel kosong dibiarkan, tidak diimputasi. | Imputasi dari provinsi induk, interpolasi. | K-011 s/d K-015 |
| **Anomali / Outlier** | 149 baris | Dikategorikan 100% sebagai `outlier_asli` (kondisi ekonomi), ditandai tanpa diubah nilainya. | Menghapus data ekstrem, menganggapnya galat. | K-026 / K-030 |
| **Patahan Seri** | 0 baris | Tidak ada lonjakan serentak antarprovinsi yang memenuhi kriteria *robust z-score* (MAD). | Menganggap guncangan COVID-19 (2020) sebagai patahan. | K-031 / K-033 |
| **Duplikasi Snapshot/Format** | 1.623 baris | Angka sama persis dianggap salinan sah (`sama_bukan_duplikat_salah`). | Menghapus salah satu snapshot tanpa pengecekan. | K-024 / K-029 |
| **Konflik Nilai** | 0 baris | Tidak ditemukan beda nilai antara CSV dan JSON pada hari yang sama. | Memilih salah satu format secara buta. | K-025 / K-032 |
| **Format & Katalog** | 1.623 baris | Melengkapi satuan yang kosong di BPS (Persen/Rupiah). Memperbaiki nama SDG B821. | Membiarkan satuan kosong (NaN). | K-002, K-020 |

## 4. Integrasi dan rekonsiliasi
- **Selisih & Penjelasan:** Seri BPS dibandingkan dengan seri pembanding (seperti ILOSTAT `SDG_0821` dan WDI `SL.GDP.PCAP.EM.KD`). WDI berupa *tingkat* (dolar PPP) harus dihitung lajunya terlebih dahulu untuk dibandingkan dengan `var1161` (yang sudah berupa laju persen). Perbedaan granularitas (BPS per provinsi, WDI/ILO per nasional) serta *vintage* data menjadi penjelas utama selisih nilai.
- **Analisis Revisi:** Arsip WDI dan ILO dari dua snapshot tidak menunjukkan revisi signifikan. Angka ILO tahun 2027 dikategorikan sebagai *proyeksi* dan dikeluarkan dari rekonsiliasi Tahap 6 (Log: K-027).

## 5. Validasi dan reproduksibilitas
- **Skema Validasi:** Data yang dimuat ke Silver telah lolos uji skema (`python -m src.common.skema`) dengan memastikan tipe data (integer untuk wilayah, float untuk nilai) dan tidak ada kolom yang hilang.
- **Waktu Pipeline & Reproduksi:** *Tertunda.* Uji coba *clone* dari repositori bersih dan pengukuran waktu `python pipeline.py` belum dapat diselesaikan karena anggota penanggung jawab (Reproduksi & Demo) sedang sakit.

### Keterkaitan Pipeline dan Aturan Gold
Untuk menjawab validasi bahwa aturan pemilihan benar-benar dieksekusi oleh pipeline, saat `python pipeline.py` dijalankan, fungsi `terapkan_aturan_gold` di `src/gold/pemilihan.py` dipanggil secara eksplisit di dalam `src/gold/__init__.py`. 

Fungsi tersebut mencetak log eksekusi ke terminal secara *real-time* (terverifikasi dari output pipeline):
```text
[GOLD] Baris awal Silver: 1621
[GOLD] Dampak Aturan Periode: 0 baris dibuang (hanya pertahankan resolusi tahunan).
[GOLD] Dampak Aturan Rincian: 0 baris dibuang (hanya pertahankan rincian total).
[GOLD] Dampak Aturan Snapshot: 0 baris dibuang (hanya pertahankan snapshot terbaru).
[GOLD] Baris akhir terpilih ke Gold: 1621

## 6. Pembagian kerja
| Anggota | NIM | Komponen | Tugas sampingan | Bagian laporan yang ditulis |
| :--- | :--- | :--- | :--- | :--- |
| **Salsabila Nazwa Putri** | 124450002 | Penjaga Data & Evaluasi (Ekstraksi) | - | Data dan lineage |
| **Yollanda Agustina** | 124450024 | Reproduksi & Demo (Integrasi) | Uji clone dari nol dan rekam video demo (sedang sakit) | Integrasi dan rekonsiliasi |
| **Suci Aulia ** | 124450034 | Analis Utama (Profil & Pembersihan) | Resolusi konflik log & metrik | Masalah data dan penanganannya, Validasi |
| **Indah Khairunnisa** | 124450077 | Integrator (Transformasi & panel) | - | - |
| **Jeremi Marolop Partogi Situmorang** | 124450111 | Koordinator (Validasi & dokumentasi) | - | Ringkasan & Pembagian kerja |
## Data dan lineage

### Perbandingan SQL dengan JSON mentah
Menyimpan respons JSON mentah sebagai dokumen mempertahankan struktur asli respons API/sumber (berguna untuk arsip mentah), tetapi memiliki kelemahan untuk analitik dan rekonsiliasi: skema bisa tidak seragam antar-respons, tipe data sering perlu konversi berulang, serta rawan duplikasi entitas jika tidak divalidasi. Tabel relasional SQL dengan PRIMARY KEY dan tipe kolom tegas (TEXT, INTEGER, REAL) mencegah baris duplikat pada kunci komposit (sumber, seri_kode, wilayah_kode, periode, jenis_periode, rincian pada Silver dan gold_panel_provinsi), mempermudah join/agregasi panel wilayah dan periode, serta mendukung pemeriksaan selisih pada tabel rekonsiliasi secara deterministik.

### Alasan pemilihan basis data
Kami memilih **SQLite** (data/sql/kasus14.db) yang digenerasi otomatis oleh pipeline.py dari skrip DDL sql/schema_kasus14.sql. SQLite tidak memerlukan layanan server terpisah sehingga mudah dijalankan ulang oleh seluruh anggota tim dan pemeriksa pada lingkungan kerja yang berbeda, sambil tetap menegakkan integritas kunci primer dan memudahkan kueri verifikasi jumlah baris serta rekonsiliasi data produktivitas tenaga kerja dan industri.
