import base64
from datetime import datetime
import hashlib
from datetime import datetime
import hashlib
import io
import os
import warnings
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine, text
import streamlit as st
import streamlit.components.v1 as components

warnings.filterwarnings("ignore")
st.set_page_config(
    page_title="Sistem Keuangan & Produksi RMU",
    page_icon="🌾",
    layout="wide",
)

# =====================================================================
# KONFIGURASI DATABASE CLOUD & SUPER ADMIN (3 PAKET LAYANAN)
# =====================================================================
try:
    MYSQL_URI = st.secrets["MYSQL_URI"]
    SUPERADMIN_USER = st.secrets.get("SUPERADMIN_USER", "superadmin")
    SUPERADMIN_PASS = st.secrets.get("SUPERADMIN_PASS", "ahmad747admin")
except Exception:
    MYSQL_URI = os.getenv(
        "MYSQL_URI", "mysql+pymysql://root:3putratanrutedong@localhost:3306/db_rmu_cloud"
    )
    SUPERADMIN_USER = "superadmin"
    SUPERADMIN_PASS = "ahmad747admin"

TABEL_VALID = ("tb_beli", "tb_kering", "tb_giling", "tb_jual", "tb_gaji", "tb_truk")

def hash_password(pwd: str) -> str:
    return hashlib.sha256(pwd.encode("utf-8")).hexdigest()

try:
    engine = create_engine(MYSQL_URI, pool_pre_ping=True)
    with engine.connect() as test_conn:
        test_conn.execute(text("SELECT 1"))
except Exception as e:
    st.error(f"❌ Gagal terhubung ke MySQL Server! Periksa konfigurasi MYSQL_URI.\nDetail: {e}")
    st.stop()

def inisialisasi_sistem_saas():
    with engine.begin() as conn:
        # [Baris 47–57] Tambahkan kolom logo_b64 LONGTEXT
        conn.execute(
            text(
                "CREATE TABLE IF NOT EXISTS tb_klien_rmu ("
                "kode_pabrik VARCHAR(40) PRIMARY KEY, "
                "nama_pabrik VARCHAR(100), "
                "tagline VARCHAR(150), "
                "paket_layanan VARCHAR(30), "
                "status_aktif VARCHAR(20), "
                "tanggal_expired VARCHAR(20), "
                "logo_b64 LONGTEXT)"
            )
        )
        # [Tambahan tepat di bawahnya] Otomatis tambah kolom jika tabel lama sudah ada
        kolom_klien = [r[0] for r in conn.execute(text("SHOW COLUMNS FROM tb_klien_rmu")).fetchall()]
        if "logo_b64" not in kolom_klien:
            conn.execute(text("ALTER TABLE tb_klien_rmu ADD COLUMN logo_b64 LONGTEXT"))

        # ... (bagian CREATE TABLE tb_master_users dan cek_sa di baris 58–75 biarkan tetap sama) ...

        # [Sekitar baris 76–83] Tambahkan koma & string kosong '' di akhir VALUES
        cek_demo = conn.execute(
            text("SELECT COUNT(*) FROM tb_klien_rmu WHERE kode_pabrik = 'DEMO_RMU'")
        ).scalar()
        if cek_demo == 0:
            conn.execute(
                text(
                    "INSERT INTO tb_klien_rmu VALUES "
                    "('DEMO_RMU', 'PT. AGRO PADI NUSANTARA (DEMO)', 'Sistem Penggilingan & Oven Padi Modern', "
                    "'Berlangganan', 'AKTIF', '2030-12-31', '')"
                )
            )

    with engine.begin() as conn:
        conn.execute(
            text(
                "CREATE TABLE IF NOT EXISTS tb_klien_rmu ("
                "kode_pabrik VARCHAR(40) PRIMARY KEY, "
                "nama_pabrik VARCHAR(100), "
                "tagline VARCHAR(150), "
                "paket_layanan VARCHAR(30), "
                "status_aktif VARCHAR(20), "
                "tanggal_expired VARCHAR(20))"
            )
        )
        conn.execute(
            text(
                "CREATE TABLE IF NOT EXISTS tb_master_users ("
                "id INT AUTO_INCREMENT PRIMARY KEY, "
                "username VARCHAR(60) UNIQUE, "
                "password VARCHAR(100), "
                "role VARCHAR(30), "
                "kode_pabrik VARCHAR(40))"
            )
        )
        cek_sa = conn.execute(
            text("SELECT COUNT(*) FROM tb_master_users WHERE role = 'Super Admin'")
        ).scalar()
        if cek_sa == 0:
            conn.execute(
                text(
                    "INSERT IGNORE INTO tb_master_users (username, password, role, kode_pabrik) "
                    "VALUES (:u, :p, 'Super Admin', 'ALL')"
                ),
                {"u": SUPERADMIN_USER.lower(), "p": hash_password(SUPERADMIN_PASS)},
            )
        cek_demo = conn.execute(
            text("SELECT COUNT(*) FROM tb_klien_rmu WHERE kode_pabrik = 'DEMO_RMU'")
        ).scalar()
        if cek_demo == 0:
            conn.execute(
                text(
                    "INSERT INTO tb_klien_rmu VALUES "
                    "('DEMO_RMU', 'PT. AGRO PADI NUSANTARA (DEMO)', 'Sistem Penggilingan & Oven Padi Modern', "
                    "'Berlangganan', 'AKTIF', '2030-12-31')"
                )
            )
            conn.execute(
                text(
                    "INSERT IGNORE INTO tb_master_users (username, password, role, kode_pabrik) VALUES "
                    "('owner_demo', :p1, 'Pemilik', 'DEMO_RMU'), "
                    "('admin_demo', :p2, 'Admin Gudang', 'DEMO_RMU')"
                ),
                {"p1": hash_password("demo123"), "p2": hash_password("demo123")},
            )

inisialisasi_sistem_saas()

for key_ss in ["user_role", "klien_aktif", "kode_pabrik_aktif", "username_aktif"]:
    if key_ss not in st.session_state:
        st.session_state[key_ss] = None

