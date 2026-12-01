# 💬 Sorbi Kampüs — "Sor bi'"

**Kampüste aklına takılan her şey, tek yerde.** Sorbi; öğrenciye, akademisyene ve idari personele
üniversite hayatıyla ilgili sorularda kaynak göstererek yardım eden, Türkiye'deki **212 üniversitede**
çalışan yapay zeka asistanıdır.

> "Devamsızlıktan kalır mıyım?", "Bütünlemeye kimler girebilir?", "Kampüse en yakın hastane nerede?",
> "Kütüphane gece açık mı?", "Hocam şu an odasında mı?"

## ✨ Öne çıkanlar

- **Otomatik bilgi toplama:** Seçilen üniversitenin yönetmeliği **mevzuat.gov.tr**'den, kampüs içi ve
  çevresindeki mekanlar **OpenStreetMap**'ten, genel bilgisi **Vikipedi**'den kendiliğinden öğrenilir.
- **Kaynaklı ve dürüst cevaplar:** Yönetmelik maddesini sade Türkçeyle anlatır, kaynağını etiketler.
  Bilmediği okula özel bilgiyi uydurmaz; soruyu personele iletir.
- **Kampüs çevresi:** En yakın hastane, eczane, otogar, havalimanı, yurt, market, ATM... mesafeleriyle.
- **Öğrenen sistem:** Personelin cevapladığı her soruyu Sorbi öğrenir ve bir dahaki sefere kendisi cevaplar.
- **Hiç "hata" vermeyen yapı:** Hibrit arama (anlam + kelime), 3 yapay zeka modeli sırayla denenir;
  hepsi meşgulse bulunan bilgiler doğrudan gösterilir.
- **Hafıza:** Sohbet sunucuda saklanır, devam sorularını ("peki bunun için...") anlar.
- **Telefon ve bilgisayar uyumlu**, koyu tema arayüz.

## 👥 Alana göre özellikler

| 🎓 Öğrenci | 👨‍🏫 Akademisyen | 🏢 İdari Personel |
|---|---|---|
| Devamsızlık takibi (kalan hak + uyarı) | Kapı durumu (odada / derste / toplantıda) | Bekleyen soruları cevapla → Sorbi öğrenir |
| Ortalama (AGNO) hesaplayıcı | Meslektaşlar nerede? | Kampüs bilgisi ekle / sil |
| Hocam Nerede? | Sınav, not itirazı, lisansüstü kısayolları | Resmi web sayfası okut, otomatik verileri yenile |
| Kampüs, çevre, burs, yurt kısayolları | | Doğrulama kodu üret · İstatistikler |

## 🔐 Kimlik doğrulama

| Kimlik | Doğrulama |
|---|---|
| Herkes | E-postaya gelen 6 haneli kod (doğrulanmadan uygulama kullanılamaz) |
| Öğrenci | Sadece e-posta doğrulaması |
| Akademisyen | Üniversitenin kurum e-postası (ör. `ad@pau.edu.tr`) **veya** personelin verdiği kod |
| İdari personel | Sadece mevcut personelin ürettiği tek kullanımlık kod |

Personel paneli Sorbi'nin herkese söyleyeceği bilgiyi değiştirebildiği için alan değiştirerek yetki
kazanılamaz; tüm kontroller sunucuda yapılır. Şifremi unuttum akışı da vardır.

## 🚀 Kurulum ve çalıştırma

Gereken: Python 3.11+ ve ücretsiz bir [Gemini API anahtarı](https://aistudio.google.com).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env          # sonra .env içine GEMINI_API_KEY yaz
.\.venv\Scripts\python.exe -m app.hazirla               # YÖK + örnek üniversiteleri yükler
.\.venv\Scripts\python.exe -m app.pau_kampus_verileri   # PAÜ yemekhane, kütüphane, spor saatleri + etkinlikler
.\.venv\Scripts\python.exe -m app.demo_hesaplar         # demo hesapları oluşturur
```

Çalıştırmak için **`baslat.bat`** dosyasına çift tıkla ya da:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

Tarayıcıda **http://localhost:8000** · Demo hesaplar: **[DEMO_HESAPLAR.txt](DEMO_HESAPLAR.txt)**

**E-posta (isteğe bağlı, ücretsiz):** `.env` içine Gmail adresini ve Gmail "Uygulama şifresi"ni yaz
(Google Hesabı → Güvenlik → 2 Adımlı Doğrulama → Uygulama şifreleri). Boş bırakılırsa geliştirici
modunda kod ekranda gösterilir.

## 🧠 Nasıl çalışıyor?

```
Soru ──► devam sorusuysa bağımsız soruya çevrilir (sohbet hafızası)
     ──► HİBRİT ARAMA: anlam (Gemini embedding + ChromaDB) + kelime (BM25) → en ilgili 8 parça
     ──► Gemini: kaynağı sade dille anlatır / genel bilgiyle yardım eder / bilmiyorsa uydurmaz
     ──► Cevap + kaynak etiketleri   (bilinmeyen okula özel soru → personel paneline)
```

| Kaynak | İçerik |
|---|---|
| mevzuat.gov.tr | Ön lisans/lisans ve lisansüstü yönetmelikleri + ortak YÖK yönetmelikleri |
| OpenStreetMap | Kampüs içi mekanlar ve 16 kategoride kampüs çevresi (mesafeli) |
| Vikipedi | Tarihçe, fakülteler, kampüsler |
| Personel | Kampüs bilgileri, resmi sayfalar, cevaplanan sorular |

## 🗂️ Proje yapısı

| Dosya | Görev |
|---|---|
| `app/main.py` | FastAPI uç noktaları ve yetki kapıları |
| `app/rag.py` | Sorbi'nin beyni: arama + cevap üretme + yedekler |
| `app/vektor.py` | Hibrit arama (embedding + BM25) ve ChromaDB |
| `app/hesap.py` | Kayıt, giriş, e-posta/kimlik doğrulama |
| `app/eposta.py` | Doğrulama e-postaları (Gmail SMTP) |
| `app/mevzuat.py` · `app/parcala.py` | Yönetmeliği bulma ve madde madde bölme |
| `app/osm.py` · `app/zenginlestir.py` | Kampüs haritası, çevresi, Vikipedi, lisansüstü verisi |
| `app/web_kaynak.py` | Resmi web sayfalarını okuyup öğrenme |
| `app/config.py` | Bütün ayarlar (modeller, roller, kategoriler) |
| `static/` | Tek sayfalık arayüz (`index.html`, `app.js`) |

## ⚠️ Bilinen sınırlar

- Gemini ücretsiz katmanında web araması yok; embedding kotası dakikada ~100 metin.
- OpenStreetMap'te mekan saatleri çoğunlukla kayıtlı değil (Sorbi bunu belirtir).
- Sınav yönergeleri gibi belgeler okul sitelerinde olduğu için personelin "resmi sayfa öğret" ile eklemesi gerekir.
- `app.zenginlestir` betiğini sunucu açıkken çalıştırma.

---
Hackathon projesi · Kampüs yaşamında öğrenci, akademisyen ve personelin gerçek problemlerine çözüm.
