# Rekonsiliasi Tabel Nasional Gold – Backlog 23

## 1. Tujuan

Rekonsiliasi dilakukan untuk memeriksa kesesuaian angka seri utama BPS dengan seri pembanding dari ILOSTAT dan World Bank (WDI). Pemeriksaan dilakukan berdasarkan periode yang tersedia secara bersamaan pada masing-masing sumber.

Laporan ini menjelaskan aturan pemilihan data nasional, transformasi seri pembanding, hasil perbandingan angka, perbedaan yang ditemukan, serta keterlacakan sumber data pada tabel nasional Gold.

## 2. Aturan Pemilihan Data Nasional

Pemilihan data nasional disesuaikan dengan karakteristik dan kode wilayah pada masing-masing sumber.

1. **BPS (seri utama):** memilih baris dengan `wilayah_kode = 9999` sebagai data nasional Indonesia.
2. **ILOSTAT (seri pembanding):** memilih data dengan `REF_AREA = IDN` sebagai kode wilayah Indonesia.
3. **World Bank/WDI (seri pembanding):** memilih data dengan `countryiso3code = IDN` sebagai kode negara Indonesia.

Berdasarkan pemeriksaan tabel nasional Gold, data BPS yang digunakan memiliki kode wilayah `9999` yang menunjukkan Indonesia. Dengan demikian, data nasional diperoleh langsung dari baris Indonesia dan tidak memerlukan agregasi dari data provinsi.

Apabila suatu seri tidak memiliki baris nasional, agregasi provinsi hanya dapat dilakukan jika tersedia dasar metodologi dan bobot yang sesuai. Jika tidak tersedia, seri tersebut dinyatakan tidak memiliki padanan nasional. Agregasi tidak dilakukan tanpa dasar perhitungan yang dapat dipertanggungjawabkan.

Tabel nasional Gold menyimpan informasi keterlacakan melalui kolom `sumber`, `_berkas_raw`, dan `_sha256_raw`. Kolom `wilayah` juga menunjukkan kode wilayah yang digunakan. Informasi tersebut membantu menelusuri sumber dan berkas asal setiap angka.

## 3. Ringkasan Periode Irisan

Berdasarkan keluaran rekonsiliasi terbaru, terdapat lima pasangan seri yang diperiksa.

| Seri utama | Seri pembanding | Periode irisan | Jumlah tahun |
|---|---|---:|---:|
| `var1161` | `SDG_0821_NOC_RT` | 2011–2025 | 15 |
| `var1161` | `SDG_B821_NOC_RT` | 2011–2025 | 15 |
| `var1161` | `SL.GDP.PCAP.EM.KD` (pertumbuhan tahunan hasil transformasi) | 2011–2025 | 15 |
| `var1214` | `NV.IND.MANF.ZS` | 2010–2023 | 14 |
| `var2755` | `SDG_0922_NOC_RT` | 2018–2023 | 6 |

Jumlah keseluruhan pasangan pengamatan yang dapat dibandingkan adalah 65. Berkas rekonsiliasi juga memuat periode di luar irisan, yaitu periode ketika hanya salah satu sumber yang memiliki nilai.

## 4. Hasil Perbandingan Angka

### 4.1 `var1161` dengan `SDG_0821_NOC_RT` dan `SDG_B821_NOC_RT`

Kedua seri ILOSTAT digunakan sebagai pembanding pertumbuhan produktivitas tenaga kerja. Berdasarkan keluaran rekonsiliasi, nilai kedua seri ILOSTAT tercatat sama untuk seluruh 15 periode irisan.

| Tahun | Nilai BPS | ILO `SDG_0821_NOC_RT` | ILO `SDG_B821_NOC_RT` | Selisih BPS - ILO |
|---:|---:|---:|---:|---:|
| 2011 | 6.950 | 3.513 | 3.513 | 3.437 |
| 2012 | 1.230 | 2.883 | 2.883 | -1.653 |
| 2013 | 5.320 | 4.860 | 4.860 | 0.460 |
| 2014 | 3.300 | 3.402 | 3.402 | -0.102 |
| 2015 | 4.700 | 4.018 | 4.018 | 0.682 |
| 2016 | 1.830 | 3.820 | 3.820 | -1.990 |
| 2017 | 2.800 | 2.557 | 2.557 | 0.243 |
| 2018 | 0.790 | 3.013 | 3.013 | -2.223 |
| 2019 | 3.000 | 1.959 | 1.959 | 1.041 |
| 2020 | -1.840 | -1.350 | -1.350 | -0.490 |
| 2021 | 1.650 | 4.537 | 4.537 | -2.887 |
| 2022 | 2.000 | 1.930 | 1.930 | 0.070 |
| 2023 | 1.630 | 2.189 | 2.189 | -0.559 |
| 2024 | 1.550 | 3.663 | 3.663 | -2.113 |
| 2025 | 3.750 | 3.434 | 3.434 | 0.316 |

