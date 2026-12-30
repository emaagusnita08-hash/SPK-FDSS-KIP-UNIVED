import os
import json
import shutil
import sqlite3
from datetime import datetime
import pandas as pd
import plotly.express as px
import streamlit as st
from fdss_engine import load_rules, evaluate_applicant

# ==============================================================================
# KONFIGURASI HALAMAN & TEMA DARK NAVY (DIAGRAM PLOTLY PUTIH BERSIH)
# ==============================================================================
st.set_page_config(
    page_title="SPK KIP Kuliah - Universitas Lembah Dempo",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    .stApp { background-color: #0B192C; color: #F1F5F9; }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background-color: #142D4E;
        border-right: 1px solid #233F61;
    }
    section[data-testid="stSidebar"] * { color: #F1F5F9 !important; }

    /* Hero Header */
    .hero-header {
        background: linear-gradient(110deg, #142D4E 0%, #233F61 55%, #304F73 100%);
        padding: 1.8rem 2.2rem;
        border-radius: 16px;
        color: #FFFFFF;
        margin-bottom: 1.4rem;
        border: 1px solid #304F73;
        border-top: 4px solid #4A90E2;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.28);
    }
    .hero-header h1 { font-size: 1.75rem; font-weight: 800; margin: 0 0 0.35rem 0; color: #FFFFFF !important; }
    .hero-header p { font-size: 0.92rem; color: #CBD5E1 !important; margin: 0; }

    .realtime-pill {
        display: inline-flex; align-items: center; gap: 8px;
        background: rgba(74, 144, 226, 0.16); border: 1px solid #4A90E2;
        color: #93C5FD; padding: 4px 14px; border-radius: 999px;
        font-size: 0.74rem; font-weight: 600; margin-bottom: 0.7rem;
    }

    /* KPI Card */
    .kpi-card {
        background: #142D4E; padding: 1.25rem; border-radius: 14px;
        border: 1px solid #233F61; border-top: 4px solid #4A90E2;
        box-shadow: 0 6px 18px rgba(0,0,0,0.2);
    }
    .kpi-card span { font-size: 0.73rem; font-weight: 600; color: #94A3B8 !important; text-transform: uppercase; letter-spacing: 0.05em; }
    .kpi-card h2 { font-size: 1.9rem; font-weight: 800; margin: 0.3rem 0 0 0; color: #FFFFFF !important; }

    /* Semua Heading, Label Formulir & Teks Umum */
    h1, h2, h3, h4, h5, h6,
    label, [data-testid="stWidgetLabel"] p,
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stCaptionContainer"] {
        color: #F1F5F9 !important;
    }

    /* Input Box & Selectbox */
    .stTextInput input, .stNumberInput input {
        background-color: #142D4E !important;
        color: #FFFFFF !important;
        border: 1px solid #304F73 !important;
        border-radius: 8px !important;
    }
    div[data-baseweb="select"] > div {
        background-color: #142D4E !important;
        color: #FFFFFF !important;
        border: 1px solid #304F73 !important;
        border-radius: 8px !important;
    }
    div[data-baseweb="select"] span,
    div[data-baseweb="select"] svg {
        color: #FFFFFF !important;
        fill: #FFFFFF !important;
    }

    /* Form Container */
    [data-testid="stForm"] {
        background-color: #0F223A;
        border: 1px solid #233F61 !important;
        border-radius: 14px;
        padding: 1.5rem;
    }

    /* Tombol Biasa & Tombol Submit Form */
    .stButton > button,
    [data-testid="stFormSubmitButton"] > button {
        background-color: #4A90E2 !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 700 !important;
        padding: 0.65rem 1.2rem !important;
        transition: 0.2s ease;
    }
    .stButton > button p,
    [data-testid="stFormSubmitButton"] > button p {
        color: #FFFFFF !important;
        font-weight: 700 !important;
    }
    .stButton > button:hover,
    [data-testid="stFormSubmitButton"] > button:hover {
        background-color: #357ABD !important;
        color: #FFFFFF !important;
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px; background-color: #142D4E; padding: 6px;
        border-radius: 12px; border: 1px solid #233F61;
    }
    .stTabs [data-baseweb="tab"] {
        background: transparent !important;
        color: #CBD5E1 !important;
        border-radius: 8px; font-weight: 600; padding: 8px 16px;
    }
    .stTabs [data-baseweb="tab"] p {
        color: #CBD5E1 !important;
    }
    .stTabs [aria-selected="true"] {
        background-color: #4A90E2 !important;
        color: #FFFFFF !important;
    }
    .stTabs [aria-selected="true"] p {
        color: #FFFFFF !important;
    }
</style>
""", unsafe_allow_html=True)

DB_FILE = "data_kip_persisten.db"
def mask_nik(nik): return (str(nik)[:6] + "******" + str(nik)[-4:]) if len(str(nik)) >= 12 else "******"

def get_db():
    conn = sqlite3.connect(DB_FILE, timeout=30, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn

cfg = load_rules("rules_config.json")

st.markdown(f"""
<div class="hero-header">
    <div class="realtime-pill">● SQLite WAL Sync • FDSS Centroid v{cfg['version']} • {datetime.now().strftime('%d %b %Y %H:%M WIB')}</div>
    <h1>🎓 Sistem Pendukung Keputusan Seleksi KIP Kuliah</h1>
    <p><b>Universitas Lembah Dempo</b> • Metode <i>Fuzzy Decision Support System (FDSS)</i> Multi-Portal Berbasis Web</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### 🎓 SPK KIP KULIAH")
    st.caption("Universitas Lembah Dempo")
    st.markdown("---")
    portal = st.radio(
        "Pilih Portal Akses:",
        [
            "🌐 1. Portal Publik & Transparansi",
            "📝 2. Portal Calon Pendaftar",
            "📋 3. Portal Operator (What-If)",
            "🛡️ 4. Portal Administrator"
        ]
    )
    st.markdown("---")
    st.caption(f"Update Aturan Terakhir:\n{cfg.get('last_updated', '-')}")

# ==============================================================================
# PORTAL 1: PUBLIK & TRANSPARANSI HASIL (DIAGRAM PUTIH BERSIH)
# ==============================================================================
if portal.startswith("🌐"):
    conn = get_db()
    df_pub = pd.read_sql_query("""
        SELECT p.no_pendaftaran, p.nik, p.nama_siswa, p.prodi, p.desil_dtsen, p.jarak_pusat_kota,
               p.status_verifikasi, e.skor_pakar, e.indeks_fuzzy, e.peringkat, e.kategori_keputusan
        FROM calon_pendaftar p
        LEFT JOIN hasil_evaluasi_fdss e ON p.no_pendaftaran = e.no_pendaftaran
        ORDER BY e.flag_gugur ASC, e.peringkat ASC
    """, conn)
    conn.close()

    total_n = len(df_pub)
    sl_n = len(df_pub[df_pub["kategori_keputusan"] == "SANGAT LAYAK"])
    l_n = len(df_pub[df_pub["kategori_keputusan"] == "LAYAK"])
    avg_f = df_pub["indeks_fuzzy"].mean() if total_n > 0 else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(f"<div class='kpi-card'><span>Total Pendaftar</span><h2>{total_n}</h2></div>", unsafe_allow_html=True)
    c2.markdown(f"<div class='kpi-card' style='border-top-color:#5DADE2;'><span>Sangat Layak</span><h2>{sl_n}</h2></div>", unsafe_allow_html=True)
    c3.markdown(f"<div class='kpi-card' style='border-top-color:#304F73;'><span>Layak</span><h2>{l_n}</h2></div>", unsafe_allow_html=True)
    c4.markdown(f"<div class='kpi-card' style='border-top-color:#93C5FD;'><span>Rata-rata Fuzzy</span><h2>{avg_f:.3f}</h2></div>", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    t1, t2 = st.tabs(["📊 Distribusi Keputusan FDSS", "🔎 Cek Status Kelulusan (NIK Dimasking)"])
    with t1:
        col_g1, col_g2 = st.columns(2)
        with col_g1:
            kc = df_pub["kategori_keputusan"].value_counts().reset_index()
            kc.columns = ["Kategori", "Jumlah"]
            fig_b = px.bar(
                kc, x="Jumlah", y="Kategori", orientation="h", color="Kategori",
                color_discrete_sequence=["#4A90E2", "#5DADE2", "#304F73", "#142D4E", "#EF4444"],
                text="Jumlah", title="Distribusi Kategori Keputusan"
            )
            fig_b.update_layout(
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                showlegend=False,
                font=dict(color="#0B192C"),
                title=dict(font=dict(color="#0B192C", size=15)),
                xaxis=dict(
                    title=dict(text="Jumlah", font=dict(color="#0B192C")),
                    tickfont=dict(color="#0B192C"),
                    gridcolor="#E2E8F0"
                ),
                yaxis=dict(
                    title=dict(text="Kategori", font=dict(color="#0B192C")),
                    tickfont=dict(color="#0B192C"),
                    gridcolor="#E2E8F0"
                )
            )
            fig_b.update_traces(textfont=dict(color="#FFFFFF", size=12))
            st.plotly_chart(fig_b, use_container_width=True, theme=None)

        with col_g2:
            # Mengelompokkan data per kategori dengan urutan yang rapi (rendah ke tinggi)
            urutan_kat = [
                "GUGUR ADMINISTRATIF",
                "KURANG LAYAK",
                "DIPERTIMBANGKAN",
                "LAYAK",
                "SANGAT LAYAK"
            ]
            label_singkat = {
                "GUGUR ADMINISTRATIF": "Gugur",
                "KURANG LAYAK": "Kurang<br>Layak",
                "DIPERTIMBANGKAN": "Dipertim-<br>bangkan",
                "LAYAK": "Layak",
                "SANGAT LAYAK": "Sangat<br>Layak"
            }
            warna_batang = {
                "GUGUR ADMINISTRATIF": "#FFA94D",  # Oranye lembut
                "KURANG LAYAK": "#A78BFA",         # Ungu lembut
                "DIPERTIMBANGKAN": "#38D9A9",      # Hijau mint
                "LAYAK": "#FF6B6B",                # Merah koral
                "SANGAT LAYAK": "#4DABF7"          # Biru langit
            }

            df_bar2 = df_pub["kategori_keputusan"].value_counts().reindex(urutan_kat, fill_value=0).reset_index()
            df_bar2.columns = ["Kategori", "Jumlah"]
            df_bar2["Label"] = df_bar2["Kategori"].map(label_singkat)

            fig_h = px.bar(
                df_bar2,
                x="Label",
                y="Jumlah",
                color="Kategori",
                color_discrete_map=warna_batang,
                text="Jumlah",
                title="Diagram Jumlah Pendaftar per Kategori Keputusan"
            )

            # Memberi garis tepi (border) hitam tegas di setiap batang
            fig_h.update_traces(
                marker_line_color="#000000",
                marker_line_width=1.8,
                width=0.52,
                textposition="outside",
                textfont=dict(color="#0B192C", size=12, family="Inter, sans-serif")
            )

            # Mengatur sumbu hitam tegas, garis putus-putus horizontal, dan latar putih bersih
            max_y = int(df_bar2["Jumlah"].max()) if len(df_bar2) > 0 else 10
            fig_h.update_layout(
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                showlegend=False,
                bargap=0.35,
                margin=dict(l=55, r=25, t=60, b=65),
                font=dict(color="#0B192C", family="Inter, sans-serif"),
                title=dict(
                    text="<b>Diagram Jumlah Pendaftar per Kategori Keputusan</b>",
                    x=0.5,
                    xanchor="center",
                    font=dict(color="#0B192C", size=14)
                ),
                xaxis=dict(
                    title=dict(text="<b>Kategori Keputusan</b>", font=dict(color="#0B192C", size=12)),
                    tickfont=dict(color="#0B192C", size=11),
                    showline=True,
                    linewidth=2,
                    linecolor="#000000",
                    showgrid=False
                ),
                yaxis=dict(
                    title=dict(text="<b>Banyak Pendaftar</b>", font=dict(color="#0B192C", size=12)),
                    tickfont=dict(color="#0B192C", size=11),
                    showline=True,
                    linewidth=2,
                    linecolor="#000000",
                    showgrid=True,
                    gridcolor="#64748B",
                    gridwidth=1,
                    griddash="dash",
                    range=[0, max_y + max(5, int(max_y * 0.2))],
                    zeroline=True,
                    zerolinecolor="#000000",
                    zerolinewidth=2
                )
            )
            st.plotly_chart(fig_h, use_container_width=True, theme=None)

    with t2:
        q = st.text_input("Masukkan Nomor Pendaftaran (contoh: KIP2026-0001):")
        if q:
            res_q = df_pub[df_pub["no_pendaftaran"] == q.strip()].copy()
            if res_q.empty:
                st.warning("Nomor Pendaftaran tidak ditemukan.")
            else:
                res_q["nik"] = res_q["nik"].apply(mask_nik)
                st.dataframe(res_q[["no_pendaftaran", "nik", "nama_siswa", "prodi", "peringkat", "indeks_fuzzy", "kategori_keputusan"]], use_container_width=True, hide_index=True)

# ==============================================================================
# PORTAL 2: CALON PENDAFTAR
# ==============================================================================
elif portal.startswith("📝"):
    st.subheader("📝 Formulir Pendaftaran Mandiri & Evaluasi Real-Time FDSS")
    with st.form("form_daftar"):
        c1, c2, c3 = st.columns(3)
        with c1:
            nama = st.text_input("Nama Lengkap")
            nik = st.text_input("NIK (16 Digit)")
            prodi = st.selectbox("Program Studi", ["Informatika", "Sistem Informasi", "Manajemen", "Akuntansi", "Bisnis Digital"])
            dtsen = st.selectbox("Aktif DTSEN", ["Aktif", "Tidak Aktif"])
            desil = st.selectbox("Desil DTSEN", ["Desil 1", "Desil 2", "Desil 3", "Desil 4", "Desil 5", "Desil 6"])
        with c2:
            pk_ayah = st.selectbox("Pekerjaan Ayah", ["Belum / Tidak Bekerja", "Buruh Harian Lepas", "Sopir", "Petani / Pekebun", "Karyawan Swasta"])
            ph_ayah = st.selectbox("Penghasilan Ayah", ["Tidak Berpenghasilan", "< Rp 1.000.000 / bulan", "Rp 1.000.000 – Rp 2.500.000 / bulan", "> Rp 4.000.000 / bulan"])
            kip = st.text_input("No. KIP (isi '-' jika tidak ada)", "-")
            kks = st.text_input("No. KKS (isi '-' jika tidak ada)", "-")
        with c3:
            rumah = st.selectbox("Kepemilikan Rumah", ["Bebas Sewa / Menumpang", "Kontrak / Sewa", "Milik Sendiri"])
            jarak = st.slider("Jarak Rumah ke Pusat Kota Pagar Alam (KM)", 1, 60, 20)
            tang = st.selectbox("Jumlah Tanggungan", [">6", "5", "4", "3", "2", "1"])
            prestasi = st.selectbox("Prestasi Siswa", ["Tingkat Nasional", "Tingkat Provinsi", "Tingkat Kabupaten/Kota", "Tidak Ada Prestasi"])

        sub = st.form_submit_button("💾 Daftar & Hitung Kelayakan FDSS Real-Time", use_container_width=True)
    if sub and nama.strip():
        payload = {
            "Aktif DTSEN": dtsen, "Desil DTSEN": desil, "No. KIP": kip, "No. KKS": kks,
            "Pekerjaan Ayah": pk_ayah, "Pekerjaan Ibu": "Ibu Rumah Tangga",
            "Penghasilan Ayah": ph_ayah, "Penghasilan Ibu": "Tidak Berpenghasilan",
            "Kepemilikan Rumah": rumah, "Sumber Listrik": "PLN", "Luas Tanah": "Sederhana / Standar Subsidi (50-100 M2)",
            "Luas Bangunan": "Kecil / Standar MBR (21 - 36 M2)", "Sumber Air": "Sumur Gali Terlindung",
            "MCK": "Kepemilikan Sendiri Diluar", "Prestasi Siswa": prestasi, "Jumlah Tanggungan": tang,
            "Jarak Pusat Kota (KM)": jarak
        }
        res = evaluate_applicant(payload, cfg)
        st.success(f"Hasil Evaluasi Real-Time: **Indeks Fuzzy = {res['Indeks_Fuzzy']}** | Kategori: **{res['Kategori_Keputusan']}** | Skor Pakar: **{res['Skor_Pakar']}**")

# ==============================================================================
# PORTAL 3: OPERATOR KEMAHASISWAAN
# ==============================================================================
elif portal.startswith("📋"):
    st.subheader("📋 Portal Operator Kemahasiswaan & Simulasi What-If Analysis")
    conn = get_db()
    df_op = pd.read_sql_query("""
        SELECT p.no_pendaftaran, p.nama_siswa, p.prodi, p.desil_dtsen, p.jarak_pusat_kota,
               e.skor_pakar, e.indeks_fuzzy, e.peringkat, e.kategori_keputusan, e.flag_gugur
        FROM calon_pendaftar p
        LEFT JOIN hasil_evaluasi_fdss e ON p.no_pendaftaran = e.no_pendaftaran
        ORDER BY e.flag_gugur ASC, e.indeks_fuzzy DESC
    """, conn)
    conn.close()

    st.markdown("#### 🎛️ Simulasi What-If Analysis (Geser Ambang Batas Kelulusan Real-Time)")
    ambang_sim = st.slider("Ubah Ambang Batas Minimum 'LAYAK' (Indeks Fuzzy):", 0.30, 0.90, float(cfg["fuzzy_membership"]["layak_min"]), 0.01)
    lolos_sim = len(df_op[(df_op["flag_gugur"] == 0) & (df_op["indeks_fuzzy"] >= ambang_sim)])
    st.info(f"Dengan ambang batas **μ ≥ {ambang_sim:.2f}**, terdapat **{lolos_sim} mahasiswa** yang lolos kuota nominasi penerima.")

    st.dataframe(df_op, use_container_width=True, hide_index=True)

# ==============================================================================
# PORTAL 4: ADMINISTRATOR UTAMA
# ==============================================================================
elif portal.startswith("🛡️"):
    st.subheader("🛡️ Portal Administrator Utama & Editor Aturan (Auto-Backup)")
    c1, c2 = st.columns(2)
    with c1:
        b_dtsen = st.number_input("Bobot Aktif DTSEN", value=int(cfg["bobot_khusus"]["aktif_dtsen"]))
        b_kip = st.number_input("Bobot No. KIP", value=int(cfg["bobot_khusus"]["no_kip"]))
        b_kks = st.number_input("Bobot No. KKS", value=int(cfg["bobot_khusus"]["no_kks"]))
    with c2:
        sl_min = st.slider("Ambang Sangat Layak", 0.50, 0.95, float(cfg["fuzzy_membership"]["sangat_layak_min"]))
        l_min = st.slider("Ambang Layak", 0.35, 0.85, float(cfg["fuzzy_membership"]["layak_min"]))

    if st.button("🔄 Backup Config, Simpan & Batch Re-Evaluation Database", use_container_width=True):
        backup_dir = os.path.abspath(os.path.join("..", "05_SISTEM_UPDATE_AMAN", "backup_otomatis"))
        os.makedirs(backup_dir, exist_ok=True)
        shutil.copy2("rules_config.json", os.path.join(backup_dir, f"rules_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"))

        cfg["bobot_khusus"]["aktif_dtsen"] = b_dtsen
        cfg["bobot_khusus"]["no_kip"] = b_kip
        cfg["bobot_khusus"]["no_kks"] = b_kks
        cfg["fuzzy_membership"]["sangat_layak_min"] = sl_min
        cfg["fuzzy_membership"]["layak_min"] = l_min
        cfg["last_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open("rules_config.json", "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=4)

        conn = get_db()
        df_re = pd.read_sql_query("SELECT * FROM calon_pendaftar", conn)
        for _, r in df_re.iterrows():
            res = evaluate_applicant({
                "Aktif DTSEN": r["aktif_dtsen"], "Desil DTSEN": r["desil_dtsen"],
                "No. KIP": r["no_kip"], "No. KKS": r["no_kks"],
                "Pekerjaan Ayah": r["pekerjaan_ayah"], "Pekerjaan Ibu": r["pekerjaan_ibu"],
                "Penghasilan Ayah": r["penghasilan_ayah"], "Penghasilan Ibu": r["penghasilan_ibu"],
                "Kepemilikan Rumah": r["kepemilikan_rumah"], "Sumber Listrik": r["sumber_listrik"],
                "Luas Tanah": r["luas_tanah"], "Luas Bangunan": r["luas_bangunan"],
                "Sumber Air": r["sumber_air"], "MCK": r["mck"],
                "Prestasi Siswa": r["prestasi_siswa"], "Jumlah Tanggungan": r["jumlah_tanggungan"],
                "Jarak Pusat Kota (KM)": r["jarak_pusat_kota"]
            }, cfg)
            conn.execute("""
                UPDATE hasil_evaluasi_fdss
                SET skor_pakar=?, indeks_fuzzy=?, kategori_keputusan=?, flag_gugur=?, keterangan=?, rincian_json=?, evaluated_at=?
                WHERE no_pendaftaran=?
            """, (res["Skor_Pakar"], res["Indeks_Fuzzy"], res["Kategori_Keputusan"], 1 if res["Flag_Gugur"] else 0, res["Keterangan"], json.dumps(res["Detail_Poin"]), cfg["last_updated"], r["no_pendaftaran"]))
        conn.commit()
        conn.close()
        st.success("✅ Auto-backup selesai, aturan diperbarui, dan seluruh data berhasil dievaluasi ulang!")
