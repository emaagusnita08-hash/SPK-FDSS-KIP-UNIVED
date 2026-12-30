import re
import json
import numpy as np

def load_rules(config_path="rules_config.json"):
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)

def trapmf(x, params):
    a, b, c, d = params
    y = np.zeros_like(x, dtype=float)
    if b > a:
        idx = (x >= a) & (x < b)
        y[idx] = (x[idx] - a) / (b - a)
    idx = (x >= b) & (x <= c)
    y[idx] = 1.0
    if d > c:
        idx = (x > c) & (x <= d)
        y[idx] = (d - x[idx]) / (d - c)
    return y

def trimf(x, params):
    a, b, c = params
    y = np.zeros_like(x, dtype=float)
    if b > a:
        idx = (x >= a) & (x <= b)
        y[idx] = (x[idx] - a) / (b - a)
    if c > b:
        idx = (x > b) & (x <= c)
        y[idx] = (c - x[idx]) / (c - b)
    if a == b: y[x == a] = 1.0
    if b == c: y[x == c] = 1.0
    return y

def hitung_batas_dinamis(cfg):
    bk = cfg["bobot_khusus"]
    bu = cfg["bobot_prioritas_umum"]
    desil_vals = [float(v) for v in bk["desil"].values()]
    return {
        "C1": (0.0, max(bk["aktif_dtsen"] + bk["no_kip"] + bk["no_kks"] + max(desil_vals), 1.0)),
        "C2": (2 * bu["P6"] + 2 * bu["P5"], max(4 * bu["P1"], 1.0)),
        "C3": (bu["P4"] + bu["P4"] + bu["P5"] + bu["P5"] + bu["P4"] + bu["P3"], max(6 * bu["P1"], 1.0)),
        "C4": (bu["P5"] + bu["P6"] + bu["P5"], max(3 * bu["P1"], 1.0))
    }