Kategori penjelasan pada hasil rekonsiliasi adalah `metode berbeda`. Walaupun kedua seri ILOSTAT menghasilkan nilai yang sama, terdapat selisih antara angka BPS dan ILOSTAT pada periode yang dibandingkan.

### 4.2 `var1161` dengan `SL.GDP.PCAP.EM.KD`

Seri WDI `SL.GDP.PCAP.EM.KD` pada awalnya merupakan data tingkat GDP per orang bekerja dalam USD PPP konstan 2021. Agar dapat dibandingkan dengan `var1161` yang berupa laju pertumbuhan, nilai tingkat WDI ditransformasikan menjadi laju pertumbuhan tahunan.

| Tahun | Nilai BPS | Pertumbuhan tahunan WDI | Selisih BPS - WDI |
|---:|---:|---:|---:|
| 2011 | 6.950 | 3.514 | 3.436 |
| 2012 | 1.230 | 2.882 | -1.652 |
| 2013 | 5.320 | 4.860 | 0.460 |
| 2014 | 3.300 | 3.403 | -0.103 |
| 2015 | 4.700 | 4.018 | 0.682 |
| 2016 | 1.830 | 3.819 | -1.989 |
| 2017 | 2.800 | 2.557 | 0.243 |
| 2018 | 0.790 | 3.013 | -2.223 |
| 2019 | 3.000 | 1.958 | 1.042 |
| 2020 | -1.840 | -1.348 | -0.492 |
| 2021 | 1.650 | 4.536 | -2.886 |
| 2022 | 2.000 | 1.931 | 0.069 |
| 2023 | 1.630 | 2.188 | -0.558 |
| 2024 | 1.550 | 3.665 | -2.115 |
| 2025 | 3.750 | 3.678 | 0.072 |

Transformasi dilakukan dengan menghitung persentase perubahan nilai WDI dari tahun sebelumnya menggunakan rumus:

\[
g_t = \left(\frac{X_t-X_{t-1}}{X_{t-1}}\right)\times 100\%
\]

Dengan transformasi tersebut, kedua seri sama-sama dinyatakan sebagai laju pertumbuhan tahunan. Hasilnya dapat dibandingkan secara numerik, tetapi perbedaan sumber dan metode penghitungan tetap perlu diperhatikan.

### 4.3 `var1214` dengan `NV.IND.MANF.ZS`

Pasangan ini digunakan untuk membandingkan proporsi nilai tambah manufaktur terhadap PDB.

| Tahun | Nilai BPS | Nilai WDI | Selisih BPS - WDI |
|---:|---:|---:|---:|
| 2010 | 22.040 | 22.039 | 0.001 |
| 2011 | 22.060 | 21.761 | 0.299 |
| 2012 | 21.970 | 21.451 | 0.519 |
| 2013 | 21.720 | 21.029 | 0.691 |
| 2014 | 21.650 | 21.075 | 0.575 |
| 2015 | 21.540 | 20.986 | 0.554 |
| 2016 | 21.380 | 20.523 | 0.857 |
| 2017 | 21.220 | 20.160 | 1.060 |
| 2018 | 21.040 | 19.863 | 1.177 |
| 2019 | 20.790 | 19.704 | 1.086 |
| 2020 | 20.610 | 19.866 | 0.744 |
| 2021 | 20.550 | 19.243 | 1.307 |
| 2022 | 20.470 | 18.336 | 2.134 |
| 2023 | 20.390 | 18.667 | 1.723 |

Kategori pada keluaran rekonsiliasi adalah `belum terjelaskan`. Walaupun kedua seri menggunakan satuan persentase, nilai yang dihasilkan berbeda pada periode irisan. Penyebab spesifik perbedaan tersebut belum dapat dipastikan berdasarkan bukti yang tersedia.

### 4.4 `var2755` dengan `SDG_0922_NOC_RT`

Pasangan ini digunakan untuk membandingkan proporsi tenaga kerja sektor manufaktur.

| Tahun | Nilai BPS | Nilai ILOSTAT | Selisih BPS - ILOSTAT |
|---:|---:|---:|---:|
| 2018 | 14.680 | 14.391 | 0.289 |
| 2019 | 14.910 | 14.383 | 0.527 |
| 2020 | 13.610 | 13.779 | -0.169 |
| 2021 | 14.270 | 13.918 | 0.352 |
| 2022 | 14.170 | 13.966 | 0.204 |
| 2023 | 13.830 | 13.698 | 0.132 |

Kategori pada keluaran rekonsiliasi adalah `belum terjelaskan`. Nilai BPS lebih tinggi pada lima dari enam tahun pengamatan, sedangkan pada 2020 nilai ILOSTAT lebih tinggi.

*Catatan: seluruh nilai ditampilkan hingga tiga angka desimal. Selisih dihitung dari nilai asli sebelum pembulatan.*

