"""
Pamukkale Üniversitesi için tarayıcıda ARAŞTIRILIP DOĞRULANAN kampüs bilgileri (28.11.2026).
Her bilginin kaynağı yanında yazıyor. Zaten ekliyse tekrar eklemez. Proje klasöründe:

    .venv\\Scripts\\python -m app.pau_kampus_verileri

Ayrıca PAÜ'nün resmi etkinlik sayfasını "web kaynağı" olarak ekler: Sorbi sayfayı okuyup
yaklaşan etkinlikleri öğrenir; personel panelden "Yenile" ile güncelleyebilir.

Bilgi değişirse: personel panelinden ilgili kaydı silip yenisini ekle ya da bu listeyi düzenle.
"""
from . import db, web_kaynak, yukleyici

UNI = "Pamukkale Üniversitesi"
EKLEYEN = "Sorbi araştırması (resmi sayfalardan, 28.11.2026)"

BILGILER = [
    {"kategori": "Kafe & Yemek", "baslik": "Merkez Yemekhane",
     "icerik": "Öğle yemeği öğrenciler için 11:00 - 13:30, personel için 12:00 - 13:30 arasında verilir. "
               "Haftalık menü PAÜ'nün yemek listesi sayfasında ve PAÜ Mobil / Halkbank Kampüste uygulamasında yayınlanır.",
     "kaynak_url": "https://www.pau.edu.tr/pau/tr/yemekMenuleri"},
    {"kategori": "Kafe & Yemek", "baslik": "Havuzbaşı Kafe ve Restoran - Turuncu Salon",
     "icerik": "Sosyal Tesisler İktisadi İşletmesi'ne bağlı Havuzbaşı Kafe ve Restoran'ın Turuncu Salonu'nda "
               "et menü, ızgara menü ve özel menü seçenekleri vardır. Salonda rezervasyonsuz işlem yapılır; "
               "öğle servisi 11:45 - 13:30 arasındadır.",
     "kaynak_url": "https://www.pau.edu.tr/pau/tr/yemekMenuleri"},
    {"kategori": "Kafe & Yemek", "baslik": "Vejetaryen Yemek Salonu",
     "icerik": "Vejetaryen menü sunan salon öğle saatlerinde 11:30 - 14:00 arasında hizmet verir.",
     "kaynak_url": "https://www.pau.edu.tr/pau/tr/yemekMenuleri"},
    {"kategori": "Kafe & Yemek", "baslik": "Tekno Kafe",
     "icerik": "Tekno Kafe öğle yemeğinde çorba, sulu yemek ve ızgara çeşitleri sunar; menüsü haftalık yemek "
               "listesinde yayınlanır. Hizmet saatleri resmi sayfada belirtilmemiştir.",
     "kaynak_url": "https://www.pau.edu.tr/pau/tr/yemekMenuleri"},
    {"kategori": "Kafe & Yemek", "baslik": "PAÜ Ay Kafe",
     "icerik": "Kınıklı Kampüsü'ndeki kafe. Üçüncü taraf kaynak (Yandex Haritalar) kapanış saatini 21:00 olarak "
               "gösteriyor; açılış saati kayıtlı değil. Resmi saat bilgisi yayımlanmamıştır, değişebilir.",
     "kaynak_url": "https://yandex.com.tr/maps/org/pau_ay_kafe/38459747062/"},
    {"kategori": "Kütüphane", "baslik": "Prof. Dr. Fuat Sezgin Kütüphanesi (Merkez Kütüphane)",
     "icerik": "Kınıklı Kampüsü. A Blok hafta içi 08:00 - 17:00 arası açıktır, hafta sonu kapalıdır. "
               "B ve C Blok okuyucu (çalışma) salonları 7/24 açıktır. İletişim: 0258 296 2170, kutuphane@pau.edu.tr.",
     "kaynak_url": "https://kutuphane.pau.edu.tr/calisma-saatleri"},
    {"kategori": "Spor Tesisleri", "baslik": "PAÜ Spor Merkezi Çalışma Saatleri",
     "icerik": "Kınıklı Yerleşkesi. Pazartesi kapalı. Salı-Cuma 07:00 - 22:00, Cumartesi-Pazar 08:00 - 20:00 "
               "(07:00-08:00 arası sadece fitness ve havuz). Son giriş hafta içi 21:00, hafta sonu 19:00. "
               "Kadınlara özel saatler: Çarşamba ve Cuma 12:00 - 14:00 (havuz ve ıslak alanlar). "
               "İletişim: 0258 296 28 68, spormerkezi@pau.edu.tr.",
     "kaynak_url": "https://spormerkezi.pau.edu.tr/calisma.html"},
]

WEB_KAYNAKLARI = [
    {"url": "https://www.pau.edu.tr/pau/tr/etkinlikler", "tur": "etkinlik"},
]


def main():
    db.kur()
    var_olan = {r["baslik"] for r in db.kampus_bilgileri(UNI)}
    for b in BILGILER:
        if b["baslik"] in var_olan:
            print("zaten var:", b["baslik"])
            continue
        idler = yukleyici.kampus_bilgisi_ekle(UNI, b["kategori"], b["baslik"], b["icerik"], "", b["kaynak_url"])
        db.kampus_bilgi_ekle(UNI, b["kategori"], b["baslik"], b["icerik"], "", EKLEYEN, idler, b["kaynak_url"])
        print("eklendi:", b["baslik"])
    for w in WEB_KAYNAKLARI:
        try:
            s = web_kaynak.ekle(UNI, w["url"], w["tur"], EKLEYEN)
            print(f"web kaynağı eklendi: {s['baslik']} ({s['bilgi_sayisi']} bilgi)")
            for x in s["bilgiler"]:
                print("   -", x.get("tarih", ""), x["baslik"])
        except ValueError as e:
            print("web kaynağı:", e)


if __name__ == "__main__":
    main()
