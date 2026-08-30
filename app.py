import streamlit as st
import pandas as pd
import requests
from datetime import datetime

# --- KONFIGURASI HALAMAN ---
st.set_page_config(page_title="Buku Kas Pribadi", layout="wide")
st.title("💸 Catatan Pendapatan & Pengeluaran")

# --- VALIDASI KREDENSIAL JSONBIN ---
# Menggunakan try-except untuk menangkap error jika penamaan key tidak sesuai
try:
    # Pastikan huruf besar/kecil di secrets.toml sama persis dengan yang di bawah ini
    BIN_ID = st.secrets["jsonbin"]["bin_id"]
    API_KEY = st.secrets["jsonbin"]["api_key"]
    URL = f"https://api.jsonbin.io/v3/b/{BIN_ID}"

    HEADERS = {
        "X-Master-Key": API_KEY,
        "Content-Type": "application/json"
    }
except KeyError as e:
    st.error(f"Kunci Rahasia (Secret Key) tidak ditemukan: {e}")
    st.warning("Pastikan format di Streamlit Cloud Secrets sama persis (perhatikan huruf besar/kecil).")
    st.stop() # Menghentikan aplikasi secara aman tanpa memunculkan error NameError
except Exception as e:
    st.error(f"Terjadi kesalahan sistem: {e}")
    st.stop()

# --- FUNGSI BACA & TULIS KE AWAN ---
def load_data():
    try:
        response = requests.get(URL, headers=HEADERS)
        if response.status_code == 200:
            return response.json().get("record", [])
        return []
    except Exception as e:
        st.error(f"Gagal mengambil data: {e}")
        return []

def save_data(data):
    try:
        response = requests.put(URL, json=data, headers=HEADERS)
        if response.status_code == 200:
            return True
        else:
            st.error(f"Detail Error API: Kode {response.status_code} | {response.text}")
            return False
    except Exception as e:
        st.error(f"Gagal koneksi internet: {e}")
        return False

# Memuat data
data = load_data()

# --- TATA LETAK: DUA KOLOM ---
col1, col2 = st.columns([1, 2])

# KOLOM 1: FORMULIR INPUT
with col1:
    st.subheader("Tambah Transaksi")
    with st.form(key="form_transaksi", clear_on_submit=True):
        tanggal = st.date_input("Tanggal", datetime.today())
        tipe = st.radio("Tipe Transaksi", ["Pemasukan", "Pengeluaran"], horizontal=True)
        kategori = st.selectbox("Kategori", ["Gaji", "Makanan", "Transportasi", "Utilitas", "Hiburan", "Lainnya"])
        nominal = st.number_input("Nominal (Rp)", min_value=0, step=10000)
        keterangan = st.text_input("Keterangan")
        
        submit_button = st.form_submit_button(label="Simpan Transaksi")
        
        if submit_button:
            if nominal > 0:
                transaksi_baru = {
                    "tanggal": str(tanggal),
                    "tipe": tipe,
                    "kategori": kategori,
                    "nominal": nominal,
                    "keterangan": keterangan
                }
                data.append(transaksi_baru)
                
                if save_data(data):
                    st.success("Transaksi berhasil disimpan ke awan!")
                    st.rerun()
                else:
                    st.error("Terjadi kesalahan saat menyimpan ke awan.")
            else:
                st.error("Nominal harus lebih dari 0!")

# KOLOM 2: RINGKASAN & TABEL
with col2:
    st.subheader("Ringkasan Keuangan")
    
    if len(data) > 0:
        df = pd.DataFrame(data)
        
        # Pengamanan: Pastikan kolom nominal bertipe numerik sebelum dijumlahkan
        df['nominal'] = pd.to_numeric(df['nominal'], errors='coerce').fillna(0)
        
        total_masuk = df[df['tipe'] == 'Pemasukan']['nominal'].sum()
        total_keluar = df[df['tipe'] == 'Pengeluaran']['nominal'].sum()
        saldo = total_masuk - total_keluar
        
        metrik_1, metrik_2, metrik_3 = st.columns(3)
        metrik_1.metric("Pemasukan", f"Rp {total_masuk:,.0f}")
        metrik_2.metric("Pengeluaran", f"Rp {total_keluar:,.0f}")
        metrik_3.metric("Sisa Saldo", f"Rp {saldo:,.0f}")
        
        st.divider()
        
        st.markdown("**Riwayat Transaksi**")
        df_tampil = df.sort_values(by="tanggal", ascending=False).reset_index(drop=True)
        st.dataframe(df_tampil, use_container_width=True)
    else:
        st.info("Belum ada data transaksi. Silakan input transaksi pertama Anda!")