# =====================================================================
# HALAMAN LOGIN DENGAN PENGECEKAN STATUS & MASA AKTIF LANGGANAN
# =====================================================================
if st.session_state.user_role is None:
    st.markdown(
        "<h2 style='text-align: center; color: #1E3A8A;'>🌾 SISTEM MANAJEMEN & KEUANGAN RMU 🌾</h2>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<h4 style='text-align: center; color: #4B5563;'>Platform Terpadu Penggilingan Padi (Beli Putus • Berlangganan • Terima Bersih)</h4>",
        unsafe_allow_html=True,
    )
    st.markdown("---")
    _, col_login, _ = st.columns((1, 1.4, 1))
    with col_login:
        st.subheader("🔒 Login Sistem")
        st.info("💡 **Akun Demo Calon Klien:**\n- Pemilik: `owner_demo` / `demo123`\n- Admin Gudang: `admin_demo` / `demo123`")
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.button("Masuk ke Aplikasi", use_container_width=True):
            user_bersih = username.strip().lower()
            pass_hash = hash_password(password.strip())
            with engine.connect() as conn:
                hasil = conn.execute(
                    text("SELECT username, role, kode_pabrik FROM tb_master_users WHERE username = :u AND password = :p"),
                    {"u": user_bersih, "p": pass_hash},
                ).fetchone()

                if hasil is None:
                    st.error("Username atau Password salah!")
                elif hasil[1] == "Super Admin":
                    st.session_state.username_aktif = hasil[0]
                    st.session_state.user_role = "Super Admin"
                    st.session_state.kode_pabrik_aktif = "DEMO_RMU"
                    st.session_state.klien_aktif = "PT. AGRO PADI NUSANTARA (DEMO)"
                    st.rerun()
                else:
                    info_pb = conn.execute(
                        text("SELECT nama_pabrik, paket_layanan, status_aktif, tanggal_expired FROM tb_klien_rmu WHERE kode_pabrik = :kp"),
                        {"kp": hasil[2]},
                    ).fetchone()
                    hari_ini = datetime.now().strftime("%Y-%m-%d")
                    if info_pb is None or info_pb[2] != "AKTIF":
                        st.error("⛔ Akses pabrik Anda sedang dinonaktifkan. Hubungi Admin Sistem.")
                    elif info_pb[1] in ("Berlangganan", "Terima Bersih") and info_pb[3] < hari_ini:
                        st.error(f"⏳ Masa aktif paket **{info_pb[1]}** berakhir pada **{info_pb[3]}**. Hubungi Admin untuk perpanjangan.")
                    else:
                        st.session_state.username_aktif = hasil[0]
                        st.session_state.user_role = hasil[1]
                        st.session_state.kode_pabrik_aktif = hasil[2]
                        st.session_state.klien_aktif = info_pb[0]
                        st.rerun()
    st.stop()
# =====================================================================
# PANEL KONTROL SUPER ADMIN (KHUSUS ADMIN REMOTE & MANAJEMEN KLIEN)
# =====================================================================
if st.session_state.user_role == "Super Admin":
    st.sidebar.markdown("### 👑 KONTROL SUPER ADMIN")
    with engine.connect() as conn:
        df_klien_all = pd.read_sql_query(text("SELECT * FROM tb_klien_rmu"), conn)

    pilihan_pabrik = dict(zip(df_klien_all["nama_pabrik"], df_klien_all["kode_pabrik"]))
    nama_terpilih = st.sidebar.selectbox(
        "🏭 Kelola Pabrik (Mode Remote):",
        list(pilihan_pabrik.keys()),
        index=list(pilihan_pabrik.keys()).index(st.session_state.klien_aktif)
        if st.session_state.klien_aktif in pilihan_pabrik else 0,
    )
    if pilihan_pabrik[nama_terpilih] != st.session_state.kode_pabrik_aktif:
        st.session_state.klien_aktif = nama_terpilih
        st.session_state.kode_pabrik_aktif = pilihan_pabrik[nama_terpilih]
        st.rerun()

KODE_AKTIF = st.session_state.kode_pabrik_aktif
NAMA_PABRIK = st.session_state.klien_aktif
with engine.connect() as conn:
    row_cfg = conn.execute(
        text("SELECT tagline, paket_layanan, status_aktif, tanggal_expired, logo_b64 FROM tb_klien_rmu WHERE kode_pabrik = :kp"),
        {"kp": KODE_AKTIF},
    ).fetchone()
TAGLINE_PABRIK = row_cfg[0] if row_cfg else "Sistem Manajemen RMU"
PAKET_AKTIF = row_cfg[1] if row_cfg else "Berlangganan"
EXPIRED_AKTIF = row_cfg[3] if row_cfg else "-"
LOGO_B64_AKTIF = row_cfg[4] if (row_cfg and row_cfg[4]) else ""

# =====================================================================
# HELPER SQL MULTI-TENANT (TERISOLASI PER KODE_PABRIK)
# =====================================================================
def eksekusi_sql(query, params=()):
    with engine.begin() as conn:
        if "?" in query and params:
            parts = query.split("?")
            new_query = ""
            param_dict = {}
            for idx, part in enumerate(parts[:-1]):
                key = f"p{idx}"
                new_query += f"{part}:{key}"
                param_dict[key] = params[idx]
            new_query += parts[-1]
            conn.execute(text(new_query), param_dict)
        else:
            conn.execute(text(query))

def ambil_data(nama_tabel, order_desc=False):
    if nama_tabel not in TABEL_VALID and nama_tabel != "tb_karyawan":
        return pd.DataFrame()
    urut = "ORDER BY id DESC" if order_desc else ""
    with engine.connect() as conn:
        return pd.read_sql_query(
            text(f"SELECT * FROM {nama_tabel} WHERE kode_pabrik = :kp {urut}"),
            conn,
            params={"kp": KODE_AKTIF},
        )

def setup_sistem_tabel():
    tabel_defs = [
        "CREATE TABLE IF NOT EXISTS tb_beli (id INT AUTO_INCREMENT PRIMARY KEY, kode_pabrik VARCHAR(40), tanggal VARCHAR(20), petani VARCHAR(100), berat_kotor DOUBLE, potongan DOUBLE, berat DOUBLE, harga DOUBLE, total DOUBLE)",
        "CREATE TABLE IF NOT EXISTS tb_kering (id INT AUTO_INCREMENT PRIMARY KEY, kode_pabrik VARCHAR(40), tanggal VARCHAR(20), berat_masuk DOUBLE, berat_keluar DOUBLE, biaya DOUBLE, metode VARCHAR(50))",
        "CREATE TABLE IF NOT EXISTS tb_giling (id INT AUTO_INCREMENT PRIMARY KEY, kode_pabrik VARCHAR(40), tanggal VARCHAR(20), gkg DOUBLE, beras DOUBLE, dedak DOUBLE, menir DOUBLE, solar DOUBLE)",
        "CREATE TABLE IF NOT EXISTS tb_jual (id INT AUTO_INCREMENT PRIMARY KEY, kode_pabrik VARCHAR(40), tanggal VARCHAR(20), pembeli VARCHAR(100), komoditas VARCHAR(50), qty DOUBLE, harga DOUBLE, total DOUBLE)",
        "CREATE TABLE IF NOT EXISTS tb_karyawan (id INT AUTO_INCREMENT PRIMARY KEY, kode_pabrik VARCHAR(40), nama VARCHAR(100), sistem_gaji VARCHAR(50))",
        "CREATE TABLE IF NOT EXISTS tb_gaji (id INT AUTO_INCREMENT PRIMARY KEY, kode_pabrik VARCHAR(40), tanggal VARCHAR(20), nama VARCHAR(100), beban_kerja DOUBLE, total_upah DOUBLE)",
        "CREATE TABLE IF NOT EXISTS tb_truk (id INT AUTO_INCREMENT PRIMARY KEY, kode_pabrik VARCHAR(40), tanggal VARCHAR(20), nopol VARCHAR(30), jenis_biaya VARCHAR(50), nominal DOUBLE, rute VARCHAR(150))",
    ]
    for ddl in tabel_defs:
        eksekusi_sql(ddl)

