"""Tahap 4 — Panel Gold provinsi x periode x indikator.

Aturan satu nilai per sel (komponen pembersihan) diwarisi dari deret utama Sprint 1 (`src/silver/deret.py`):
- snapshot: seri BPS memakai snapshot terbaru (sudah diputuskan saat menyusun Silver, reports/snapshot-bps.csv);
- rincian: indikator = deret utama, yaitu baris `total`, atau rincian yang ditetapkan di DERET (konfigurasi);
  rincian lain tetap di Silver dan tidak masuk panel;
- berkas: bila satu sel punya beberapa berkas, URUTAN_BERKAS (lalu jalur terurut) memilih satu;
- periode: periode disimpan apa adanya (tahun, semester, bulan); tidak ada perataan ke tahunan di Gold.
Sisa sel ganda sesudah aturan itu membuat pipeline berhenti, bukan dipilih diam-diam.

Panel memuat grid lengkap: sel terisi beserta sel kosong dari grid Sprint 1 (status_sel = kategori sel
kosong), supaya kelengkapan terlihat di Gold. Penanda anomali Sprint 1 (outlier, patahan, galat input)
ikut sebagai kolom `penanda`; nilainya tidak diubah. Nilai asli dipertahankan; kolom turunan (bila ada)
ditulis sebagai kolom terpisah oleh `GOLD_TURUNAN` di konfigurasi.

Keluaran: data/gold/panel.parquet (panjang), data/gold/panel_lebar.parquet (satu kolom per indikator),
reports/panel-gold.md.
"""
import pandas as pd

from src import konfigurasi as K
from src import wilayah as W
from src.laporan import ROOT, catat, tabel_md, tulis
from src.silver import deret

GOLD = ROOT / "data" / "gold"
KOLOM = ["sumber", "indikator", "seri_kode", "rincian", "wilayah_kode", "nama_wilayah", "periode", "jenis_periode", "nilai",
         "satuan", "sdg_kode", "batas_bawah", "batas_atas", "status_sel", "penanda", "rujukan_tahun", "proyeksi", "_berkas_raw", "_sha256_raw"]
STATUS = ("terisi", "missing", "tidak_diterbitkan", "belum_ada", "batas_lama")


def _jenis(per):
    p = str(per)
    return "tahun" if len(p) == 4 else "semester" if "-S" in p else "triwulan" if "-Q" in p else "bulan"


def terisi(silver):
    lab = deret.berlabel(silver)
    lab = lab[lab["wilayah_kode"] != W.INDONESIA].copy()
    lab["indikator"] = lab["seri_kode"]
    lab["seri_kode"] = lab["indikator"].map(deret.dasar)
    # rincian deret JUMLAH ditulis apa adanya ('jumlah'): jumlah semua rincian satu berkas (lihat deret.py)
    ganda = lab[lab.duplicated(["indikator", "wilayah_kode", "periode"], keep=False)]
    if len(ganda):
        raise SystemExit(f"Gold: {len(ganda)} sel panel masih ganda sesudah aturan sel; lihat src/silver/deret.py")
    lab["status_sel"] = "terisi"
    return lab


def kosong():
    path_grid1 = ROOT / "reports" / "grid-sel-kosong.csv"
    path_grid2 = ROOT / "reports" / "profil" / "grid_panel.csv"
    
    if path_grid1.exists():
        g = pd.read_csv(path_grid1, dtype={"periode": str})
        g = g[g["tingkat"] == "provinsi"].rename(columns={"seri_kode": "indikator", "kategori": "status_sel"})
    elif path_grid2.exists():
        g = pd.read_csv(path_grid2, dtype={"tahun": str})
        g = g.rename(columns={"tahun": "periode", "status": "status_sel", "seri_kode": "indikator"})
    else:
        print("[GOLD] Peringatan: File grid sel kosong tidak ditemukan. Melewati penggabungan sel kosong.")
        return pd.DataFrame()

    g["seri_kode"] = g["indikator"].map(deret.dasar)
    g["rincian"] = g["indikator"].map(lambda x: x.split(" [", 1)[1][:-1] if " [" in x else "total")
    g["nilai"] = float("nan")
    
    g["sumber"] = "bps"
    g["sdg_kode"] = g["seri_kode"].map({k: s.get("sdg", "0") for k, s in K.SERI.items()}).fillna("0")
    g["batas_bawah"] = float("nan")
    g["batas_atas"] = float("nan")
    g["proyeksi"] = False
    return g


