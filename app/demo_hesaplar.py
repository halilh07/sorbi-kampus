"""
Sunum için hazır DEMO hesapları oluşturur (zaten varsa dokunmaz). Proje klasöründe:

    .venv\\Scripts\\python -m app.demo_hesaplar

Personel/akademisyen hesapları normal kayıttaki gibi bir doğrulama kodu ile açılır
(kodu bu betik sistem yöneticisi olarak kendisi üretir). Demo e-postaları gerçek olmadığı
için e-posta doğrulanmış olarak açılır.
Bunlar sadece yerel demo içindir; gerçek kullanımda silinmeli.
"""
from . import db, hesap

DEMO_SIFRE = "sorbi123"
DEMO_HESAPLARI = [
    {"ad": "Demo Öğrenci", "eposta": "ogrenci@demo.sorbi", "universite": "Pamukkale Üniversitesi", "rol": "ogrenci"},
    {"ad": "Demo Akademisyen", "eposta": "akademisyen@demo.sorbi", "universite": "Pamukkale Üniversitesi", "rol": "akademisyen"},
    {"ad": "Demo Personel", "eposta": "personel@demo.sorbi", "universite": "Pamukkale Üniversitesi", "rol": "personel"},
]


def main():
    db.kur()
    for h in DEMO_HESAPLARI:
        if db.satir("SELECT 1 FROM kullanici WHERE eposta=?", h["eposta"]):
            print("zaten var:  ", h["eposta"])
            continue
        kod = hesap.kod_uret(h["universite"], h["rol"], None)["kod"] if h["rol"] != "ogrenci" else ""
        hesap.kayit(h["ad"], h["eposta"], DEMO_SIFRE, h["universite"], h["rol"], kod, eposta_dogrulandi=True)
        print("oluşturuldu:", h["eposta"])


if __name__ == "__main__":
    main()