setup_sistem_tabel()

def hitung_stok_gudang():
    df_b = ambil_data("tb_beli")
    df_k = ambil_data("tb_kering")
    df_g = ambil_data("tb_giling")
    df_j = ambil_data("tb_jual")

    beli_gkp = float(df_b["berat"].sum()) if not df_b.empty else 0.0
    masuk_kering = float(df_k["berat_masuk"].sum()) if not df_k.empty else 0.0
    keluar_gkg = float(df_k["berat_keluar"].sum()) if not df_k.empty else 0.0
    masuk_giling = float(df_g["gkg"].sum()) if not df_g.empty else 0.0

    prod_beras = float(df_g["beras"].sum()) if not df_g.empty else 0.0
    prod_dedak = float(df_g["dedak"].sum()) if not df_g.empty else 0.0
    prod_menir = float(df_g["menir"].sum()) if not df_g.empty else 0.0

    jual_beras = float(df_j[df_j["komoditas"].str.contains("Beras", na=False)]["qty"].sum()) if not df_j.empty else 0.0
    jual_dedak = float(df_j[df_j["komoditas"].str.contains("Dedak", na=False)]["qty"].sum()) if not df_j.empty else 0.0
    jual_menir = float(df_j[df_j["komoditas"].str.contains("Menir", na=False)]["qty"].sum()) if not df_j.empty else 0.0

    rendemen_rata = (prod_beras / masuk_giling * 100.0) if masuk_giling > 0 else 0.0

    return {
        "stok_gkp": round(beli_gkp - masuk_kering, 2),
        "stok_gkg": round(keluar_gkg - masuk_giling, 2),
        "stok_beras": round(prod_beras - jual_beras, 2),
        "stok_dedak": round(prod_dedak - jual_dedak, 2),
        "stok_menir": round(prod_menir - jual_menir, 2),
        "rendemen_rata": rendemen_rata,
    }
def unduh_laporan_excel():
    df_b = ambil_data("tb_beli")
    df_k = ambil_data("tb_kering")
    df_g = ambil_data("tb_giling")
    df_j = ambil_data("tb_jual")
    df_gaji = ambil_data("tb_gaji")
    df_truk = ambil_data("tb_truk")

    omset = df_j["total"].sum() if not df_j.empty else 0
    beli_gabah = df_b["total"].sum() if not df_b.empty else 0
    b_kering = df_k["biaya"].sum() if not df_k.empty else 0
    b_solar = df_g["solar"].sum() if not df_g.empty else 0
    b_gaji = df_gaji["total_upah"].sum() if not df_gaji.empty else 0
    b_truk = df_truk["nominal"].sum() if not df_truk.empty else 0
    total_beban = b_kering + b_solar + b_gaji + b_truk
    laba_bersih = omset - (beli_gabah + total_beban)
    pph_final = omset * 0.005

    df_lr = pd.DataFrame({
        f"Komponen Keuangan {NAMA_PABRIK}": [
            "TOTAL PENDAPATAN (OMSET)",
            "  - Penjualan Komoditas",
            "HARGA POKOK PRODUKSI",
            "  - Pembelian Bahan Baku",
            "BEBAN OPERASIONAL PABRIK",
            "  - Biaya Pengeringan",
            "  - Biaya BBM Solar Mesin",
            "  - Beban Gaji Buruh",
            "  - Beban Logistik Truk",
            "LABA BERSIH OPERASIONAL",
            "Estimasi PPh Final (0.5%)",
            "LABA BERSIH SETELAH PAJAK",
        ],
        "Nilai (Rupiah)": [
            omset, omset, beli_gabah, beli_gabah,
            total_beban, b_kering, b_solar, b_gaji, b_truk,
            laba_bersih, pph_final, (laba_bersih - pph_final),
        ],
    })
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_lr.to_excel(writer, sheet_name="Laporan Laba Rugi", index=False)
        df_b.to_excel(writer, sheet_name="Nota Pembelian GKP", index=False)
        df_k.to_excel(writer, sheet_name="Log Susut Pengeringan", index=False)
        df_g.to_excel(writer, sheet_name="Log Hasil Giling GKG", index=False)
        df_j.to_excel(writer, sheet_name="Data Penjualan Mitra", index=False)
        df_gaji.to_excel(writer, sheet_name="Log Gaji Buruh", index=False)
        df_truk.to_excel(writer, sheet_name="Biaya Truk Armada", index=False)
    return output.getvalue()

def tampilkan_nota_html(
    judul_nota, nomor_id, tgl_transaksi, kolom_nama, nama_val,
    item_nama, qty, harga, total, info_tambahan="",
):
    logo_nota_html = f"<div style='text-align:center; margin-bottom:6px;'><img src='data:image/png;base64,{LOGO_B64_AKTIF}' style='max-height:48px;'></div>" if LOGO_B64_AKTIF else ""

    nota_html = f"""
        <div id="area-cetak" style="font-family: 'Courier New', monospace; padding: 16px; border: 1px solid #1E3A8A; border-radius: 8px; background-color: #FFFFFF; max-width: 420px; color: #0F172A;">
        {logo_nota_html}
        <div style="text-align: center; font-weight: bold; font-size: 16px; color: #1E3A8A;">{NAMA_PABRIK}</div>
        <div style="text-align: center; font-size: 11px; color: #475569;">{TAGLINE_PABRIK}</div>
        <hr style="border: none; border-top: 1px dashed #94A3B8; margin: 8px 0;">
        <div style="text-align: center; font-weight: bold; font-size: 13px; text-transform: uppercase;">{judul_nota}</div>
        <table style="width: 100%; font-size: 12px; margin-top: 6px;">
            <tr><td><b>No. Nota</b></td><td>: #000{nomor_id}</td></tr>
            <tr><td><b>Tanggal</b></td><td>: {tgl_transaksi}</td></tr>
            <tr><td><b>{kolom_nama}</b></td><td>: {nama_val}</td></tr>
        </table>
        <hr style="border: none; border-top: 1px dashed #94A3B8; margin: 8px 0;">
        <table style="width: 100%; font-size: 12px; text-align: left;">
            <tr style="color: #1E3A8A; font-weight: bold;"><th>Produk</th><th>Netto</th><th style="text-align: right;">Harga</th></tr>
            <tr><td>{item_nama}</td><td>{qty:,.1f} Kg</td><td style="text-align: right;">Rp {harga:,.0f}</td></tr>
        </table>
        {info_tambahan}
        <hr style="border: none; border-top: 1px dashed #94A3B8; margin: 8px 0;">
        <div style="text-align: right; font-weight: bold; font-size: 14px; color: #1E3A8A;">TOTAL: Rp {total:,.0f}</div>
        <table style="width: 100%; font-size: 11px; text-align: center; color: #475569; margin-top: 22px;">
            <tr><td>Petugas Lapangan<br><br><br>( ................ )</td><td>Saksi / Mitra<br><br><br>( {nama_val} )</td></tr>
        </table>
    </div>
    <button onclick="cetakNota()" style="margin-top: 10px; background-color: #1E3A8A; color: white; border: none; padding: 8px 16px; border-radius: 6px; cursor: pointer; font-weight: bold; font-family: sans-serif;">
        🖨️ Cetak Nota / Struk
    </button>
    <script>
    function cetakNota() {{
        var isi = document.getElementById('area-cetak').outerHTML;
        var win = window.open('', '', 'height=600,width=500');
        win.document.write('<html><head><title>Cetak Nota - {NAMA_PABRIK}</title></head><body style="display:flex;justify-content:center;padding-top:20px;">');
        win.document.write(isi);
        win.document.write('</body></html>');
        win.document.close();
        win.focus();
        win.print();
        win.close();
    }}
    </script>
    """
    components.html(nota_html, height=430)

