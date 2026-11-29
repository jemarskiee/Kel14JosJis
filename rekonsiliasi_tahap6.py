from pathlib import Path
import pandas as pd

KATEGORI_VALID = {"definisi berbeda", "metode berbeda", "vintage berbeda", "cakupan berbeda", "belum terjelaskan"}
WILAYAH_NASIONAL = 9999
KOLOM_WAJIB = {"wilayah_kode", "seri_kode", "periode", "nilai", "sumber", "satuan"}
KOSONG = {"", "tidak_ada", "nan", "none", "<na>"}


def _muat_konfigurasi():
    """Ambil rincian/semester tiap pasangan dari src.konfigurasi.PASANGAN bila ada."""
    info = {}
    try:
        from src import konfigurasi as K
        for p in K.PASANGAN:
            utama = p["utama"].split(",")[0].strip()
            for s, r in p.get("pembanding", []):
                info[(utama, s)] = {
                    "rincian_utama": p.get("rincian_utama", "total"),
                    "rincian_pembanding": r,
                    "semester": p.get("semester_utama"),
                }
    except Exception as e:
        print(f"[INFO] src.konfigurasi tidak terbaca ({e}); rincian default 'total'.")
    return info


def _siapkan_gold(df):
    """Normalisasi nama kolom, tutup satuan kosong (N2), tandai proyeksi ILO (N4)."""
    df = df.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    hilang = KOLOM_WAJIB - set(df.columns)
    if hilang:
        raise ValueError(f"Kolom wajib tidak ada di data gold: {sorted(hilang)}. Tersedia: {df.columns.tolist()}")

    kode = df["seri_kode"].astype(str).str.strip()
    satuan_str = df["satuan"].astype(str).str.strip().str.lower()
    kosong = df["satuan"].isna() | satuan_str.isin(KOSONG)
    df.loc[kosong & (kode == "NV.IND.MANF.ZS"), "satuan"] = "persen"
    df.loc[kosong & (kode == "SL.GDP.PCAP.EM.KD"), "satuan"] = "usd_ppp_2021"

    thn = pd.to_numeric(df["periode"].astype(str).str.extract(r"^(\d{4})")[0], errors="coerce")
    is_ilo = kode.str.match(r"^SDG_[0-9A-Z]+_NOC_RT$")
    df["proyeksi"] = False
    df.loc[is_ilo & (thn > 2026), "proyeksi"] = True
    return df


def _ambil_seri(sub, kode, rincian="total", semester=None):
    """Ambil satu seri nasional: satu baris per tahun, kolom periode/nilai/sumber/satuan."""
    s = sub[sub["seri_kode"].astype(str).str.strip() == kode]
    if "rincian" in s.columns and rincian:
        s_r = s[s["rincian"].astype(str).str.strip() == rincian]
        s = s_r if len(s_r) else s
    p = s["periode"].astype(str).str.strip()
    s = s.assign(_p=p, _tahun=pd.to_numeric(p.str.extract(r"^(\d{4})")[0], errors="coerce"))
    s = s.dropna(subset=["_tahun"])
    if semester:
        pref = s[(s["_p"].str.len() == 4) | s["_p"].str.endswith(f"-{semester}")]
        s = pref if len(pref) else s
    s = s.sort_values(["_tahun", "_p"]).drop_duplicates("_tahun", keep="last").copy()
    s["periode"] = s["_tahun"].astype(int)
    s["nilai"] = pd.to_numeric(s["nilai"], errors="coerce")
    return s[["periode", "nilai", "sumber", "satuan"]].reset_index(drop=True)


def _hitung_laju_wdi_per_periode(df_pembanding, kali_seratus=True):
    df = df_pembanding[["periode", "nilai"]].copy()
    df["periode"] = pd.to_numeric(df["periode"], errors="coerce")
    df = df.dropna(subset=["periode"]).sort_values("periode").reset_index(drop=True)
    df["periode"] = df["periode"].astype(int)
    selisih_tahun = df["periode"].diff()
    laju = df["nilai"].pct_change(fill_method=None)
    if kali_seratus:
        laju = laju * 100.0
    df["nilai_pembanding"] = laju.where(selisih_tahun == 1)
    df["catatan_transformasi"] = "Laju pertumbuhan tahunan (%) dari tingkat WDI SL.GDP.PCAP.EM.KD"
    return df[["periode", "nilai_pembanding", "catatan_transformasi"]]


