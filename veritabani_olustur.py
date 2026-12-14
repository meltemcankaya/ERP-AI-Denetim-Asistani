import sqlite3

# 1. Veritabanı dosyasını oluştur ve bağlan
baglanti = sqlite3.connect("uretim_erp.db")
imlec = baglanti.cursor()

# 2. Tabloları oluştur
imlec.executescript("""
DROP TABLE IF EXISTS Stok_Ve_Log_Hareketleri;
DROP TABLE IF EXISTS Uretim_Emirleri;
DROP TABLE IF EXISTS Makineler;
DROP TABLE IF EXISTS Kullanicilar;

CREATE TABLE Kullanicilar (
    kullanici_id INT PRIMARY KEY,
    ad_soyad VARCHAR(100),
    departman VARCHAR(50),
    yetki_seviyesi INT,
    aktif_mi BOOLEAN
);

CREATE TABLE Makineler (
    makine_id INT PRIMARY KEY,
    makine_adi VARCHAR(100),
    risk_sinifi VARCHAR(20),
    son_isg_bakim_tarihi DATE,
    periyodik_bakim_gun INT,
    isg_onayi_var_mi BOOLEAN
);

CREATE TABLE Uretim_Emirleri (
    emir_id INT PRIMARY KEY,
    makine_id INT,
    operator_id INT,
    urun_kodu VARCHAR(50),
    planlanan_miktar DECIMAL(10,2),
    uretilen_miktar DECIMAL(10,2),
    fire_miktari DECIMAL(10,2),
    baslangic_zamani TIMESTAMP
);

CREATE TABLE Stok_Ve_Log_Hareketleri (
    log_id INT PRIMARY KEY,
    kullanici_id INT,
    islem_tipi VARCHAR(50),
    etkilenen_kalem VARCHAR(50),
    miktar_veya_tutar DECIMAL(12,2),
    islem_zamani TIMESTAMP,
    ip_adresi VARCHAR(45)
);
""")

# 3. Sentetik Fabrika Verilerini Ekle (İçinde gizli anomaliler var)
imlec.executescript("""
-- Kullanıcılar (Ahmet Yılmaz pasif/işten ayrılmış kullanıcı)
INSERT INTO Kullanicilar VALUES (1, 'Mehmet Demir', 'Uretim', 1, 1);
INSERT INTO Kullanicilar VALUES (2, 'Ayse Kaya', 'Planlama', 2, 1);
INSERT INTO Kullanicilar VALUES (3, 'Caner Ozturk', 'Uretim Yonetimi', 3, 1);
INSERT INTO Kullanicilar VALUES (4, 'Ahmet Yilmaz', 'Depo', 1, 0);

-- Makineler (Hidrolik Pres-200T'nin İSG onayı yok ve bakımı gecikmiş!)
INSERT INTO Makineler VALUES (101, 'CNC Torna-01', 'Orta', '2026-11-01', 90, 1);
INSERT INTO Makineler VALUES (102, 'Hidrolik Pres-200T', 'Yuksek', '2026-06-15', 90, 0);
INSERT INTO Makineler VALUES (103, 'Enjeksiyon Hatti-04', 'Yuksek', '2026-12-01', 60, 1);

-- Üretim Emirleri (Emir 5002 yüksek riskli onaysız makinede, Emir 5003'te %15 fire var)
INSERT INTO Uretim_Emirleri VALUES (5001, 101, 1, 'URN-A10', 1000, 990, 10, '2026-12-14 09:30:00');
INSERT INTO Uretim_Emirleri VALUES (5002, 102, 1, 'URN-B20', 500, 495, 5, '2026-12-14 10:15:00');
INSERT INTO Uretim_Emirleri VALUES (5003, 103, 1, 'URN-C30', 2000, 1700, 300, '2026-12-14 11:00:00');

-- Log Hareketleri (Log 9002 pasif kullanıcı ve gece saati, Log 9003 yetki aşımı ile reçete değişikliği)
INSERT INTO Stok_Ve_Log_Hareketleri VALUES (9001, 3, 'Recete_Degisikligi', 'URN-A10', 15000, '2026-12-14 14:20:00', '192.168.1.45');
INSERT INTO Stok_Ve_Log_Hareketleri VALUES (9002, 4, 'Stok_Cikisi', 'HAMMADDE-ALU', 85000, '2026-12-14 02:45:00', '192.168.1.88');
INSERT INTO Stok_Ve_Log_Hareketleri VALUES (9003, 2, 'Recete_Degisikligi', 'URN-B20', 42000, '2026-12-14 16:10:00', '192.168.1.52');
""")

baglanti.commit()
baglanti.close()
print("Basarili! uretim_erp.db veritabani ve ornek fabrika verileri olusturuldu.")