def blok_hapus_aman(nama_tabel, daftar_id, kunci_widget):
    if nama_tabel not in TABEL_VALID:
        st.error("Tabel tidak valid!")
        return
    st.markdown("**🗑️ Penghapusan Data (Khusus Pemilik / Super Admin)**")
    id_hapus = st.selectbox("Pilih ID Data yang akan Dihapus:", daftar_id, key=f"sel_{kunci_widget}")
    konfirmasi = st.checkbox(f"Saya yakin ingin menghapus ID #{id_hapus} secara permanen", key=f"chk_{kunci_widget}")
    if st.button("Hapus Data Terpilih", type="primary", disabled=not konfirmasi, key=f"btn_{kunci_widget}"):
        eksekusi_sql(f"DELETE FROM {nama_tabel} WHERE id = ? AND kode_pabrik = ?", (id_hapus, KODE_AKTIF))
        st.success(f"Data ID #{id_hapus} berhasil dihapus!")
        st.rerun()
# =====================================================================
# NAVIGASI SIDEBAR
# =====================================================================
IS_OWNER_OR_SA = st.session_state.user_role in ("Pemilik", "Super Admin")

if "menu_aktif" not in st.session_state:
    st.session_state.menu_aktif = (
        "📊 Dashboard Finansial" if IS_OWNER_OR_SA else "🛒 Pembelian Gabah (GKP)"
    )
if LOGO_B64_AKTIF:
    st.sidebar.markdown(
        f"<div style='text-align:center; margin-bottom:8px;'><img src='data:image/png;base64,{LOGO_B64_AKTIF}' style='max-height:80px; border-radius:8px;'></div>",
        unsafe_allow_html=True,
    )

st.sidebar.markdown(
    f"<h3 style='text-align: center; color: #F59E0B;'>🌾 {NAMA_PABRIK}</h3>",
    unsafe_allow_html=True,
)
st.sidebar.markdown(
    f"<p style='text-align: center; font-size: 12px;'>User: <b>{st.session_state.username_aktif}</b><br>"
    f"Akses: <b>{st.session_state.user_role}</b> | Paket: <b>{PAKET_AKTIF}</b></p>",
    unsafe_allow_html=True,
)

if st.sidebar.button("🔓 Keluar Sistem (Logout)", use_container_width=True):
    for k_reset in ["user_role", "klien_aktif", "kode_pabrik_aktif", "username_aktif"]:
        st.session_state[k_reset] = None
    st.rerun()

st.sidebar.title("📁 MENU OPERASIONAL")
if st.session_state.user_role == "Super Admin":
    list_menu = (
        "👑 Manajemen Klien & Paket",
        "📊 Dashboard Finansial",
        "🛒 Pembelian Gabah (GKP)",
        "☀️ Pengeringan (Oven/Jemur)",
        "🚜 Penggilingan (Produksi)",
        "💰 Invoice Penjualan",
        "👥 Manajemen Gaji Buruh",
        "🚚 Logistik Armada Truk",
    )
elif st.session_state.user_role == "Pemilik":
    list_menu = (
        "📊 Dashboard Finansial",
        "🛒 Pembelian Gabah (GKP)",
        "☀️ Pengeringan (Oven/Jemur)",
        "🚜 Penggilingan (Produksi)",
        "💰 Invoice Penjualan",
        "👥 Manajemen Gaji Buruh",
        "🚚 Logistik Armada Truk",
    )
else:
    list_menu = (
        "🛒 Pembelian Gabah (GKP)",
        "☀️ Pengeringan (Oven/Jemur)",
        "🚜 Penggilingan (Produksi)",
        "💰 Invoice Penjualan",
        "🚚 Logistik Armada Truk",
    )

halaman = st.sidebar.radio("Pilih Menu:", list_menu, key="pilihan_sidebar")
st.sidebar.markdown("---")
with st.sidebar.expander("🔑 Ganti Username / Password"):
    user_baru = st.text_input("Username Baru", value=st.session_state.username_aktif, key="cfg_usr_baru").strip().lower()
    pass_lama = st.text_input("Password Lama (Verifikasi)", type="password", key="cfg_pwd_lama").strip()
    pass_baru = st.text_input("Password Baru", type="password", key="cfg_pwd_baru").strip()

    if st.button("Simpan Perubahan Akun", use_container_width=True, key="btn_simpan_akun"):
        if not user_baru or not pass_lama or not pass_baru:
            st.error("Semua kolom wajib diisi!")
        elif len(pass_baru) < 5:
            st.error("Password baru minimal 5 karakter!")
        else:
            with engine.begin() as conn:
                cek_lama = conn.execute(
                    text("SELECT id FROM tb_master_users WHERE username = :u AND password = :p"),
                    {"u": st.session_state.username_aktif, "p": hash_password(pass_lama)},
                ).fetchone()

                if cek_lama is None:
                    st.error("Password lama salah!")
                else:
                    cek_duplikat = conn.execute(
                        text("SELECT id FROM tb_master_users WHERE username = :ub AND id != :uid"),
                        {"ub": user_baru, "uid": cek_lama[0]},
                    ).fetchone()

                    if cek_duplikat is not None:
                        st.error("Username sudah dipakai pengguna lain!")
                    else:
                        conn.execute(
                            text("UPDATE tb_master_users SET username = :ub, password = :pb WHERE id = :uid"),
                            {"ub": user_baru, "pb": hash_password(pass_baru), "uid": cek_lama[0]},
                        )
                        st.session_state.username_aktif = user_baru
                        st.success("✅ Username & Password berhasil diperbarui!")

