import re
import pandas as pd
from pathlib import Path
from src import konfigurasi as K
from src import wilayah as W
from src.laporan import ROOT, catat, tabel_md, tulis

KODE_WDI = {"NV.IND.MANF.ZS": "persen", "SL.GDP.PCAP.EM.KD": "usd_ppp_2021"}
RE_ILO = re.compile(r"(SDG_[0-9A-Z]+_NOC_RT)")


def _ke_df(obj):
    """Ubah isi satu berkas mentah (DataFrame / list / dict) jadi DataFrame datar."""
    if isinstance(obj, pd.DataFrame):
        return obj
    if isinstance(obj, dict):
        for k in ("data", "rows", "records", "items"):
            if k in obj:
                return _ke_df(obj[k])
        return pd.json_normalize([obj])
    if isinstance(obj, (list, tuple)):
        if len(obj) == 2 and isinstance(obj[1], list):      # format API Bank Dunia: [meta, baris]
            obj = obj[1]
        if obj and isinstance(obj[0], dict):
            return pd.json_normalize(list(obj))
        return pd.DataFrame(list(obj))
    return None


def _kolom(df, kandidat):
    peta = {str(c).lower(): c for c in df.columns}
    for k in kandidat:
        if k in peta:
            return peta[k]
    return None


def baris_pembanding(mentah):
    """Seri pembanding WDI dan ILO (Indonesia, tahunan) dari data mentah, bentuk panjang."""
    if not isinstance(mentah, dict):
        print("   [INFO] data mentah bukan dict; seri pembanding WDI/ILO dilewati.")
        return pd.DataFrame()
    potongan = []
    for key, obj in mentah.items():
        k = str(key).replace("\\", "/")
        if "/metadata/" in k or "/dsd/" in k:
            continue
        kode_ilo = RE_ILO.search(k)
        if not kode_ilo and not k.lower().startswith(("wdi/", "/wdi/")):
            continue
        df = _ke_df(obj)
        if df is None or df.empty:
            continue

        if kode_ilo:                                          # ILOSTAT: kode dari nama berkas
            t = _kolom(df, ["time_period", "time", "periode", "year", "tahun"])
            v = _kolom(df, ["obs_value", "value", "nilai"])
            a = _kolom(df, ["ref_area", "area", "wilayah"])
            if t is None or v is None:
                print(f"   [PERINGATAN] {k}: kolom waktu/nilai tidak ketemu. Kolom: {list(df.columns)}")
                continue
            d = df
            if a is not None and d[a].astype(str).str.upper().isin(["IDN", "ID"]).any():
                d = d[d[a].astype(str).str.upper().isin(["IDN", "ID"])]
            seri = pd.Series(kode_ilo.group(1), index=d.index)
            sumber, satuan = "ilostat", pd.Series("persen", index=d.index)
        else:                                                 # WDI: kode dari kolom indikator atau isi berkas
            t = _kolom(df, ["date", "year", "tahun", "periode", "time_period", "time"])
            v = _kolom(df, ["value", "nilai", "obs_value"])
            if t is None or v is None:
                print(f"   [PERINGATAN] {k}: kolom waktu/nilai tidak ketemu. Kolom: {list(df.columns)}")
                continue
            a = _kolom(df, ["countryiso3code", "country.id", "iso3", "country_code", "ref_area"])
            d = df
            if a is not None and d[a].astype(str).str.upper().isin(["IDN", "ID"]).any():
                d = d[d[a].astype(str).str.upper().isin(["IDN", "ID"])]
            kc = _kolom(d, ["indicator.id", "indicatorid", "indicator_id", "seri_kode", "indikator", "indicator"])
            if kc is not None:
                seri = d[kc].astype(str).str.strip()
            else:
                teks = k + str(d.head(5).to_dict("records"))
                kode = next((c for c in KODE_WDI if c in teks), None)
                seri = pd.Series(kode, index=d.index)
            seri = seri.where(seri.isin(KODE_WDI))
            sumber, satuan = "wdi", seri.map(KODE_WDI)

        out = pd.DataFrame({
            "seri_kode": seri,
            "periode": d[t].astype(str).str.extract(r"^(\d{4})")[0],
            "nilai": pd.to_numeric(d[v], errors="coerce"),
            "satuan": satuan,
        })
        out = out.dropna(subset=["seri_kode", "periode", "nilai"])
        out["sumber"] = sumber
        out["berkas"] = k.lstrip("/")
        potongan.append(out)

    if not potongan:
        print("   [PERINGATAN] Tidak ada seri pembanding WDI/ILO yang terbaca dari data mentah.")
        return pd.DataFrame()
    x = pd.concat(potongan, ignore_index=True)
    x = x.drop_duplicates(["seri_kode", "periode"], keep="last")
    x["wilayah_kode"] = int(W.INDONESIA)
    x["nama_wilayah"] = "INDONESIA"
    x["rincian"] = "total"
    x["jenis_periode"] = "tahun"
    x["_berkas_raw"] = x["berkas"]
    print(f"   Pembanding WDI/ILO terbaca: {x.groupby('seri_kode').size().to_dict()}")
    return x.drop(columns=["berkas"])