def evaluate_applicant(row, cfg):
    gagal_mutlak = False
    alasan_gugur = []
    detail = {}

    bk = cfg["bobot_khusus"]
    bu = cfg["bobot_prioritas_umum"]

    # C1: Administrasi & Desil DTSEN
    t_dtsen = str(row.get("Aktif DTSEN", "")).lower().strip()
    p_dtsen = bk["aktif_dtsen"] if ("aktif" in t_dtsen and "tidak" not in t_dtsen) else 0
    detail["Aktif DTSEN"] = p_dtsen

    p_desil = 0
    match = re.search(r"\d+", str(row.get("Desil DTSEN", "")))
    if match:
        d = int(match.group())
        if str(d) in bk["desil"]: p_desil = bk["desil"][str(d)]
        elif d >= 5:
            gagal_mutlak = True
            alasan_gugur.append(f"Desil {d} (Gugur Mutlak Desil 5-10)")
    detail["Desil DTSEN"] = p_desil

    t_kip = str(row.get("No. KIP", "")).strip()
    p_kip = bk["no_kip"] if t_kip not in ["-", "", "0", "nan", "None", "Tidak Diketahui", "Tidak Ada"] else 0
    detail["No. KIP"] = p_kip

    t_kks = str(row.get("No. KKS", "")).strip()
    p_kks = bk["no_kks"] if t_kks not in ["-", "", "0", "nan", "None", "Tidak Diketahui", "Tidak Ada"] else 0
    detail["No. KKS"] = p_kks
    c1 = p_dtsen + p_desil + p_kip + p_kks

    # C2: Kerentanan Ekonomi Orang Tua
    def kasta_pekerjaan(teks, is_ibu=False):
        t = str(teks).lower().strip()
        if any(k in t for k in ["belum", "tidak bekerja"]): return bu["P1"]
        if is_ibu and "ibu rumah tangga" in t: return bu["P1"]
        if any(k in t for k in ["buruh", "harian lepas", "pembantu"]): return bu["P2"]
        if any(k in t for k in ["tukang", "tabib", "paraji", "mekanik", "sopir", "pandai besi", "penata", "seniman", "ustadz", "mubaligh"]): return bu["P3"]
        if any(k in t for k in ["perdagangan", "pedagang", "petani", "pekebun", "peternak", "nelayan", "perikanan", "industri", "konstruksi", "transportasi"]): return bu["P4"]
        if any(k in t for k in ["guru", "perawat", "bidan", "karyawan", "swasta", "honorer", "tata usaha", "operator", "wartawan", "pensiunan"]): return bu["P5"]
        return bu["P6"]

    def kasta_penghasilan(teks):
        t = str(teks).lower().strip()
        if "tidak berpenghasilan" in t: return bu["P1"]
        elif "<" in t or "kurang" in t or ("1.000.000" in t and "–" not in t and "-" not in t): return bu["P2"]
        elif "1.000.000" in t and "2.500.000" in t: return bu["P3"]
        elif "2.500.001" in t: return bu["P4"]
        return bu["P5"]

    p_ayah = kasta_pekerjaan(row.get("Pekerjaan Ayah", ""), False)
    p_ibu = kasta_pekerjaan(row.get("Pekerjaan Ibu", ""), True)
    g_ayah = kasta_penghasilan(row.get("Penghasilan Ayah", ""))
    g_ibu = kasta_penghasilan(row.get("Penghasilan Ibu", ""))
    c2 = p_ayah + p_ibu + g_ayah + g_ibu
    detail["Ekonomi Ortu"] = c2

    # C3: Hunian & Sanitasi
    t_rumah = str(row.get("Kepemilikan Rumah", "")).lower()
    p_rumah = bu["P1"] if ("bebas sewa" in t_rumah or "menumpang" in t_rumah) else (bu["P2"] if ("kontrak" in t_rumah or "sewa" in t_rumah) else (bu["P3"] if "milik sendiri" in t_rumah else bu["P4"]))
    t_listrik = str(row.get("Sumber Listrik", "")).lower()
    p_listrik = bu["P1"] if "tidak ada" in t_listrik else (bu["P2"] if "menumpang" in t_listrik else (bu["P3"] if ("genset" in t_listrik or "mandiri" in t_listrik) else bu["P4"]))
    t_tanah = str(row.get("Luas Tanah", "")).lower()
    p_tanah = bu["P1"] if ("tidak memiliki" in t_tanah or "0 m2" in t_tanah) else (bu["P2"] if ("< 50" in t_tanah or "sempit" in t_tanah) else (bu["P3"] if ("50-100" in t_tanah or "sederhana" in t_tanah) else (bu["P4"] if ("101-200" in t_tanah or "menengah" in t_tanah) else bu["P5"])))
    col_b = "Luas Bangunan" if "Luas Bangunan" in row else "Sumber Bangunan"
    t_bangunan = str(row.get(col_b, "")).lower()
    p_bangunan = bu["P1"] if ("< 21" in t_bangunan or "sangat sempit" in t_bangunan or "darurat" in t_bangunan) else (bu["P2"] if ("21 - 36" in t_bangunan or "21-36" in t_bangunan or "kecil" in t_bangunan) else (bu["P3"] if ("37-60" in t_bangunan or "sederhana" in t_bangunan) else (bu["P4"] if ("61-100" in t_bangunan or "menengah" in t_bangunan) else bu["P5"])))
    t_air = str(row.get("Sumber Air", "")).lower()
    p_air = bu["P1"] if any(w in t_air for w in ["mata air", "sungai", "danau", "waduk", "hujan"]) else (bu["P2"] if ("sumur gali" in t_air or "terlindung" in t_air) else (bu["P3"] if ("bor" in t_air or "pompa" in t_air or "isi ulang" in t_air) else bu["P4"]))
    t_mck = str(row.get("MCK", "")).lower()
    p_mck = bu["P1"] if "berbagi" in t_mck else (bu["P2"] if "diluar" in t_mck else bu["P3"])
    c3 = p_rumah + p_listrik + p_tanah + p_bangunan + p_air + p_mck
    detail["Hunian & Sanitasi"] = c3

    # C4: Tanggungan, Prestasi, & Jarak Pusat Kota (KM)
    t_prestasi = str(row.get("Prestasi Siswa", "")).lower()
    p_prestasi = bu["P1"] if "nasional" in t_prestasi else (bu["P2"] if ("provinsi" in t_prestasi or "provensi" in t_prestasi) else (bu["P3"] if ("kabupaten" in t_prestasi or "kota" in t_prestasi) else (bu["P4"] if "sekolah" in t_prestasi else bu["P5"])))
    t_tang = str(row.get("Jumlah Tanggungan", "")).lower().strip()
    p_tang = bu["P1"] if (">6" in t_tang or "6" in t_tang) else (bu["P2"] if "5" in t_tang else (bu["P3"] if "4" in t_tang else (bu["P4"] if "3" in t_tang else (bu["P5"] if "2" in t_tang else bu["P6"]))))
    try: jarak_km = float(row.get("Jarak Pusat Kota (KM)", 15))
    except Exception: jarak_km = 15.0
    p_jarak = bu["P1"] if jarak_km > 30 else (bu["P2"] if jarak_km >= 21 else (bu["P3"] if jarak_km >= 11 else (bu["P4"] if jarak_km >= 5 else bu["P5"])))
    c4 = p_prestasi + p_tang + p_jarak
    detail["Tanggungan, Prestasi & Jarak"] = c4

    skor_total = c1 + c2 + c3 + c4
    batas = hitung_batas_dinamis(cfg)

    if gagal_mutlak:
        indeks_fuzzy = 0.0
        kategori_fdss = "GUGUR ADMINISTRATIF"
    else:
        n1 = float(np.clip((c1 - batas["C1"][0]) / (batas["C1"][1] - batas["C1"][0]), 0.0, 1.0))
        n2 = float(np.clip((c2 - batas["C2"][0]) / (batas["C2"][1] - batas["C2"][0]), 0.0, 1.0))
        n3 = float(np.clip((c3 - batas["C3"][0]) / (batas["C3"][1] - batas["C3"][0]), 0.0, 1.0))
        n4 = float(np.clip((c4 - batas["C4"][0]) / (batas["C4"][1] - batas["C4"][0]), 0.0, 1.0))
        agregat = float(np.clip(n1 * 0.40 + n2 * 0.25 + n3 * 0.20 + n4 * 0.15, 0.0, 1.0))

        u = np.linspace(0, 1, 201)
        out_agg = np.fmax.reduce([
            np.fmin(float(trapmf(np.array([agregat]), [0.0, 0.0, 0.25, 0.45])[0]), trapmf(u, [0.0, 0.0, 0.25, 0.45])),
            np.fmin(float(trimf(np.array([agregat]), [0.35, 0.48, 0.60])[0]), trimf(u, [0.35, 0.48, 0.60])),
            np.fmin(float(trimf(np.array([agregat]), [0.50, 0.65, 0.80])[0]), trimf(u, [0.50, 0.65, 0.80])),
            np.fmin(float(trapmf(np.array([agregat]), [0.70, 0.85, 1.0, 1.0])[0]), trapmf(u, [0.70, 0.85, 1.0, 1.0]))
        ])
        indeks_fuzzy = float(np.sum(u * out_agg) / np.sum(out_agg)) if np.sum(out_agg) > 0 else agregat

        fm = cfg["fuzzy_membership"]
        if indeks_fuzzy >= fm["sangat_layak_min"]: kategori_fdss = "SANGAT LAYAK"
        elif indeks_fuzzy >= fm["layak_min"]: kategori_fdss = "LAYAK"
        elif indeks_fuzzy >= fm["dipertimbangkan_min"]: kategori_fdss = "DIPERTIMBANGKAN"
        else: kategori_fdss = "KURANG LAYAK"

    return {
        "Skor_Pakar": skor_total,
        "Indeks_Fuzzy": round(indeks_fuzzy, 4),
        "Kategori_Keputusan": kategori_fdss,
        "Flag_Gugur": gagal_mutlak,
        "Keterangan": "; ".join(alasan_gugur) if alasan_gugur else "Memenuhi Syarat Administratif",
        "Detail_Poin": detail
    }
