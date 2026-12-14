import sqlite3
import pandas as pd
import streamlit as st
from google import genai

# Sayfa Ayarları
st.set_page_config(page_title="ERP AI Baş Denetçi", page_icon="🛡️", layout="wide")
st.title("🛡️ Yapay Zeka Destekli ERP Denetim ve Anomali Paneli")
st.markdown("ISO 45001, ISO 27001 ve Operasyonel Süreç Kontrolleri")

# 1. Google Gemini AI Bağlantısı
API_KEY = st.secrets["GEMINI_API_KEY"]
client = genai.Client(api_key=API_KEY)

# 2. Veritabanı Sorguları
@st.cache_data
def verileri_getir():
    baglanti = sqlite3.connect("uretim_erp.db")
    
    sql_isg = """
    SELECT ue.emir_id, m.makine_adi, m.risk_sinifi, m.son_isg_bakim_tarihi, k.ad_soyad AS operator, ue.baslangic_zamani
    FROM Uretim_Emirleri ue
    JOIN Makineler m ON ue.makine_id = m.makine_id
    JOIN Kullanicilar k ON ue.operator_id = k.kullanici_id
    WHERE m.risk_sinifi = 'Yuksek' AND (m.isg_onayi_var_mi = 0 OR DATE(ue.baslangic_zamani) > DATE(m.son_isg_bakim_tarihi, '+' || m.periyodik_bakim_gun || ' days'));
    """
    
    sql_guvenlik = """
    SELECT l.log_id, k.ad_soyad, k.departman, k.yetki_seviyesi, k.aktif_mi, l.islem_tipi, l.miktar_veya_tutar, l.islem_zamani
    FROM Stok_Ve_Log_Hareketleri l
    JOIN Kullanicilar k ON l.kullanici_id = k.kullanici_id
    WHERE k.aktif_mi = 0 OR (l.islem_tipi IN ('Recete_Degisikligi', 'Fiyat_Guncelleme') AND k.yetki_seviyesi < 3) OR CAST(STRFTIME('%H', l.islem_zamani) AS INTEGER) NOT BETWEEN 8 AND 19;
    """
    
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
    return df_isg, df_guvenlik, df_fire

df_isg, df_guvenlik, df_fire = verileri_getir()

# 3. Üst Özet Kartları (KPI)
col1, col2, col3 = st.columns(3)
col1.metric("ISO 45001 İSG İhlali", f"{len(df_isg)} Kayıt", delta="Kritik", delta_color="inverse")
col2.metric("ISO 27001 Güvenlik İhlali", f"{len(df_guvenlik)} Kayıt", delta="Yüksek Risk", delta_color="inverse")
col3.metric("Fire Anomalisi (>%5)", f"{len(df_fire)} Emir", delta="İnceleme Gerekli", delta_color="off")

st.divider()

# 4. Detay Tabloları (Sekmeli Görünüm)
tab1, tab2, tab3 = st.tabs(["⚠️ ISO 45001 (İSG)", "🔒 ISO 27001 (Güvenlik)", "📉 Fire Anomalileri"])
with tab1:
    st.dataframe(df_isg, use_container_width=True)
with tab2:
    st.dataframe(df_guvenlik, use_container_width=True)
with tab3:
    st.dataframe(df_fire, use_container_width=True)

st.divider()

# 5. Yapay Zeka Raporlama Butonu
if st.button("🤖 Yapay Zeka Baş Denetçi Raporu Oluştur", type="primary"):
    with st.spinner("ERP anomalileri standart maddelerine göre analiz ediliyor..."):
        prompt = f"""
        Sen deneyimli bir ISO 27001 (Bilgi Güvenliği), ISO 45001 (İş Sağlığı ve Güvenliği) Baş Denetçisi ve Endüstri Mühendisisin.
        Aşağıda ERP sisteminden tespit edilmiş kritik anomali kayıtları bulunmaktadır:

        1. ISO 45001 İhlalleri:\n{df_isg.to_string(index=False)}
        2. ISO 27001 İhlalleri:\n{df_guvenlik.to_string(index=False)}
        3. Fire Anomalileri:\n{df_fire.to_string(index=False)}

        Görev: Üst yönetim için maddeler halinde; risk seviyesi (Kritik/Yüksek/Orta), ilgili ISO maddesi/iç kontrol zafiyeti ve acil DÖF önerilerini içeren profesyonel bir Yönetici Denetim Özeti hazırla.
        """
        cevap = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
        )
        st.subheader("📋 Yönetici Denetim Özeti")
        st.markdown(cevap.text)
        st.download_button("📥 Raporu İndir (.md)", cevap.text, file_name="Yonetici_Denetim_Ozeti.md")