## 5. Analisis Perbedaan

1. **`var1161` dengan `SDG_0821_NOC_RT` dan `SDG_B821_NOC_RT`:** kedua seri ILOSTAT menghasilkan nilai yang sama pada seluruh periode yang diperiksa, tetapi selisih terhadap BPS tetap terlihat. Hasil rekonsiliasi mengategorikannya sebagai `metode berbeda`. Perbedaan sumber, cakupan, dan metode penyusunan indikator perlu diperhatikan ketika menafsirkan selisih tersebut.

2. **`var1161` dengan `SL.GDP.PCAP.EM.KD`:** seri WDI telah ditransformasikan dari nilai tingkat GDP per orang bekerja menjadi pertumbuhan tahunan. Transformasi ini membuat bentuk satuannya lebih sesuai untuk dibandingkan dengan seri BPS. Namun, perbedaan sumber dan metode penghitungan masih dapat menyebabkan nilai pertumbuhan yang berbeda.

3. **`var1214` dengan `NV.IND.MANF.ZS`:** kedua seri memiliki satuan persentase, tetapi nilai yang dihasilkan berbeda pada periode irisan. Hasil rekonsiliasi masih mengategorikan perbedaannya sebagai `belum terjelaskan`. Metadata lebih lanjut diperlukan untuk memastikan apakah terdapat perbedaan cakupan, klasifikasi industri, atau metode penghitungan.

4. **`var2755` dengan `SDG_0922_NOC_RT`:** perbedaan nilai juga masih dikategorikan `belum terjelaskan`. Perbedaan sumber, cakupan tenaga kerja, klasifikasi aktivitas ekonomi, dan tahun referensi merupakan hal yang perlu diperiksa lebih lanjut, tetapi belum dapat ditetapkan sebagai penyebab pasti berdasarkan keluaran yang tersedia.

## 6. Kesimpulan

Tabel nasional Gold menggabungkan seri utama BPS dengan seri pembanding dari ILOSTAT dan WDI menggunakan aturan pemilihan data nasional yang disesuaikan dengan masing-masing sumber. Hasil rekonsiliasi terbaru memuat lima pasangan perbandingan dengan total 65 pasangan pengamatan pada periode irisan.

Pada pasangan `var1161` dengan WDI `SL.GDP.PCAP.EM.KD`, nilai tingkat GDP per orang bekerja telah ditransformasikan menjadi pertumbuhan tahunan agar lebih sesuai untuk dibandingkan dengan seri utama BPS. Sementara itu, pasangan `var1161` dengan dua seri ILOSTAT menunjukkan nilai pembanding yang sama pada periode yang diperiksa.

Pasangan `var1214` dengan `NV.IND.MANF.ZS` dan `var2755` dengan `SDG_0922_NOC_RT` masih memiliki perbedaan yang belum dapat dijelaskan secara spesifik berdasarkan bukti yang tersedia. Oleh karena itu, selisih angka tidak langsung menunjukkan kesalahan salah satu sumber, tetapi perlu ditafsirkan dengan memperhatikan definisi, sumber, dan metode penghitungan setiap indikator.

## 7. Sumber Data dan Keterlacakan

Sumber yang digunakan dalam penyusunan laporan:

- **Tabel nasional Gold:** `data/gold/tabel_nasional_gold.parquet`.
- **Hasil rekonsiliasi terbaru:** `data/gold/rekonsiliasi_nasional.csv` dan `data/gold/rekonsiliasi_nasional.parquet`.
- **Metadata ILOSTAT:** direktori `data/raw/ilostat/2026-10-20/dsd/`.
- **Metadata WDI:** direktori `data/raw/wdi/2026-10-20/metadata/`.
- **Data dan metadata BPS:** berkas pada direktori `data/raw/bps/`.
- **Aturan kode wilayah:** `src/wilayah.py`.

Berkas rekonsiliasi menyimpan informasi pasangan indikator, periode, nilai seri utama, nilai pembanding, selisih, kategori penjelasan, dugaan, bukti yang dicari, sumber, satuan, dan catatan transformasi. Informasi tersebut digunakan untuk menelusuri proses perbandingan dan menjelaskan hasil rekonsiliasi.

Setiap angka pada tabel nasional Gold dilengkapi informasi melalui kolom `sumber`, `_berkas_raw`, dan `_sha256_raw`. Kolom `wilayah` juga menunjukkan kode wilayah yang digunakan, yaitu `9999` untuk Indonesia pada data BPS. Dengan demikian, sumber dan berkas asal angka dapat ditelusuri melalui informasi yang tersedia pada tabel.

Laporan ini menggunakan keluaran pipeline terbaru. Penjelasan penyebab perbedaan dibatasi pada informasi yang tersedia dan tidak menetapkan penyebab spesifik apabila belum didukung bukti.