st.session_state.menu_aktif = halaman
menu_sekarang = st.session_state.menu_aktif

st.markdown(f"<h1 style='color: #1E3A8A;'>🏢 {NAMA_PABRIK}</h1>", unsafe_allow_html=True)
st.markdown(f"<b>Halaman Aktif:</b> {menu_sekarang} | <b>Status Paket:</b> {PAKET_AKTIF} (s/d {EXPIRED_AKTIF})", unsafe_allow_html=True)
st.markdown("---")
stok_saat_ini = hitung_stok_gudang()

# =====================================================================
# KONTEN HALAMAN
# =====================================================================
if menu_sekarang == "👑 Manajemen Klien & Paket" and st.session_state.user_role == "Super Admin":
    st.subheader("👑 Kontrol Klien, Masa Aktif Langganan & Akun Pabrik")
    with engine.connect() as conn:
        df_klien = pd.read_sql_query(text("SELECT * FROM tb_klien_rmu"), conn)
        df_users = pd.read_sql_query(text("SELECT id, username, role, kode_pabrik FROM tb_master_users"), conn)
    st.markdown("**📋 Daftar Pabrik Terdaftar**")
    st.dataframe(df_klien, use_container_width=True)

    c_sa1, c_sa2 = st.columns(2)
    with c_sa1:
        st.markdown("#### ➕ Daftarkan Pabrik Klien Baru")
        with st.form("form_tambah_klien"):
            kd_baru = st.text_input("Kode Pabrik (tanpa spasi, misal: ANUGRAH747)").strip().upper()
            nm_baru = st.text_input("Nama Pabrik (misal: CV. ANUGRAH 747)").strip()
            tg_baru = st.text_input("Tagline Pabrik", value="Pabrik Penggilingan & Oven Padi Modern").strip()
            pkt_baru = st.selectbox("Paket Layanan", ["Berlangganan", "Terima Bersih", "Beli Putus"])
            exp_baru = st.date_input("Masa Aktif Sampai", datetime(2027, 12, 31))
            usr_own = st.text_input("Username Pemilik").strip().lower()
            pwd_own = st.text_input("Password Pemilik", type="password").strip()
            usr_adm = st.text_input("Username Admin Gudang (Opsional)").strip().lower()
            pwd_adm = st.text_input("Password Admin Gudang (Opsional)", type="password").strip()
            if st.form_submit_button("Simpan Klien & Buat Akun"):
                if kd_baru and nm_baru and usr_own and pwd_own:
                    with engine.begin() as conn:
                        conn.execute(
                            text("INSERT INTO tb_klien_rmu VALUES (:k, :n, :t, :p, 'AKTIF', :e, '')"),
                            {"k": kd_baru, "n": nm_baru, "t": tg_baru, "p": pkt_baru, "e": exp_baru.strftime("%Y-%m-%d")},
                        )
                        conn.execute(
                            text("INSERT INTO tb_master_users (username, password, role, kode_pabrik) VALUES (:u, :pw, 'Pemilik', :k)"),
                            {"u": usr_own, "pw": hash_password(pwd_own), "k": kd_baru},
                        )
                        if usr_adm and pwd_adm:
                            conn.execute(
                                text("INSERT INTO tb_master_users (username, password, role, kode_pabrik) VALUES (:u, :pw, 'Admin Gudang', :k)"),
                                {"u": usr_adm, "pw": hash_password(pwd_adm), "k": kd_baru},
                            )
                    st.success(f"✅ Pabrik {nm_baru} ({pkt_baru}) berhasil didaftarkan!")
                    st.rerun()

    with c_sa2:
        st.markdown("#### 🔄 Edit Profil, Logo & Masa Aktif Pabrik")
        with st.form("form_update_klien"):
            pilih_kd = st.selectbox("Pilih Kode Pabrik:", df_klien["kode_pabrik"].tolist())
            row_terpilih = df_klien[df_klien["kode_pabrik"] == pilih_kd].iloc[0]
            nama_upd = st.text_input("Nama Perusahaan:", value=row_terpilih["nama_pabrik"]).strip()
            tagline_upd = st.text_input("Tagline Perusahaan:", value=row_terpilih["tagline"]).strip()
            file_logo = st.file_uploader("Upload Logo Baru (PNG/JPG, maks 500 KB):", type=["png", "jpg", "jpeg"])
            status_baru = st.selectbox("Status Akses:", ["AKTIF", "NONAKTIF"])
            paket_upd = st.selectbox("Ubah Paket:", ["Berlangganan", "Terima Bersih", "Beli Putus"])
            tgl_exp_baru = st.date_input("Perpanjang Expired Sampai:", datetime(2027, 12, 31))
            if st.form_submit_button("Simpan Perubahan Pabrik"):
                with engine.begin() as conn:
                    if file_logo is not None:
                        b64_str = base64.b64encode(file_logo.read()).decode("utf-8")
                        conn.execute(
                            text("UPDATE tb_klien_rmu SET nama_pabrik=:n, tagline=:t, status_aktif=:s, paket_layanan=:p, tanggal_expired=:e, logo_b64=:lg WHERE kode_pabrik=:k"),
                            {"n": nama_upd, "t": tagline_upd, "s": status_baru, "p": paket_upd, "e": tgl_exp_baru.strftime("%Y-%m-%d"), "lg": b64_str, "k": pilih_kd},
                        )
                    else:
                        conn.execute(
                            text("UPDATE tb_klien_rmu SET nama_pabrik=:n, tagline=:t, status_aktif=:s, paket_layanan=:p, tanggal_expired=:e WHERE kode_pabrik=:k"),
                            {"n": nama_upd, "t": tagline_upd, "s": status_baru, "p": paket_upd, "e": tgl_exp_baru.strftime("%Y-%m-%d"), "k": pilih_kd},
                        )
                if pilih_kd == KODE_AKTIF:
                    st.session_state.klien_aktif = nama_upd
                st.success("✅ Nama, logo, dan masa aktif perusahaan berhasil diperbarui!")
                st.rerun()

    st.markdown("**👥 Daftar Akun Pengguna Semua Pabrik**")
    st.dataframe(df_users, use_container_width=True)