def tabel_nasional(silver, mentah=None):
    nas = silver[silver["wilayah_kode"] == W.INDONESIA].copy()
    extra = baris_pembanding(mentah)
    if len(extra):
        nas = pd.concat([nas, extra], ignore_index=True)

    # Validator (N4, N5) mencocokkan sumber persis: "BPS", "ILOSTAT", "WDI"
    nama_sumber = {"bps": "BPS", "ilostat": "ILOSTAT", "wdi": "WDI"}
    nas["sumber"] = nas["sumber"].astype(str).str.strip().map(lambda s: nama_sumber.get(s.lower(), s))

    # Asal setiap angka nasional: baris Indonesia atau seri pembanding.
    nas["asal_angka"] = nas["sumber"].map(
        lambda s: "baris_indonesia" if s == "BPS" else "pembanding"
    )

    # --- N2: isi satuan yang kosong ---
    KOSONG = {"", "tidak_ada", "nan", "none", "<na>"}
    mask_kosong = nas["satuan"].isna() | nas["satuan"].astype(str).str.strip().str.lower().isin(KOSONG)
    nas.loc[mask_kosong & (nas["seri_kode"] == "NV.IND.MANF.ZS"), "satuan"] = "persen"
    nas.loc[mask_kosong & (nas["seri_kode"] == "SL.GDP.PCAP.EM.KD"), "satuan"] = "usd_ppp_2021"

    # --- N4: kolom proyeksi (hanya ILO setelah 2026) ---
    nas["proyeksi"] = False
    thn = pd.to_numeric(nas["periode"].astype(str).str.extract(r"^(\d{4})")[0], errors="coerce")
    is_ilo = nas["seri_kode"].astype(str).str.match(r"^SDG_[0-9A-Z]+_NOC_RT$")
    nas.loc[is_ilo & (thn > 2026), "proyeksi"] = True

    nas["wilayah"] = nas["wilayah_kode"]          # validator aturan_nasional memakai kolom 'wilayah'

    # Kolom yang dibutuhkan tabel SQL gold_tabel_nasional (NOT NULL)
    pembanding_ke_utama = {"SDG_0821_NOC_RT": "var1161", "SDG_B821_NOC_RT": "var1161", "SL.GDP.PCAP.EM.KD": "var1161",
                           "NV.IND.MANF.ZS": "var1214", "SDG_0922_NOC_RT": "var2755"}
    kode_seri = nas["seri_kode"].astype(str)
    nas["jenis_seri"] = kode_seri.map(lambda k: "pembanding" if k in pembanding_ke_utama else "utama")
    nas["seri_utama"] = kode_seri.map(lambda k: pembanding_ke_utama.get(k, k))

    nas["kolom"] = nas["seri_kode"] + nas["rincian"].map(lambda r: "" if r == "total" else f" [{r}]")
    total = nas[nas["rincian"] == "total"]
    lebar = total.pivot_table(index="periode", columns="kolom", values="nilai").sort_index()
    return nas, lebar