def penanda():
    # Cek dua kemungkinan lokasi file anomali
    path_anomali1 = ROOT / "reports" / "anomali.csv"
    path_anomali2 = ROOT / "reports" / "profil" / "anomali_berkategori.csv"
    
    if path_anomali1.exists() and path_anomali1.stat().st_size > 1:
        a = pd.read_csv(path_anomali1, dtype={"periode": str})
    elif path_anomali2.exists() and path_anomali2.stat().st_size > 1:
        a = pd.read_csv(path_anomali2, dtype={"periode": str})
        # Pastikan nama kolom sesuai (kategori/metode)
        if "kategori" not in a.columns and "metode" in a.columns:
            a = a.rename(columns={"metode": "kategori"})
    else:
        # Kalau file tidak ada, jangan crash. Beri peringatan dan kembalikan kosong.
        print("[GOLD] Peringatan: File anomali tidak ditemukan. Kolom penanda akan dikosongkan.")
        return {}

    if a.empty:
        return {}
        
    # Ambil nama kolom kategori yang tersedia
    kolom_kat = "kategori" if "kategori" in a.columns else "metode" if "metode" in a.columns else None
    if not kolom_kat:
        return {}

    # Kembalikan dictionary untuk mapping
    return {(r.seri_kode, int(r.wilayah_kode), str(r.periode)): getattr(r, kolom_kat) 
            for r in a.itertuples() if not pd.isna(r.wilayah_kode)}


def turunan(panel):
    """Kolom turunan opsional (GOLD_TURUNAN: {nama: (indikator, fungsi(nilai) -> nilai)}); nilai asli tetap."""
    for nama, (ind, f) in getattr(K, "GOLD_TURUNAN", {}).items():
        panel[nama] = panel["nilai"].where(panel["indikator"] == ind).map(f)
    return panel