elif menu_sekarang == "📊 Dashboard Finansial" and IS_OWNER_OR_SA:
    df_b = ambil_data("tb_beli")
    df_k = ambil_data("tb_kering")
    df_g = ambil_data("tb_giling")
    df_j = ambil_data("tb_jual")
    df_gaji = ambil_data("tb_gaji")
    df_truk = ambil_data("tb_truk")

    omset = df_j["total"].sum() if not df_j.empty else 0
    beli_gabah = df_b["total"].sum() if not df_b.empty else 0
    b_kering = df_k["biaya"].sum() if not df_k.empty else 0
    b_solar = df_g["solar"].sum() if not df_g.empty else 0
    b_gaji = df_gaji["total_upah"].sum() if not df_gaji.empty else 0
    b_truk = df_truk["nominal"].sum() if not df_truk.empty else 0
    total_beban = b_kering + b_solar + b_gaji + b_truk
    laba_bersih = omset - (beli_gabah + total_beban)

    st.markdown(
        f"""
    <div style="display: flex; gap: 15px; margin-bottom: 20px;">
        <div style="flex: 1; background: linear-gradient(135deg, #EFF6FF, #DBEAFE); padding: 20px; border-radius: 12px; border-left: 6px solid #2563EB;">
            <div style="font-size: 12px; color: #1E40AF; font-weight: bold;">🛒 TOTAL MODAL GABAH</div>
            <div style="font-size: 22px; color: #1E3A8A; font-weight: 800; margin-top: 5px;">Rp {beli_gabah:,.0f}</div>
        </div>
        <div style="flex: 1; background: linear-gradient(135deg, #ECFDF5, #D1FAE5); padding: 20px; border-radius: 12px; border-left: 6px solid #10B981;">
            <div style="font-size: 12px; color: #065F46; font-weight: bold;">💰 TOTAL OMSET PENJUALAN</div>
            <div style="font-size: 22px; color: #064E3B; font-weight: 800; margin-top: 5px;">Rp {omset:,.0f}</div>
        </div>
        <div style="flex: 1; background: linear-gradient(135deg, #FFFBEB, #FEF3C7); padding: 20px; border-radius: 12px; border-left: 6px solid #F59E0B;">
            <div style="font-size: 12px; color: #92400E; font-weight: bold;">📈 LABA OPERASIONAL</div>
            <div style="font-size: 22px; color: #78350F; font-weight: 800; margin-top: 5px;">Rp {laba_bersih:,.0f}</div>
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )

    st.subheader("📦 Monitor Stok Fisik Gudang & Rendemen RMU")
    s1, s2, s3, s4, s5 = st.columns(5)
    s1.metric("Stok Gabah Basah (GKP)", f"{stok_saat_ini['stok_gkp']:,.0f} Kg")
    s2.metric("Stok Gabah Kering (GKG)", f"{stok_saat_ini['stok_gkg']:,.0f} Kg")
    s3.metric("Stok Beras Siap Jual", f"{stok_saat_ini['stok_beras']:,.0f} Kg")
    s4.metric(
        "Stok Dedak & Menir",
        f"{(stok_saat_ini['stok_dedak'] + stok_saat_ini['stok_menir']):,.0f} Kg",
    )
    s5.metric("Rendemen Giling Rata-rata", f"{stok_saat_ini['rendemen_rata']:.2f} %")
    st.markdown("---")

    c1, c2 = st.columns(2)
    with c1:
        if (beli_gabah + b_gaji + b_solar + b_kering + b_truk) > 0:
            fig = px.pie(
                names=[
                    "Beli Gabah",
                    "Gaji Buruh",
                    "Solar Mesin",
                    "Biaya Kering",
                    "Kas Truk",
                ],
                values=[beli_gabah, b_gaji, b_solar, b_kering, b_truk],
                hole=0.4,
                color_discrete_sequence=px.colors.sequential.YlOrBr,
                title="Proporsi Alokasi Biaya Pabrik",
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("💡 Belum ada data keuangan.")
    with c2:
        st.write("<b>Unduh Dokumen Laporan Keuangan</b>", unsafe_allow_html=True)
        nama_file_xls = f"Laporan_Keuangan_{NAMA_PABRIK.replace(' ', '_').replace('.', '')}.xlsx"
        st.download_button(
            label=f"🟢 Download Excel Keuangan {NAMA_PABRIK}",
            data=unduh_laporan_excel(),
            file_name=nama_file_xls,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

elif menu_sekarang == "🛒 Pembelian Gabah (GKP)":
    st.subheader("Input Transaksi Timbangan Masuk")
    with st.form("form_beli_segar"):
        cx1, cx2 = st.columns(2)
        inp_tgl = cx1.date_input("Tanggal Transaksi", datetime.now(), key="fb_tgl")
        inp_petani = cx2.text_input("Nama Petani / Pengepul Pemasok", key="fb_petani")

        cx3, cx4, cx5 = st.columns(3)
        inp_berat_kotor = cx3.number_input("Berat Kotor Timbangan (Kg)", min_value=0.0, step=50.0, key="fb_berat")
        inp_potongan = cx4.number_input("Potongan Karung / Kadar Air (Kg)", min_value=0.0, step=1.0, value=0.0, key="fb_potong")
        inp_harga = cx5.number_input("Harga Beli Sepakat per Kg (Rp)", min_value=0.0, step=100.0, key="fb_harga")

        if st.form_submit_button("Simpan Nota Transaksi"):
            berat_netto = inp_berat_kotor - inp_potongan
            if inp_petani.strip() == "":
                st.error("Nama petani / pemasok wajib diisi.")
            elif berat_netto <= 0:
                st.error("Berat bersih (Netto) harus lebih besar dari 0 Kg!")
            elif inp_harga <= 0:
                st.error("Harga beli per Kg harus diisi!")
            else:
                total_bayar = berat_netto * inp_harga
                eksekusi_sql(
                    "INSERT INTO tb_beli (kode_pabrik, tanggal, petani, berat_kotor, potongan, berat, harga, total) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        KODE_AKTIF,
                        inp_tgl.strftime("%Y-%m-%d"),
                        inp_petani.strip(),
                        inp_berat_kotor,
                        inp_potongan,
                        berat_netto,
                        inp_harga,
                        total_bayar,
                    ),
                )
                st.success(f"Berhasil disimpan! Netto: {berat_netto:,.1f} Kg | Total: Rp {total_bayar:,.0f}")
                st.rerun()

    df_data = ambil_data("tb_beli", order_desc=True)
    st.dataframe(df_data, use_container_width=True)
    if not df_data.empty:
        col_act1, col_act2 = st.columns(2)
        with col_act1:
            id_cetak = st.selectbox("Pilih ID Data untuk Ditampilkan:", df_data["id"].tolist(), key="print_beli")
            row = df_data[df_data["id"] == id_cetak].squeeze()
            info_pot = ""
            if pd.notna(row.get("potongan")) and float(row["potongan"]) > 0:
                info_pot = (
                    f"<div style='font-size:11px; color:#475569; margin-top:4px;'>Bruto:"
                    f" {row['berat_kotor']:,.1f} Kg | Potongan: {row['potongan']:,.1f} Kg</div>"
                )
            tampilkan_nota_html(
                "Nota Pembelian Gabah (GKP)",
                row["id"], row["tanggal"], "Nama Petani", row["petani"],
                "Gabah Kering Panen", row["berat"], row["harga"], row["total"],
                info_tambahan=info_pot,
            )
        with col_act2:
            if IS_OWNER_OR_SA:
                blok_hapus_aman("tb_beli", df_data["id"].tolist(), "del_beli")
elif menu_sekarang == "☀️ Pengeringan (Oven/Jemur)":
    st.subheader("Monitoring Penyusutan Kadar Air Gabah")
    st.info(
        f"📦 **Stok Gabah Basah (GKP) Tersedia di Gudang:**"
        f" **{stok_saat_ini['stok_gkp']:,.0f} Kg**"
    )

    with st.form("form_kering_segar"):
        cx1, cx2, cx3 = st.columns(3)
        inp_tgl = cx1.date_input("Tanggal Proses", datetime.now(), key="fk_tgl")
        inp_gkp = cx2.number_input("Berat GKP Masuk (Kg)", min_value=0.0, step=50.0, key="fk_in")
        inp_gkg = cx3.number_input("Berat GKG Akhir (Kg)", min_value=0.0, step=50.0, key="fk_out")
        cx4, cx5 = st.columns(2)
        inp_biaya = cx4.number_input("Biaya Operasional (Rp)", min_value=0.0, step=5000.0, key="fk_biaya")
        inp_metode = cx5.selectbox("Metode", ("Penjemuran Sawah", "Mesin Oven Dryer Box"), key="fk_metode")
        if st.form_submit_button("Arsipkan Log Kerja"):
            if inp_gkp <= 0:
                st.error("Berat GKP masuk harus lebih dari 0 Kg.")
            elif inp_gkp > stok_saat_ini["stok_gkp"]:
                st.error(
                    f"❌ Stok GKP tidak mencukupi! Tersedia:"
                    f" {stok_saat_ini['stok_gkp']:,.0f} Kg, diminta: {inp_gkp:,.0f} Kg."
                )
            elif inp_gkg > inp_gkp:
                st.error("❌ Berat GKG akhir tidak boleh lebih besar dari berat GKP masuk!")
            else:
                susut_persen = ((inp_gkp - inp_gkg) / inp_gkp) * 100.0
                eksekusi_sql(
                    "INSERT INTO tb_kering (kode_pabrik, tanggal, berat_masuk, berat_keluar, biaya, metode) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        KODE_AKTIF,
                        inp_tgl.strftime("%Y-%m-%d"),
                        inp_gkp,
                        inp_gkg,
                        inp_biaya,
                        inp_metode,
                    ),
                )
                if susut_persen > 14.0:
                    st.warning(
                        f"⚠️ Tersimpan! Susut air mencapai {susut_persen:.2f}% (di atas batas normal 14%)."
                    )
                else:
                    st.success(f"Berhasil! Susut pengeringan: {susut_persen:.2f}%")
                st.rerun()

    df_data = ambil_data("tb_kering", order_desc=True)
    st.dataframe(df_data, use_container_width=True)
    if IS_OWNER_OR_SA and not df_data.empty:
        blok_hapus_aman("tb_kering", df_data["id"].tolist(), "del_kering")

elif menu_sekarang == "🚜 Penggilingan (Produksi)":
    st.subheader("Hasil Konversi RMU (Rice Milling Unit)")
    st.info(
        f"📦 **Stok Gabah Kering Giling (GKG) Tersedia:**"
        f" **{stok_saat_ini['stok_gkg']:,.0f} Kg**"
    )

    with st.form("form_giling_segar"):
        cx1, cx2, cx3 = st.columns(3)
        inp_tgl = cx1.date_input("Tanggal Operasional", datetime.now(), key="fg_tgl")
        inp_gkg = cx2.number_input("Bahan Baku GKG Masuk (Kg)", min_value=0.0, step=50.0, key="fg_in")
        inp_beras = cx3.number_input("Hasil Jadi Beras (Kg)", min_value=0.0, step=50.0, key="fg_out")
        cx4, cx5, cx6 = st.columns(3)
        inp_dedak = cx4.number_input("Hasil Dedak (Kg)", min_value=0.0, step=10.0, key="fg_ddk")
        inp_menir = cx5.number_input("Hasil Menir (Kg)", min_value=0.0, step=10.0, key="fg_mnr")
        inp_solar = cx6.number_input("Biaya Solar (Rp)", min_value=0.0, step=5000.0, key="fg_slr")
        if st.form_submit_button("Simpan Hasil Produksi"):
            if inp_gkg <= 0:
                st.error("Bahan baku GKG masuk harus lebih dari 0 Kg.")
            elif inp_gkg > stok_saat_ini["stok_gkg"]:
                st.error(
                    f"❌ Stok GKG tidak mencukupi! Tersedia:"
                    f" {stok_saat_ini['stok_gkg']:,.0f} Kg, diminta: {inp_gkg:,.0f} Kg."
                )
            elif (inp_beras + inp_dedak + inp_menir) > inp_gkg:
                st.error("❌ Total hasil giling (Beras + Dedak + Menir) melebihi berat GKG masuk!")
            else:
                rendemen_persen = (inp_beras / inp_gkg) * 100.0
                eksekusi_sql(
                    "INSERT INTO tb_giling (kode_pabrik, tanggal, gkg, beras, dedak, menir, solar) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        KODE_AKTIF,
                        inp_tgl.strftime("%Y-%m-%d"),
                        inp_gkg,
                        inp_beras,
                        inp_dedak,
                        inp_menir,
                        inp_solar,
                    ),
                )
                if rendemen_persen < 62.0:
                    st.warning(
                        f"⚠️ Tersimpan! Rendemen giling {rendemen_persen:.2f}% (di bawah standar 62%). Periksa setelan polisher / kadar air GKG."
                    )
                else:
                    st.success(f"Berhasil! Rendemen giling: {rendemen_persen:.2f}%")
                st.rerun()

    df_data = ambil_data("tb_giling", order_desc=True)
    st.dataframe(df_data, use_container_width=True)
    if IS_OWNER_OR_SA and not df_data.empty:
        blok_hapus_aman("tb_giling", df_data["id"].tolist(), "del_giling")
elif menu_sekarang == "💰 Invoice Penjualan":
    st.subheader("Invoice & Penjualan Komoditas Hasil Giling")
    st.info(
        f"📦 **Stok Siap Jual:** Beras = **{stok_saat_ini['stok_beras']:,.0f}"
        f" Kg** | Dedak = **{stok_saat_ini['stok_dedak']:,.0f} Kg** | Menir ="
        f" **{stok_saat_ini['stok_menir']:,.0f} Kg**"
    )

    with st.form("form_jual_segar"):
        cx1, cx2, cx3 = st.columns(3)
        inp_tgl = cx1.date_input("Tanggal Pengiriman", datetime.now(), key="fj_tgl")
        inp_pembeli = cx2.text_input("Nama Pembeli", key="fj_nama")
        inp_produk = cx3.selectbox(
            "Produk Dijual",
            (
                "Beras Premium Kepala",
                "Beras Medium Sawah",
                "Dedak Bekatul Halus",
                "Menir Padi",
            ),
            key="fj_prod",
        )
        cx4, cx5 = st.columns(2)
        inp_qty = cx4.number_input("Volume (Kg)", min_value=0.0, step=50.0, key="fj_qty")
        inp_harga = cx5.number_input("Harga Per Kg (Rp)", min_value=0.0, step=100.0, key="fj_prc")
        if st.form_submit_button("Validasi Nota"):
            stok_item = (
                stok_saat_ini["stok_beras"]
                if "Beras" in inp_produk
                else (
                    stok_saat_ini["stok_dedak"]
                    if "Dedak" in inp_produk
                    else stok_saat_ini["stok_menir"]
                )
            )
            if inp_pembeli.strip() == "" or inp_qty <= 0:
                st.error("Nama pembeli dan volume penjualan wajib diisi.")
            elif inp_qty > stok_item:
                st.error(
                    f"❌ Stok {inp_produk} tidak mencukupi! Tersedia:"
                    f" {stok_item:,.0f} Kg, diminta: {inp_qty:,.0f} Kg."
                )
            else:
                eksekusi_sql(
                    "INSERT INTO tb_jual (kode_pabrik, tanggal, pembeli, komoditas, qty, harga, total) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        KODE_AKTIF,
                        inp_tgl.strftime("%Y-%m-%d"),
                        inp_pembeli.strip(),
                        inp_produk,
                        inp_qty,
                        inp_harga,
                        inp_qty * inp_harga,
                    ),
                )
                st.success("Valid!")
                st.rerun()

    df_data = ambil_data("tb_jual", order_desc=True)
    st.dataframe(df_data, use_container_width=True)
    if not df_data.empty:
        col_inv1, col_act2 = st.columns(2)
        with col_inv1:
            id_cetak = st.selectbox("Pilih ID Invoice untuk Dicetak:", df_data["id"].tolist(), key="print_jual")
            row = df_data[df_data["id"] == id_cetak].squeeze()
            tampilkan_nota_html(
                "Invoice Penjualan Komoditas",
                row["id"], row["tanggal"], "Nama Pembeli", row["pembeli"],
                row["komoditas"], row["qty"], row["harga"], row["total"],
            )
        with col_act2:
            if IS_OWNER_OR_SA:
                blok_hapus_aman("tb_jual", df_data["id"].tolist(), "del_jual")

elif menu_sekarang == "👥 Manajemen Gaji Buruh" and IS_OWNER_OR_SA:
    st.subheader("Buku Penggajian Tenaga Kerja Pabrik")
    col_kiri, col_kanan = st.columns(2)
    with col_kiri:
        st.write("<b>Registrasi Karyawan Baru</b>", unsafe_allow_html=True)
        reg_nama = st.text_input("Nama Karyawan", key="fkr_nama")
        reg_sistem = st.selectbox("Sistem Gaji", ("Buruh Borongan Giling", "Staff Tetap"), key="fkr_sis")
        if st.button("Daftarkan Pekerja Baru", key="fkr_btn"):
            if reg_nama.strip() != "":
                eksekusi_sql(
                    "INSERT INTO tb_karyawan (kode_pabrik, nama, sistem_gaji) VALUES (?, ?, ?)",
                    (KODE_AKTIF, reg_nama.strip(), reg_sistem),
                )
                st.success("Tersimpan!")
                st.rerun()
    with col_kanan:
        st.write("<b>Input Pembayaran Gaji</b>", unsafe_allow_html=True)
        df_list = ambil_data("tb_karyawan")
        if not df_list.empty:
            p_nama = st.selectbox("Pilih Pekerja", df_list["nama"].tolist(), key="fgj_nama")
            inp_kerja = st.number_input("Beban Kerja", min_value=0.0, step=1.0, key="fgj_beban")
            inp_upah = st.number_input("Total Gaji (Rp)", min_value=0.0, step=5000.0, key="fgj_upah")
            if st.button("Bukukan Kas Keluar", key="fgj_btn"):
                if inp_kerja > 0:
                    eksekusi_sql(
                        "INSERT INTO tb_gaji (kode_pabrik, tanggal, nama, beban_kerja, total_upah) VALUES (?, ?, ?, ?, ?)",
                        (KODE_AKTIF, datetime.now().strftime("%Y-%m-%d"), p_nama, inp_kerja, inp_upah),
                    )
                    st.success("Berhasil!")
                    st.rerun()
        else:
            st.info("Daftarkan nama karyawan terlebih dahulu di sebelah kiri.")

    df_data = ambil_data("tb_gaji", order_desc=True)
    st.dataframe(df_data, use_container_width=True)
    if not df_data.empty:
        blok_hapus_aman("tb_gaji", df_data["id"].tolist(), "del_gaji")

elif menu_sekarang == "🚚 Logistik Armada Truk":
    st.subheader("Pengeluaran Kas Distribusi Truk Logistik")
    with st.form("form_truk_segar"):
        cx1, cx2, cx3 = st.columns(3)
        inp_tgl = cx1.date_input("Tanggal", datetime.now(), key="ft_tgl")
        inp_nopol = cx2.text_input("No. Polisi Truk", key="ft_nopol")
        inp_jenis = cx3.selectbox(
            "Kategori Biaya",
            (
                "Solar Logistik",
                "Uang Saku Driver",
                "Perawatan Truk",
                "Tol & Timbangan",
            ),
            key="ft_jenis",
        )
        cx4, cx5 = st.columns(2)
        inp_nominal = cx4.number_input("Nominal (Rp)", min_value=0.0, step=5000.0, key="ft_nominal")
        inp_rute = cx5.text_input("Keterangan Rute", key="ft_rute")
        if st.form_submit_button("Simpan Kas"):
            if inp_nopol.strip() != "" and inp_nominal > 0:
                eksekusi_sql(
                    "INSERT INTO tb_truk (kode_pabrik, tanggal, nopol, jenis_biaya, nominal, rute) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        KODE_AKTIF,
                        inp_tgl.strftime("%Y-%m-%d"),
                        inp_nopol.strip(),
                        inp_jenis,
                        inp_nominal,
                        inp_rute.strip(),
                    ),
                )
                st.success("Dicatat!")
                st.rerun()

    df_data = ambil_data("tb_truk", order_desc=True)
    st.dataframe(df_data, use_container_width=True)
    if IS_OWNER_OR_SA and not df_data.empty:
        blok_hapus_aman("tb_truk", df_data["id"].tolist(), "del_truk")