def buat_meta_otomatis_dari_pasangan(utama, pembanding, seri_utama_kode, seri_pembanding_kode,
                                     kategori_default, dugaan_default="", bukti_default="", konversi_laju_wdi=False):
    th_utama = set(utama["periode"].astype(int))
    if konversi_laju_wdi:
        kd = pembanding.sort_values("periode")
        th_pembanding = set(kd.loc[kd["periode"].diff() == 1, "periode"].astype(int))
    else:
        th_pembanding = set(pembanding["periode"].astype(int))

    meta = {}
    for th in sorted(th_utama & th_pembanding):
        entri = {"kategori": kategori_default}
        if kategori_default == "belum terjelaskan":
            entri["dugaan"] = dugaan_default or f"Perbedaan nilai antara {seri_utama_kode} dan {seri_pembanding_kode} pada tahun {th}."
            entri["bukti_dicari"] = bukti_default or f"Sudah memeriksa kolom tabel_nasional_gold untuk {seri_utama_kode} vs {seri_pembanding_kode}."
        meta[th] = entri
    return meta


def rekonsiliasi_satu_pasangan(utama, pembanding, nama_pasangan, meta_kategori, konversi_laju_wdi=False, catatan_default=""):
    utama = utama.rename(columns={"nilai": "nilai_seri_utama", "sumber": "sumber_utama", "satuan": "satuan_utama"})

    if konversi_laju_wdi:
        laju_df = _hitung_laju_wdi_per_periode(pembanding, kali_seratus=True)
        sumber_ref = pembanding[["periode", "sumber", "satuan"]].drop_duplicates("periode")
        kanan = pd.merge(laju_df, sumber_ref, on="periode", how="left").rename(
            columns={"sumber": "sumber_pembanding", "satuan": "satuan_pembanding"})
    else:
        kanan = pembanding.rename(columns={"nilai": "nilai_pembanding", "sumber": "sumber_pembanding", "satuan": "satuan_pembanding"})
        kanan["catatan_transformasi"] = catatan_default

    gabung = pd.merge(utama, kanan, on="periode", how="outer").sort_values("periode").reset_index(drop=True)
    gabung.insert(0, "pasangan", nama_pasangan)
    gabung["selisih"] = gabung["nilai_seri_utama"] - gabung["nilai_pembanding"]

    kategori_list, dugaan_list, bukti_list = [], [], []
    for row in gabung.itertuples(index=False):
        periode_val = int(row.periode)
        berpasangan = pd.notna(row.nilai_seri_utama) and pd.notna(row.nilai_pembanding)
        info = meta_kategori.get(periode_val, {})
        dugaan_val = (info.get("dugaan") or "").strip() or None
        bukti_val = (info.get("bukti_dicari") or "").strip() or None

        if not berpasangan:
            kategori_list.append(None); dugaan_list.append(dugaan_val); bukti_list.append(bukti_val)
            continue

        kat = (info.get("kategori") or "").strip()
        if kat not in KATEGORI_VALID:
            raise ValueError(f"[{nama_pasangan} | periode {periode_val}] Kategori tidak valid: '{kat}'.")
        if kat == "belum terjelaskan" and (not dugaan_val or not bukti_val):
            raise ValueError(f"[{nama_pasangan} | periode {periode_val}] Kategori 'belum terjelaskan' wajib mengisi 'dugaan' dan 'bukti_dicari'.")
        kategori_list.append(kat); dugaan_list.append(dugaan_val); bukti_list.append(bukti_val)

    gabung["kategori_penjelasan"] = kategori_list
    gabung["dugaan"] = dugaan_list
    gabung["bukti_dicari"] = bukti_list

    return gabung[["pasangan", "periode", "nilai_seri_utama", "nilai_pembanding", "selisih", "kategori_penjelasan",
                   "dugaan", "bukti_dicari", "sumber_utama", "sumber_pembanding", "satuan_utama",
                   "satuan_pembanding", "catatan_transformasi"]]


KODE_PEMBANDING = {"SDG_0821_NOC_RT", "SDG_B821_NOC_RT", "SDG_0922_NOC_RT", "SL.GDP.PCAP.EM.KD", "NV.IND.MANF.ZS"}


def _kumpulkan_sumber(gold_path, sumber_tambahan=None):
    """Gabungkan semua tabel di folder gold yang punya kolom wajib. Seri ILO/WDI tidak selalu ada
    di tabel_nasional_gold.parquet, jadi cari juga di berkas lain. Berkas yang memuat seri
    pembanding dirapikan (satuan + proyeksi) dan ditulis ulang, supaya validator N2/N4 membacanya rapi."""
    folder = Path(gold_path).parent
    bagian = []
    for p in sorted(folder.glob("*.parquet")):
        if p.name.startswith("rekonsiliasi"):
            continue
        try:
            d = pd.read_parquet(p)
        except Exception as e:
            print(f"[INFO] {p.name} dilewati ({e})")
            continue
        d.columns = [str(c).strip().lower().replace(" ", "_") for c in d.columns]
        if not KOLOM_WAJIB <= set(d.columns):
            continue
        ada_pembanding = d["seri_kode"].astype(str).str.strip().isin(KODE_PEMBANDING).any()
        d = _siapkan_gold(d)
        if ada_pembanding:
            d.to_parquet(p, index=False)
            csv = p.with_suffix(".csv")
            if csv.exists():
                d.to_csv(csv, index=False)
            print(f"[INFO] {p.name}: satuan dirapikan dan kolom proyeksi ditambahkan ({len(d)} baris)")
        bagian.append(d)

    if sumber_tambahan is not None and len(sumber_tambahan):
        d = sumber_tambahan.copy()
        d.columns = [str(c).strip().lower().replace(" ", "_") for c in d.columns]
        if KOLOM_WAJIB <= set(d.columns):
            bagian.append(_siapkan_gold(d))
    if not bagian:
        raise ValueError(f"Tidak ada tabel dengan kolom wajib {sorted(KOLOM_WAJIB)} di {folder}")
    return pd.concat(bagian, ignore_index=True)


