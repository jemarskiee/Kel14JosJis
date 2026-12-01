# Kasus 14: Produktivitas Tenaga Kerja dan Industri

Repositori tim **Kelompok 14** (*Capstone Data Wrangling: Indikator SDG Indonesia dari Banyak Sumber*, Program Studi Sains Data ITERA, pembimbing **Ardika Satria**) untuk **Kasus 14 — Produktivitas tenaga kerja dan industri** (C. Gender dan ketenagakerjaan; **SDG 2, 8, dan 9**).

## Pertanyaan yang Dijawab
- Bagaimana dinamika produktivitas tenaga kerja dan kinerja industri di Indonesia antarprovinsi serta antarperiode berdasarkan data BPS?
- Bagaimana konsistensi laju pertumbuhan dan nilai indikator antarprovinsi dibandingkan dengan angka nasional serta pembanding internasional (ILOSTAT dan World Bank WDI)?
- Apa saja perbedaan satuan, definisi, struktur ukuran (termasuk pemisahan ukuran ganda pada nilai tambah manufaktur), serta patahan/anomali seri yang perlu ditangani dalam pipeline?

## Sumber Data
- **Seri Utama BPS:**
  - `var1161` (2011–2025)
  - `var1344` (2015–2023)
  - `var1214` (2010–2023)
  - `var2755` (2018–2025)
- **Pembanding Nasional:**
  - **ILOSTAT:** `SDG_0821_NOC_RT` (2000–2027), `SDG_B821_NOC_RT` (2000–2027), `SDG_0922_NOC_RT` (2000–2023)
  - **World Bank WDI:** `SL.GDP.PCAP.EM.KD` (1991–2025), `NV.IND.MANF.ZS` (1983–2025)

## Alur Pipeline (Bronze → Silver → Gold → SQL → Rekonsiliasi)
1. **Bronze (`data/raw/`):** Pengunduhan paket kasus melalui `python unduh_data.py --kasus 14` dengan verifikasi `sha256` terhadap `data/raw/MANIFEST.csv` (folder `data/raw/` tidak di-commit).
2. **Silver (`data/silver/silver.parquet`):** Pembersihan, pemisahan ukuran ganda pada nilai tambah manufaktur, standardisasi satuan (laju, rupiah, proporsi), serta validasi skema melalui `python -m src.common.skema data/silver/silver.parquet`.
3. **Gold (`data/gold/`):** Pembentukan tabel panel provinsi × periode × indikator (`panel.parquet`, `panel_lebar.parquet`), tabel nasional, dan pencatatan keputusan di `log-keputusan.csv`.
4. **SQL & Rekonsiliasi:** Kueri/penyimpanan analitik berbasis SQL serta rekonsiliasi terhadap ILOSTAT dan WDI (`data/gold/rekonsiliasi_nasional.csv`, `data/gold/rekonsiliasi_nasional.parquet`, dan berkas pada `reports/`).

## Temuan Utama
- **Rekonsiliasi `var1161` dengan ILOSTAT & WDI:** Perbandingan laju seri utama BPS `var1161` (2011–2025) terhadap `ILO_SDG_0821_NOC_RT`, `ILO_SDG_B821_NOC_RT`, serta laju pertumbuhan tahunan turunan `WDI_SL_GDP_PCAP_EM_KD` (`usd_ppp_2021`) tercatat sebagai **`metode berbeda`** dengan selisih yang berubah tiap tahun (termasuk kontraksi negatif pada 2020 dan selisih kecil `+0,072` poin persentase terhadap WDI pada 2025).
- **Selisih Persentase Industri & Ketenagakerjaan (`var1214` & `var2755`):** Pasangan `var1214_vs_WDI_NV_IND_MANF_ZS` (2010–2023) menunjukkan selisih `+0,001` hingga `+2,134` poin persentase (perlu verifikasi dasar harga konstan vs berlaku), sedangkan `var2755_vs_ILO_SDG_0922_NOC_RT` (2018–2023) menunjukkan selisih `-0,169` hingga `+0,527` poin persentase; keduanya masih tercatat **`belum terjelaskan`** dan memerlukan pengecekan lanjutan atas definisi serta cakupan.
- **Rentang Periode & Ketersediaan Data:** Seri pembanding ILOSTAT dan WDI mencakup rentang tahun yang lebih luas (hingga awal 1980-an/1990-an dan proyeksi/data hingga 2026–2027) dibanding irisan tahun seri BPS, sehingga sebagian baris pada awal/akhir periode hanya memiliki nilai pada salah satu sumber.

## Struktur Folder
- `src/` — modul ekstraksi, pembersihan, transformasi, validasi skema, dan pipeline.
- `data/silver/` — keluaran tahap Silver (`silver.parquet`).
- `data/gold/` — tabel panel, tabel nasional, dan rekonsiliasi (`panel.parquet`, `panel_lebar.parquet`, `rekonsiliasi_nasional.csv`, `rekonsiliasi_nasional.parquet`, dll.).
- `reports/` — laporan tim (`reports/tim.md`), laporan individu (`reports/individu/<nim>.md`), dan berkas profil/rekonsiliasi.
- `docs/` — dokumentasi dan daftar seri (`docs/seri.csv`, kamus data).
- `AI_LOG.md` — log penggunaan AI per anggota beserta NIM dan catatan perubahan keluaran.
- `log-keputusan.csv` — log keputusan data wrangling dan rekonsiliasi.
- `pipeline.py` — skrip utama reproduksi alur sampai Silver dan Gold.

## Anggota Tim
- SALSABILA NAZWA PUTRI
- Yollanda Agustina
- SUCI AULIA
- Indah Khairunnisa
- JEREMI MAROLOP PARTOGI SITUMORANG

## Dokumentasi & Log
- Laporan Tim: [reports/tim.md](reports/tim.md)
- Laporan Individu: `reports/individu/<nim>.md`
- Log AI: [AI_LOG.md](AI_LOG.md)
- Log Keputusan: [log-keputusan.csv](log-keputusan.csv)

## Cara menjalankan ulang

```bash
git clone <url-repo-tim> && cd <nama-repo>
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python unduh_data.py --kasus 14
python pipeline.py
python -m src.common.skema data/silver/silver.parquet