def irisan(silver, utama, rinci_utama, pembanding, semester=None):
    def per(seri, rinci):
        s = silver[(silver["seri_kode"] == seri) & (silver["rincian"] == rinci) & (silver["wilayah_kode"] == W.INDONESIA)]
        return set(s["periode"]) - set(getattr(K, "PROYEKSI", {}).get(seri, set()))
    a = per(utama, rinci_utama)
    if semester:
        a = {p[:4] for p in a if len(p) == 4 or p.endswith(f"-{semester}")}
    return sorted(set.intersection(a, *[per(s, r) for s, r in pembanding])) if pembanding else []


def jalankan(silver, mentah=None):
    nas, lebar = tabel_nasional(silver, mentah)

    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "data" / "gold").mkdir(parents=True, exist_ok=True)

    gold_dir = ROOT / "data" / "gold"
    nas.to_parquet(gold_dir / "tabel_nasional_gold.parquet", index=False)
    nas.to_csv(gold_dir / "tabel_nasional_gold.csv", index=False)      # dibaca validator (N0)
    nas.to_parquet(gold_dir / "tabel_nasional.parquet", index=False)
    nas.to_csv(gold_dir / "tabel_nasional.csv", index=False)
    lebar.to_csv(ROOT / "reports" / "tabel-nasional.csv")

    baris, bagian = [], []
    for p in K.PASANGAN:
        utama = p["utama"].split(",")[0].strip()
        rinci_utama = p.get("rincian_utama", "total")
        bersama = irisan(silver, utama, rinci_utama, p["pembanding"], p.get("semester_utama"))

        baris.append({
            "id": p["id"], "seri_utama": p["utama"],
            "pembanding": ", ".join(f"{s} [{r}]" for s, r in p["pembanding"]) or "-",
            "jenis": p["jenis"], "periode_beririsan": len(bersama),
            "tahun": ", ".join(bersama) or "-", "dugaan_kategori": p["kategori"]
        })

        teks = [f"### {p['id']}: {p['judul']}", f"- Seri utama: `{p['utama']}` (rincian `{rinci_utama}`)",
                "- Pembanding: " + (", ".join(f"`{s}` (rincian `{r}`)" for s, r in p["pembanding"]) or "tidak ada di paket"),
                f"- Jenis: **{p['jenis']}**; tahun beririsan: {', '.join(bersama) or '-'}",
                f"- Dugaan kategori selisih (diuji di Sprint 2): {p['kategori']}", "", "Pertanyaan keterbandingan dan jawabannya:", ""]
        teks += [f"{i}. **{q}** {a}" for i, (q, a) in enumerate(p["pertanyaan"], 1)]
        bagian.append("\n".join(teks))

    daftar = pd.DataFrame(baris)
    n_selisih = int((daftar["jenis"] == "selisih").sum())

    catat(pasangan_rekonsiliasi=n_selisih, pasangan_konteks=int((daftar["jenis"] != "selisih").sum()),
          periode_beririsan=int(daftar.loc[daftar["jenis"] == "selisih", "periode_beririsan"].sum()),
          **{f"irisan_{r.id.lower()}": r.periode_beririsan for r in daftar.itertuples()})

    tulis("pasangan-rekonsiliasi.md", "\n\n".join([
        "# Tabel nasional dan pasangan rekonsiliasi",
        "Dihasilkan `python pipeline.py` (`src/gold/nasional.py`) dari Silver, data mentah WDI/ILO, dan `src/konfigurasi.py`. Selisih dihitung "
        "di Sprint 2; Sprint 1 memastikan setiap pasangan memang sebanding dan mencatat tahun yang beririsan.",
        "Tabel nasional (periode x seri, rincian total, tampilan lebar): `reports/tabel-nasional.csv`. "
        "Kolom BPS hanya terisi pada tahun survei; itu bentuk datanya, tidak diisi.",
        "## Ringkasan pasangan", tabel_md(daftar),
        "## Rincian per pasangan", *bagian,
    ]))
    return {"nasional": nas, "pasangan": daftar}