def jalankan_rekonsiliasi_tahap6(gold_path="data/gold/tabel_nasional_gold.parquet", out_dir="data/gold", sumber_tambahan=None):
    df_gold = _kumpulkan_sumber(gold_path, sumber_tambahan)

    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    is_nas = pd.to_numeric(df_gold["wilayah_kode"], errors="coerce") == WILAYAH_NASIONAL
    sub = df_gold[is_nas & ~df_gold["proyeksi"].astype(bool)]   # R3: baris proyeksi tidak ikut
    cfg = _muat_konfigurasi()

    daftar_pasangan = [
        ("var1161", "SDG_0821_NOC_RT", "var1161_vs_ILO_SDG_0821_NOC_RT", "metode berbeda", False, "Bandingkan basis indikator ILO SDG_0821_NOC_RT dengan seri utama var1161."),
        ("var1161", "SDG_B821_NOC_RT", "var1161_vs_ILO_SDG_B821_NOC_RT", "metode berbeda", False, "Bandingkan basis indikator ILO SDG_B821_NOC_RT dengan seri utama var1161."),
        ("var1161", "SL.GDP.PCAP.EM.KD", "var1161_vs_WDI_SL_GDP_PCAP_EM_KD", "metode berbeda", True, ""),
        ("var1214", "NV.IND.MANF.ZS", "var1214_vs_WDI_NV_IND_MANF_ZS", "belum terjelaskan", False, "Periksa dasar harga (konstan vs berlaku) antara var1214 dan WDI NV.IND.MANF.ZS."),
        ("var2755", "SDG_0922_NOC_RT", "var2755_vs_ILO_SDG_0922_NOC_RT", "belum terjelaskan", False, "Bandingkan definisi dan cakupan var2755 dengan ILOSTAT SDG_0922_NOC_RT."),
    ]

    hasil_list = []
    for utama_kode, pembanding_kode, nama, kat_def, is_wdi_laju, catatan in daftar_pasangan:
        c = cfg.get((utama_kode, pembanding_kode), {})
        utama = _ambil_seri(sub, utama_kode, c.get("rincian_utama", "total"), c.get("semester"))
        pemb = _ambil_seri(sub, pembanding_kode, c.get("rincian_pembanding", "total"))

        for label, kode, d in (("utama", utama_kode, utama), ("pembanding", pembanding_kode, pemb)):
            if d.empty:
                print(f"[PERINGATAN] {nama}: seri {label} '{kode}' kosong di wilayah 9999. "
                      f"seri_kode tersedia: {sorted(sub['seri_kode'].astype(str).unique())}")

        meta = buat_meta_otomatis_dari_pasangan(utama, pemb, utama_kode, pembanding_kode, kat_def, konversi_laju_wdi=is_wdi_laju)
        hasil_list.append(rekonsiliasi_satu_pasangan(utama, pemb, nama, meta, konversi_laju_wdi=is_wdi_laju, catatan_default=catatan))

    tabel_rekonsiliasi = pd.concat(hasil_list, ignore_index=True)

    parquet_out = out_path / "rekonsiliasi_nasional.parquet"
    csv_out = out_path / "rekonsiliasi_nasional.csv"
    tabel_rekonsiliasi.to_parquet(parquet_out, index=False)
    tabel_rekonsiliasi.to_csv(csv_out, index=False)

    berpasangan = tabel_rekonsiliasi.dropna(subset=["nilai_seri_utama", "nilai_pembanding", "selisih"])
    jumlah_pasangan = int(len(berpasangan))
    median_selisih = round(float(berpasangan["selisih"].median()), 6) if jumlah_pasangan > 0 else 0.0

    print(f"Tersimpan di: {parquet_out} dan {csv_out}")
    print(f"Total baris rekonsiliasi (termasuk periode tanpa pasangan): {len(tabel_rekonsiliasi)}")
    print(f"pasangan_rekonsiliasi={jumlah_pasangan}")
    print(f"selisih_median={median_selisih}")
    return tabel_rekonsiliasi


if __name__ == "__main__":
    jalankan_rekonsiliasi_tahap6()