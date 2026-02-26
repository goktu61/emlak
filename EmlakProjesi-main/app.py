import streamlit as st
import sqlite3
import pandas as pd
import os
import shutil
import time
from scraper import botu_calistir
import database
database.init_db()
st.set_page_config(page_title="Emlak Avcısı Pro", layout="wide")

st.title("🏡 Emlak Avcısı Pro - Detaylı Analiz")
# =========================
# LOGIN / REGISTER SİSTEMİ
# =========================

if "user" not in st.session_state:
    st.session_state.user = None

def kullanici_getir(email, sifre):
    conn = sqlite3.connect("emlak.db")
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, ad FROM users WHERE email = ? AND sifre = ?",
        (email, sifre)
    )
    user = cursor.fetchone()
    conn.close()
    return user

def kullanici_olustur(ad, soyad, telefon, email, sifre):
    conn = sqlite3.connect("emlak.db")
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO users (ad, soyad, telefon, email, sifre)
            VALUES (?, ?, ?, ?, ?)
        """, (ad, soyad, telefon, email, sifre))
        conn.commit()
        conn.close()
        return True
    except:
        conn.close()
        return False


if not st.session_state.user:

    tab1, tab2 = st.tabs(["🔐 Giriş Yap", "📝 Kayıt Ol"])

    with tab1:
        email = st.text_input("Email")
        sifre = st.text_input("Şifre", type="password")

        if st.button("Giriş Yap"):
            user = kullanici_getir(email, sifre)
            if user:
                st.session_state.user = user
                st.success("Giriş başarılı")
                st.rerun()
            else:
                st.error("Hatalı bilgiler")

    with tab2:
        ad = st.text_input("Ad")
        soyad = st.text_input("Soyad")
        telefon = st.text_input("Telefon")
        email_k = st.text_input("Email ", key="reg_email")
        sifre_k = st.text_input("Şifre ", type="password", key="reg_pass")

        if st.button("Kayıt Ol"):
            if kullanici_olustur(ad, soyad, telefon, email_k, sifre_k):
                st.success("Kayıt başarılı, giriş yapabilirsiniz")
            else:
                st.error("Email zaten kayıtlı")

    st.stop()


# Kullanıcı giriş yaptıysa üstte göster
st.success(f"👋 Hoşgeldin {st.session_state.user[1]}")

if st.button("Çıkış Yap"):
    st.session_state.user = None
    st.rerun()
# CSS: Butonları ve görünümü güzelleştirme
st.markdown("""
<style>
    .stButton>button { width: 100%; background-color: #FF4B4B; color: white; border-radius: 5px; }
    /* Silme butonu için koyu kırmızı stil */
    div[data-testid="stSidebar"] .stButton:nth-of-type(3)>button {
        background-color: #8B0000; 
        border: 2px solid white;
    }
</style>
""", unsafe_allow_html=True)

# --- SOL MENÜ ---
with st.sidebar:
    st.header("⚙️ Kontrol Paneli")
    menu = st.radio("📂 Menü", ["İlanlar", "Favorilerim","Karşılaştır"])
    hedef_link = st.text_input("🔗 Sahibinden Linki:", placeholder="https://www.sahibinden.com/...")
    
    # 1. Başlat Butonu
    if st.button("🚀 Analizi Başlat"):
        if hedef_link:
            with st.spinner('🕵️ Ajanlar sahada... Veriler toplanıyor...'):
                sonuc = botu_calistir(hedef_link)
            st.success(sonuc)
            time.sleep(1)
            st.rerun()
        else:
            st.warning("Lütfen önce bir link yapıştırın!")
            
    # 2. Yenile Butonu
    if st.button("🔄 Yenile"):
        st.rerun()

    st.divider()
    
    # 3. Sıfırlama Butonu
    st.warning("⚠️ VERİTABANI YÖNETİMİ")
    if st.button("🗑️ Her Şeyi SİL ve SIFIRLA"):
        try:
            # DB Temizle
            conn = sqlite3.connect("emlak.db")
            cursor = conn.cursor()
            cursor.execute("DELETE FROM ilanlar")
            conn.commit()
            conn.close()
            
            # Resimleri Temizle
            folder = "screenshots"
            if os.path.exists(folder):
                for filename in os.listdir(folder):
                    file_path = os.path.join(folder, filename)
                    try:
                        if os.path.isfile(file_path) or os.path.islink(file_path):
                            os.unlink(file_path)
                        elif os.path.isdir(file_path):
                            shutil.rmtree(file_path)
                    except Exception as e:
                        print(f"Silme hatası: {e}")
            
            st.toast("Veritabanı ve resimler başarıyla temizlendi!", icon="🧹")
            time.sleep(1)
            st.rerun()
        except Exception as e:
            st.error(f"Hata oluştu: {e}")
# =========================
# FAVORİLER SAYFASI
# =========================

if menu == "Favorilerim":

    st.subheader("⭐ Favorilerim")

    user_id = st.session_state.user[0]

    conn = sqlite3.connect("emlak.db")

    query = """
        SELECT ilanlar.*
        FROM ilanlar
        JOIN favorites ON favorites.ilan_no = ilanlar.ilan_no
        WHERE favorites.user_id = ?
        ORDER BY ilanlar.tarih DESC
    """

    df = pd.read_sql(query, conn, params=(user_id,))
    conn.close()

    if df.empty:
        st.info("Henüz favori ilan yok.")
        st.stop()

    for index, row in df.iterrows():

        st.markdown(f"### {row['baslik']}")
        st.markdown(f"💰 {row['fiyat']}")

        if st.button(f"❌ Favoriden Kaldır ({row['ilan_no']})"):
            database.favori_sil(user_id, row['ilan_no'])
            st.rerun()

        st.link_button("🔗 İlana Git", row['link'])

        st.divider()

    st.stop()
# =========================
# KARŞILAŞTIRMA SAYFASI
# =========================

if menu == "Karşılaştır":

    st.subheader("📊 İlan Karşılaştır")

    user_id = st.session_state.user[0]

    conn = sqlite3.connect("emlak.db")

    query = """
        SELECT ilanlar.*
        FROM ilanlar
        JOIN favorites ON favorites.ilan_no = ilanlar.ilan_no
        WHERE favorites.user_id = ?
    """

    df = pd.read_sql(query, conn, params=(user_id,))
    conn.close()

    if df.empty:
        st.info("Karşılaştırmak için önce favori ekleyin.")
        st.stop()

    secilenler = st.multiselect(
        "Karşılaştırmak istediğin ilanları seç",
        df['ilan_no'],
        format_func=lambda x: df[df['ilan_no']==x]['baslik'].values[0]
    )

    if len(secilenler) < 2:
        st.warning("En az 2 ilan seçmelisin.")
        st.stop()

    secili_df = df[df['ilan_no'].isin(secilenler)]

    st.markdown("### 📊 Karşılaştırma Tablosu")

    karsilastirma = secili_df[
        ['ilan_no', 'fiyat', 'm2', 'oda_sayisi', 'tarih']
    ].set_index('ilan_no')

    st.dataframe(karsilastirma.T, use_container_width=True)
       
# --- ANA EKRAN --- #
st.subheader(f"📋 Veritabanındaki İlanlar")

if not os.path.exists("emlak.db"):
    st.info("Veritabanı bulunamadı. Lütfen sol taraftan tarama başlatın.")
    st.stop()

conn = sqlite3.connect("emlak.db")
df = pd.read_sql("SELECT * FROM ilanlar ORDER BY tarih DESC", conn)
conn.close()

if not df.empty:
    st.markdown(f"**Toplam {len(df)} ilan arşivlendi.**")
    for index, row in df.iterrows():
        with st.container():
            col1, col2 = st.columns([1.5, 3])
            
            with col1:
                # Resim Gösterimi (Giriş)
                resim_adi = row['resim_yolu'] # Örn: 12345/1_giris.png
                full_path = os.path.join("screenshots", resim_adi)
                
                if os.path.exists(full_path):
                    st.image(full_path, use_container_width=True, caption="Giriş")
                else:
                    st.warning(f"Giriş fotosu yok.")

                # Harita Gösterimi (Varsa)
                harita_adi = resim_adi.replace("1_giris.png", "2_harita.png")
                harita_path = os.path.join("screenshots", harita_adi)
                
                if os.path.exists(harita_path):
                    with st.expander("🗺️ Harita Görünümü (Tıkla)"):
                        st.image(harita_path, use_container_width=True)

            with col2:
                st.markdown(f"### {row['baslik']}")
                st.markdown(f"## 💰 {row['fiyat']}")
                       # m2 fiyat hesaplama
                try:
                   fiyat_sayi = int(str(row['fiyat']).replace(".", "").replace("TL", "").strip())
                   m2 = float(row['m2'])

                   m2_fiyat = fiyat_sayi / m2

                   ortalama = df['fiyat'].str.replace(".", "").str.replace("TL", "").astype(int).mean() / df['m2'].astype(float).mean()

                   if m2_fiyat < ortalama * 0.9:
                        durum = "🔥 Uygun"
                        renk = "green"
                   elif m2_fiyat > ortalama * 1.1:
                        durum = "⚠️ Pahalı"
                        renk = "red"
                   else:
                        durum = "✅ Normal"
                        renk = "orange"

                   st.markdown(f"**m² Fiyat:** {int(m2_fiyat):,} TL")
                   st.markdown(f"**Durum:** :{renk}[{durum}]")

                except:
                   st.write("m² hesaplanamadı")
                # Metrikler
                c1, c2, c3 = st.columns(3)
                c1.metric("Metrekare", row['m2'])
                c2.metric("Oda Sayısı", row['oda_sayisi'])
                c3.metric("İlan No", row['ilan_no'])
                if st.button(f"⭐ Favorilere Ekle ({row['ilan_no']})"):
                    user_id = st.session_state.user[0]
                    database.favori_ekle(user_id, row['ilan_no'])
                    st.toast("Favorilere eklendi ⭐")
                # Buton ve Tarih
                st.caption(f"📅 Tespit Tarihi: {row['tarih']}")
                st.link_button("🔗 Sahibinden İlanına Git", row['link'])
                
                with st.expander("📝 İlan Açıklaması"):
                    st.write(row['aciklama'])
                
                with st.expander("🏗️ Teknik Özellikler Listesi"):
                    if row['ozellikler']:
                        ozellikler = row['ozellikler'].split(" | ")
                        for ozellik in ozellikler:
                            st.text(f"• {ozellik}")
                    else:
                        st.text("Özellik bilgisi çekilemedi.")
            
            st.divider()
else:
    st.info("📭 Veritabanı boş. Sol menüden bir link yapıştırıp 'Başlat' butonuna bas.")