import sqlite3


def init_db():
    conn = sqlite3.connect("emlak.db")
    cursor = conn.cursor()

    # --- İLANLAR ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ilanlar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ilan_no TEXT UNIQUE,
            baslik TEXT,
            fiyat TEXT,
            link TEXT,
            resim_yolu TEXT,
            aciklama TEXT,
            ozellikler TEXT,
            m2 TEXT,
            oda_sayisi TEXT,
            tarih DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # --- KULLANICILAR ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad TEXT,
            soyad TEXT,
            email TEXT UNIQUE,
            telefon TEXT,
            sifre TEXT,
            kayit_tarihi DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # --- FAVORİLER ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            ilan_no TEXT,
            eklenme_tarihi DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, ilan_no),
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (ilan_no) REFERENCES ilanlar(ilan_no)
        )
    """)

    # --- FİYAT GEÇMİŞİ ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fiyat_gecmisi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ilan_no TEXT,
            eski_fiyat TEXT,
            yeni_fiyat TEXT,
            degisim_tarihi DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()
    print("✅ Veritabanı hazır.")


# =========================
# FAVORİ İŞLEMLERİ
# =========================

def favori_ekle(user_id: int, ilan_no: str):
    conn = sqlite3.connect("emlak.db")
    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR IGNORE INTO favorites (user_id, ilan_no)
        VALUES (?, ?)
    """, (user_id, ilan_no))

    conn.commit()
    conn.close()


def favori_sil(user_id: int, ilan_no: str):
    conn = sqlite3.connect("emlak.db")
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM favorites
        WHERE user_id = ? AND ilan_no = ?
    """, (user_id, ilan_no))

    conn.commit()
    conn.close()


# =========================
# FAVORİLEYEN KULLANICILAR
# =========================

def ilan_favori_kullanicilar(ilan_no: str):
    conn = sqlite3.connect("emlak.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT users.email, users.ad
        FROM favorites
        JOIN users ON users.id = favorites.user_id
        WHERE favorites.ilan_no = ?
    """, (ilan_no,))

    rows = cursor.fetchall()
    conn.close()

    return rows


# =========================
# FİYAT GÜNCELLEME
# =========================

def fiyat_guncelle(ilan_no: str, yeni_fiyat: str):
    conn = sqlite3.connect("emlak.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT fiyat FROM ilanlar WHERE ilan_no = ?",
        (ilan_no,)
    )

    row = cursor.fetchone()

    if not row:
        conn.close()
        return {"degisti": False}

    eski_fiyat = row[0]

    if eski_fiyat != yeni_fiyat:

        cursor.execute("""
            UPDATE ilanlar
            SET fiyat = ?
            WHERE ilan_no = ?
        """, (yeni_fiyat, ilan_no))

        cursor.execute("""
            INSERT INTO fiyat_gecmisi (ilan_no, eski_fiyat, yeni_fiyat)
            VALUES (?, ?, ?)
        """, (ilan_no, eski_fiyat, yeni_fiyat))

        conn.commit()
        conn.close()

        return {
            "degisti": True,
            "eski_fiyat": eski_fiyat,
            "yeni_fiyat": yeni_fiyat
        }

    conn.close()

    return {
        "degisti": False,
        "eski_fiyat": eski_fiyat,
        "yeni_fiyat": yeni_fiyat
    }


# =========================
# TEST
# =========================

if __name__ == "__main__":
    init_db()
# =========================
# KULLANICI İŞLEMLERİ
# =========================

def create_user(ad, soyad, telefon, email, sifre):
    conn = sqlite3.connect("emlak.db")
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO users (ad, soyad, telefon, email, sifre)
        VALUES (?, ?, ?, ?, ?)
    """, (ad, soyad, telefon, email, sifre))

    conn.commit()
    conn.close()


def get_user_by_email(email):
    conn = sqlite3.connect("emlak.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, sifre
        FROM users
        WHERE email = ?
    """, (email,))

    user = cursor.fetchone()
    conn.close()

    return user