def jalankan(silver):
    print("[PANEL] Memulai pembentukan panel dari Silver...")

    # 1. Ambil data terisi dari Silver
    isi = terisi(silver).copy()

    # Standarisasi tipe kunci
    isi["wilayah_kode"] = pd.to_numeric(
        isi["wilayah_kode"], errors="raise"
    ).astype(int)
    isi["periode"] = isi["periode"].astype(str)

    kunci = ["indikator", "wilayah_kode", "periode"]

    # 2. Pastikan data terisi tidak memiliki duplikasi
    if isi.duplicated(subset=kunci).any():
        raise ValueError(
            "[PANEL] GAGAL: Ditemukan duplikasi pada data terisi."
        )

    # 3. Ambil grid sel kosong
    kos = kosong()

    if not kos.empty:
        kos = kos.copy()
        kos["wilayah_kode"] = pd.to_numeric(
            kos["wilayah_kode"], errors="raise"
        ).astype(int)
        kos["periode"] = kos["periode"].astype(str)

        # Grid tidak boleh memiliki duplikasi internal
        if kos.duplicated(subset=kunci).any():
            raise ValueError(
                "[PANEL] GAGAL: Grid sel kosong memiliki duplikasi."
            )

        # Hilangkan hanya sel grid yang sudah terisi di Silver
        kunci_isi = isi[kunci].drop_duplicates()

        kos = kos.merge(
            kunci_isi.assign(_sudah_terisi=True),
            on=kunci,
            how="left"
        )

        jumlah_tumpang_tindih = int(
            kos["_sudah_terisi"].notna().sum()
        )

        kos = kos[kos["_sudah_terisi"].isna()].drop(
            columns="_sudah_terisi"
        )

        print(
            f"[PANEL] Sel grid yang bertumpang tindih: "
            f"{jumlah_tumpang_tindih}"
        )

    # 4. Gabungkan data terisi dan sel kosong
    p = pd.concat([isi, kos], ignore_index=True)

    # 5. Lengkapi kolom yang diperlukan
    if "sumber" not in p.columns:
        p["sumber"] = "bps"
    else:
        p["sumber"] = p["sumber"].fillna("bps")

    p["nama_wilayah"] = p["wilayah_kode"].map(W.NAMA)
    p["jenis_periode"] = p["periode"].map(_jenis)

    satuan = {
        k: s["satuan"] for k, s in K.SERI.items()
    }
    p["satuan"] = p["seri_kode"].map(satuan)

    tanda = penanda()

    p["penanda"] = [
        tanda.get((i, int(w), str(per)))
        for i, w, per in zip(
            p["indikator"],
            p["wilayah_kode"],
            p["periode"]
        )
    ]

    # 6. Lengkapi kolom tambahan
    for c in KOLOM:
        if c not in p.columns:
            p[c] = None

    for c in ("rujukan_tahun", "_berkas_raw", "_sha256_raw"):
        if c not in p.columns:
            p[c] = None

    # 7. Pastikan seluruh kunci panel unik
    if p.duplicated(subset=kunci).any():
        contoh = p.loc[
            p.duplicated(subset=kunci, keep=False), kunci
        ].head(10)

        raise ValueError(
            "[PANEL] GAGAL: Kunci panel tidak unik.\n"
            + contoh.to_string(index=False)
        )

    # 8. Susun kolom dan urutkan data
    p = turunan(p)

    ekstra = list(getattr(K, "GOLD_TURUNAN", {}))

    p = p[KOLOM + ekstra].sort_values(
        ["indikator", "periode", "wilayah_kode"]
    ).reset_index(drop=True)

    p["wilayah_kode"] = p["wilayah_kode"].astype(int)

    p["rujukan_tahun"] = pd.to_numeric(
        p["rujukan_tahun"],
        errors="coerce"
    ).astype("float64")

    # 9. Simpan panel
    GOLD.mkdir(parents=True, exist_ok=True)

    p.to_parquet(
        GOLD / "panel.parquet",
        index=False
    )

    lebar = (
        p[p["status_sel"] == "terisi"]
        .pivot_table(
            index=[
                "wilayah_kode",
                "nama_wilayah",
                "jenis_periode",
                "periode"
            ],
            columns="indikator",
            values="nilai",
            aggfunc="first"
        )
        .reset_index()
    )

    lebar.columns.name = None

    lebar.to_parquet(
        GOLD / "panel_lebar.parquet",
        index=False
    )

    # 10. Buat ringkasan
    ringkas = (
        p.assign(t=p["status_sel"] == "terisi")
        .groupby(["indikator", "satuan"])
        .agg(
            periode=(
                "periode",
                lambda s: (
                    f"{s.min()}–{s.max()}"
                    if s.nunique() > 1 else s.min()
                )
            ),
            jumlah_periode=("periode", "nunique"),
            sel=("t", "size"),
            terisi=("t", "sum"),
            ditandai=(
                "penanda",
                lambda s: int(s.notna().sum())
            )
        )
        .reset_index()
    )

    status = (
        p.pivot_table(
            index="indikator",
            columns="status_sel",
            values="wilayah_kode",
            aggfunc="size",
            fill_value=0
        )
        .reset_index()
    )

    tidak_terpilih = (
        len(silver[silver["wilayah_kode"] != W.INDONESIA])
        - len(isi)
    )

    sel_kosong = int((p["status_sel"] != "terisi").sum())

    catat(
        seri_panel=int(p["indikator"].nunique()),
        baris_gold=len(p),
        sel_gold_terisi=len(isi),
        sel_gold_kosong=sel_kosong,
        silver_tidak_terpilih=int(tidak_terpilih),
        sel_gold_ditandai=int(p["penanda"].notna().sum()),
        kolom_panel_lebar=int(lebar.shape[1])
    )

    tulis(
        "panel-gold.md",
        "\n\n".join([
            "# Panel Gold provinsi x periode x indikator",
            "Dihasilkan melalui pipeline dari data Silver.",
            "## Ringkasan indikator",
            tabel_md(ringkas),
            "## Status sel",
            tabel_md(status),
            f"Total baris panel: {len(p):,}.",
            f"Sel terisi: {len(isi):,}.",
            f"Sel kosong: {sel_kosong:,}.",
            f"Silver tidak terpilih: {tidak_terpilih:,}.",
            "## Berkas keluaran",
            f"- panel.parquet: {len(p):,} baris.",
            f"- panel_lebar.parquet: {len(lebar):,} baris."
        ])
    )

    print(f"[PANEL] Baris panel: {len(p):,}")
    print(f"[PANEL] Sel terisi: {len(isi):,}")
    print(f"[PANEL] Sel kosong: {sel_kosong:,}")
    print("[PANEL] Kunci unik: LULUS")
    print("[PANEL] Panel berhasil disimpan.")

    return p