"""
Sorbi Kampüs - merkezi ayarlar.

Bir ayarı değiştirmek istersen SADECE bu dosyayı düzenlemen yeterli.
API anahtarları burada değil, proje kökündeki .env dosyasında durur.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# --- Klasörler -------------------------------------------------------------
KOK = Path(__file__).resolve().parent.parent          # Sorbi_Kampus/
DATA = KOK / "data"
KAMPUS_KLASORU = DATA / "kampus"                      # kampüs bilgi .md dosyaları
PDF_KLASORU = DATA / "pdf"                            # elle eklenecek PDF'ler (yedek yol)
CHROMA_KLASORU = KOK / "chroma_db"                    # vektör veritabanı dosyaları
SQLITE_YOLU = KOK / "sorbi.sqlite3"                   # bekleyen sorular + önbellek
UNIVERSITE_LISTESI = DATA / "universiteler.json"      # mevzuat.gov.tr'deki 212 üniversite

load_dotenv(KOK / ".env")

# --- API anahtarları (.env'den) ------------------------------------------------
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# --- E-posta (.env'den; nasıl kurulacağı app/eposta.py'nin başında yazıyor) ------------
SMTP_SUNUCU = os.getenv("SMTP_SUNUCU", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "465") or 465)
SMTP_KULLANICI = os.getenv("SMTP_KULLANICI", "")
SMTP_SIFRE = os.getenv("SMTP_SIFRE", "")
SMTP_GONDEREN = os.getenv("SMTP_GONDEREN", "")
SMTP_TLS = os.getenv("SMTP_TLS", "1") != "0"          # 587 portu için STARTTLS
ALAN_ADLARI = DATA / "universite_alanlari.json"       # üniversite → resmi e-posta alan adları

# --- Modeller -------------------------------------------------------------------
# Cevap üreten model. Google model adlarını sık değiştirir; hata alırsan
# AI Studio'daki güncel "flash" modelinin adını buraya yaz.
# Testlerde: flash-lite ≈ 1 sn ve kaynaklı cevapta kalite yeterli;
#            flash ≈ 2-11 sn ve ara sıra yanıt vermeden asılı kalıyor.
CEVAP_MODELI = "gemini-3.5-flash-lite"
# "Düşünen" modeller için seviye ("low"/"high"). flash-lite için None bırak.
DUSUNME_SEVIYESI = None
# Ana modelin cevabı için en fazla kaç saniye beklensin; dolarsa yedek modele geçilir.
ANA_MODEL_SURESI = 12
# Ana model hata verirse / süre dolarsa denenecek model.
YEDEK_GEMINI_MODELI = "gemini-3.5-flash"
# Metni sayılara (vektöre) çeviren embedding modeli.
EMBED_MODELI = "gemini-embedding-001"
EMBED_BOYUTU = 768        # 3072 yerine 768: daha hızlı, kalite farkı çok az
# Gemini çökerse kullanılacak yedek model (Groq). Anahtar yoksa yedek devre dışı.
GROQ_MODELI = "llama-3.3-70b-versatile"

# --- RAG ayarları ---------------------------------------------------------------
KAC_PARCA = 8             # her soruda getirilecek en ilgili parça sayısı (hibrit arama)
HAFIZA_MESAJ = 12         # sohbet hafızası: son kaç mesaj modele gönderilsin (sunucuda saklanır)

# --- Hesaplar ---------------------------------------------------------------------
# Kayıt olurken seçilebilen alanlar (kod: ekranda görünen ad).
# "personel" rolündekiler uygulamada Personel Paneli'ni görür.
ROLLER = {
    "ogrenci": "Öğrenci",
    "akademisyen": "Akademisyen",
    "personel": "İdari Personel",
}

# Personelin panelden ekleyebileceği kampüs bilgisi türleri.
KAMPUS_KATEGORILERI = ["Etkinlik", "Kafe & Yemek", "Kütüphane", "Spor Tesisleri", "Ulaşım & Servis",
                       "Birimler & Ofisler", "Duyuru", "Diğer"]

# Akademisyenin seçebileceği kapı durumları (kod: ekranda görünen).
AKADEMISYEN_DURUMLARI = {
    "odada": "🟢 Odamdayım",
    "derste": "📚 Derste",
    "toplantida": "👥 Toplantıda",
    "birazdan": "⏳ Birazdan dönerim",
    "disarida": "🏠 Ofis dışında / izinli",
}

# Bütün üniversitelerde geçerli ortak (YÖK) belgelerin etiketi.
ORTAK = "ORTAK (YÖK)"

# Ortak katmana yüklenecek ulusal yönetmelikler (mevzuat.gov.tr'de başlık araması).
# Yenisini eklemek için listeye başlığın bir parçasını yaz.
# Her öğe: (mevzuat.gov.tr'de aranacak ifade, beklenen başlığın başı — BÜYÜK HARFLE)
ORTAK_YONETMELIKLER = [
    ("Önlisans ve Lisans Düzeyindeki Programlar Arasında Geçiş, Çift Anadal, Yan Dal", ""),
    ("Lisansüstü Eğitim ve Öğretim Yönetmeliği", "LİSANSÜSTÜ EĞİTİM VE ÖĞRETİM YÖNETMELİĞİ"),
    ("Mediko-Sosyal Sağlık, Kültür ve Spor", "YÜKSEKÖĞRETİM KURUMLARI, MEDİKO-SOSYAL"),
    ("Öğretim Üyesi Dışındaki Öğretim Elemanı Kadrolarına", "ÖĞRETİM ÜYESİ DIŞINDAKİ ÖĞRETİM ELEMANI"),
    ("Hastalık Raporları ile Hastalık ve Refakat İzni", "DEVLET MEMURLARINA VERİLECEK HASTALIK"),
]

# `python -m app.hazirla` çalıştırıldığında önceden yüklenecek üniversiteler.
# Demodan önce buraya göstereceğin okulları ekle.
ONCEDEN_YUKLENECEK = [
    "Pamukkale Üniversitesi",
    "Akdeniz Üniversitesi",
    "Ege Üniversitesi",
]
