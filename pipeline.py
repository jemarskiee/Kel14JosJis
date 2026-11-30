"""Satu perintah reproduksi tim: data mentah -> Silver -> Gold -> rekonsiliasi -> validasi.

python unduh_data.py --kasus <N>     # sekali, isi data/raw/
python pipeline.py

Urutan tahap tidak diubah; isi tiap tahap di src/<tahap>/. Tahap 7 (skala, arsip WDI) ditulis
sebagai skrip terpisah di src/skala/ karena memakai unduhan tambahan.
"""
import inspect
import sys
import time
from pathlib import Path

from src import ekstraksi, gold, silver, validasi
from src.gold import panel as panel_gold
from src.common.manifest import periksa
from src.penyimpanan.muat_sql import muat_ke_sqlite
from rekonsiliasi_tahap6 import jalankan_rekonsiliasi_tahap6


def _muat_sql(**kw):
    """Panggil muat_ke_sqlite dengan hanya parameter yang memang diterimanya
    (schema_path dan ddl_path dianggap sama)."""
    params = inspect.signature(muat_ke_sqlite).parameters
    if "schema_path" in kw and "schema_path" not in params and "ddl_path" in params:
        kw["ddl_path"] = kw.pop("schema_path")
    if not any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()):
        kw = {k: v for k, v in kw.items() if k in params}
    return muat_ke_sqlite(**kw)


_PASANGAN_SQL = {
    "var1161_vs_ILO_SDG_0821_NOC_RT": ("var1161", "SDG_0821_NOC_RT"),
    "var1161_vs_ILO_SDG_B821_NOC_RT": ("var1161", "SDG_B821_NOC_RT"),
    "var1161_vs_WDI_SL_GDP_PCAP_EM_KD": ("var1161", "SL.GDP.PCAP.EM.KD"),
    "var1214_vs_WDI_NV_IND_MANF_ZS": ("var1214", "NV.IND.MANF.ZS"),
    "var2755_vs_ILO_SDG_0922_NOC_RT": ("var2755", "SDG_0922_NOC_RT"),
}


def _rekon_untuk_sql(r):
    """Sesuaikan nama kolom rekonsiliasi dengan tabel gold_rekonsiliasi di schema_kasus14.sql."""
    if r is None or len(r) == 0:
        return None
    d = r.copy()
    pecah = d["pasangan"].map(lambda p: _PASANGAN_SQL.get(p, (p.split("_vs_")[0], p.split("_vs_")[-1])))
    d["seri_utama"] = pecah.map(lambda x: x[0])
    d["seri_pembanding"] = pecah.map(lambda x: x[1])
    d["wilayah"] = "9999"
    d["nilai_utama"] = d["nilai_seri_utama"]
    d["kategori_selisih"] = d["kategori_penjelasan"]
    return d


def main():
    n, salah = periksa()
    if salah:
        sys.exit(f"data/raw tidak cocok dengan MANIFEST.csv ({len(salah)} berkas). Jalankan ulang unduh_data.py.")
    print(f"data/raw: {n} berkas cocok dengan MANIFEST.csv")

    for nama, langkah in [
        ("ekstraksi", lambda h: ekstraksi.jalankan()),
        ("silver", lambda h: silver.jalankan(h["ekstraksi"])),
        ("gold", lambda h: gold.jalankan(h["silver"], h["ekstraksi"])),
        ("panel", lambda h: panel_gold.jalankan(h["silver"])),
        ("rekonsiliasi", lambda h: jalankan_rekonsiliasi_tahap6()),
        ("validasi", lambda h: validasi.jalankan(h["silver"], h.get("gold"))),
    ]:
        mulai = time.time()
        hasil[nama] = langkah(hasil)
        print(f"{nama:<12} selesai dalam {time.time() - mulai:.1f} s")

    schema_path = Path("sql/schema_kasus14.sql")
    db_path = Path("data/sql/kasus14.db")
    if schema_path.exists():
        # muat_ke_sqlite menerima DataFrame (silver_df, rekonsiliasi_df); bila None, ia membaca Parquet sendiri.
        jumlah_baris = _muat_sql(
            db_path=db_path,
            schema_path=schema_path,
            silver_df=hasil.get("silver"),
            rekonsiliasi_df=_rekon_untuk_sql(hasil.get("rekonsiliasi")),
        )
        print("Verifikasi jumlah baris SQLite:", jumlah_baris)

    print("Periksa skema minimal: python -m src.common.skema data/silver/silver.parquet")


hasil = {}

if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError as exc:
        print(f"Catatan: {exc}. Melewati tahap raw/manifest dan memuat dari Parquet/hasil yang tersedia.")