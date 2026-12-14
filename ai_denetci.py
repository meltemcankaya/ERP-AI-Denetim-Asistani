import sqlite3
import pandas as pd
from google import genai

# 1. Google Gemini AI Bağlantısı
API_KEY = "BURAYA_API_ANAHTARINIZI_YAPISTIRIN"
client = genai.Client(api_key=API_KEY)

# 2. Veritabanına Bağlan ve SQL Anomali Sorgularını Çalıştır
baglanti = sqlite3.connect("uretim_erp.db")

# Sorgu 1: ISO 45001 İSG İhlalleri
sql_isg = """
SELECT ue.emir_id, m.makine_adi, m.risk_sinifi, m.son_isg_bakim_tarihi, k.ad_soyad AS operator, ue.baslangic_zamani
FROM Uretim_Emirleri ue
JOIN Makineler m ON ue.makine_id = m.makine_id
JOIN Kullanicilar k ON ue.operator_id = k.kullanici_id
WHERE m.risk_sinifi = 'Yuksek' AND (m.isg_onayi_var_mi = 0 OR DATE(ue.baslangic_zamani) > DATE(m.son_isg_bakim_tarihi, '+' || m.periyodik_bakim_gun || ' days'));
"""

# Sorgu 2: ISO 27001 Bilgi Güvenliği ve Yetki İhlalleri
sql_guvenlik = """
SELECT l.log_id, k.ad_soyad, k.departman, k.yetki_seviyesi, k.aktif_mi, l.islem_tipi, l.miktar_veya_tutar, l.islem_zamani
FROM Stok_Ve_Log_Hareketleri l
JOIN Kullanicilar k ON l.kullanici_id = k.kullanici_id
WHERE k.aktif_mi = 0 OR (l.islem_tipi IN ('Recete_Degisikligi', 'Fiyat_Guncelleme') AND k.yetki_seviyesi < 3) OR CAST(STRFTIME('%H', l.islem_zamani) AS INTEGER) NOT BETWEEN 8 AND 19;
"""

# Sorgu 3: Süreç ve Fire Anomalileri (Tam sayı bölme hatasına karşı FLOAT dönüşümü eklendi)
sql_fire = """
SELECT ue.emir_id, ue.urun_kodu, m.makine_adi, ue.uretilen_miktar, ue.fire_miktari, 
       ROUND((CAST(ue.fire_miktari AS FLOAT) / ue.uretilen_miktar) * 100, 2) AS fire_yuzdesi
FROM Uretim_Emirleri ue
JOIN Makineler m ON ue.makine_id = m.makine_id
WHERE ue.uretilen_miktar > 0 AND (CAST(ue.fire_miktari AS FLOAT) / ue.uretilen_miktar) > 0.05;
"""

df_isg = pd.read_sql_query(sql_isg, baglanti)
df_guvenlik = pd.read_sql_query(sql_guvenlik, baglanti)
df_fire = pd.read_sql_query(sql_fire, baglanti)
baglanti.close()

# 3. Bulguları Yapay Zekaya Gönder ve Denetçi Raporu İste
prompt = f"""
Sen deneyimli bir ISO 27001 (Bilgi Güvenliği), ISO 45001 (İş Sağlığı ve Güvenliği) Baş Denetçisi ve Endüstri Mühendisisin.
Aşağıda bir üretim şirketinin ERP sisteminden SQL sorguları ile tespit edilmiş kritik anomali kayıtları bulunmaktadır.

1. ISO 45001 (İSG ve Makine Güvenliği) İhlalleri:
{df_isg.to_string(index=False)}

2. ISO 27001 (Erişim Kontrolü ve Veri Güvenliği) İhlalleri:
{df_guvenlik.to_string(index=False)}

3. Operasyonel Süreç ve Fire Anomalileri:
{df_fire.to_string(index=False)}

Görev: Bu bulguları analiz ederek üst yönetim (CEO / Fabrika Direktörü) için maddeler halinde;
- Tespit edilen her bir bulgunun standart/süreç bazlı risk seviyesini (Kritik/Yüksek/Orta),
- İlgili ISO maddesi veya iç kontrol zafiyetini,
- Alınması gereken acil düzeltici ve önleyici faaliyetleri (DÖF)
içeren profesyonel bir Yönetici Denetim Özeti hazırla.
"""

print("ERP verileri tarandi. Yapay Zeka Bas Denetcisi raporu hazirliyor...\n")
cevap = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=prompt,
)


print(cevap.text)
