"""
Bilgi tabanına belge yükleyen fonksiyonlar.

- universite_yukle(): mevzuat.gov.tr'den yönetmeliği OTOMATİK çeker ve yükler.
  Kullanıcı hazır olmayan bir okulla kayıt olduğunda da bu çalışır.
- ortak_yukle():      Bütün üniversiteler için geçerli YÖK yönetmelikleri.
- kampus_yukle():     data/kampus/<Üniversite Adı>.md dosyalarındaki kampüs bilgileri.
- pdf_yukle():        Yedek yol: data/pdf/<Üniversite Adı>/*.pdf (site çökerse elle ekle).
- personel_cevabi_ekle(): Personelin yazdığı cevap bilgi tabanına eklenir (öğrenen sistem).
- kampus_bilgisi_ekle():  Personelin panelden girdiği etkinlik / kafe saati vb. bilgi.
"""
import threading

from pypdf import PdfReader

from . import config, mevzuat, parcala, vektor

_kilit = threading.Lock()   # aynı üniversite iki kez aynı anda yüklenmesin


def universite_yukle(universite: str) -> dict:
    with _kilit:
        if any("YÖNETMELİ" in k.upper() for k in vektor.kaynaklar(universite)):
            return {"durum": "zaten_yuklu", "universite": universite}
        bulunan = mevzuat.universite_yonetmeligi_bul(universite)
        if not bulunan:
            return {"durum": "bulunamadi", "universite": universite}
        metin = mevzuat.metni_cek(bulunan)
        parcalar = parcala.yonetmeligi_parcala(metin)
        n = len(vektor.ekle(universite, bulunan["baslik"], parcalar,
                            {"url": bulunan["url"], "rg_tarih": bulunan.get("rg_tarih") or ""}))
        n += kampus_yukle(universite) + pdf_yukle(universite)
        # Kampüs haritası, kampüs çevresi, Vikipedi ve lisansüstü yönetmeliği arka planda öğren
        from . import zenginlestir
        zenginlestir.arka_planda(universite)
        return {"durum": "yuklendi", "universite": universite, "yonetmelik": bulunan["baslik"],
                "url": bulunan["url"], "parca": n}


def ortak_yukle() -> int:
    """Ortak (ulusal) yönetmelikleri yükler; zaten yüklü olanları atlar."""
    toplam = 0
    var_olan = set(vektor.kaynaklar(config.ORTAK))
    for baslik, beklenen in config.ORTAK_YONETMELIKLER:
        bulunan = mevzuat.ortak_yonetmelik_bul(baslik, beklenen)
        if not bulunan:
            print("  ! Ortak yönetmelik bulunamadı:", baslik)
            continue
        if bulunan["baslik"] in var_olan:
            continue
        parcalar = parcala.yonetmeligi_parcala(mevzuat.metni_cek(bulunan))
        toplam += len(vektor.ekle(config.ORTAK, bulunan["baslik"], parcalar,
                                  {"url": bulunan["url"], "rg_tarih": bulunan.get("rg_tarih") or ""}))
    return toplam


def kampus_yukle(universite: str) -> int:
    dosya = config.KAMPUS_KLASORU / f"{universite}.md"
    if not dosya.exists():
        return 0
    return len(vektor.ekle(universite, "Kampüs Bilgileri",
                           parcala.markdown_parcala(dosya.read_text(encoding="utf-8"))))


def pdf_yukle(universite: str) -> int:
    klasor = config.PDF_KLASORU / universite
    toplam = 0
    for pdf in sorted(klasor.glob("*.pdf")) if klasor.exists() else []:
        metin = "\n".join((s.extract_text() or "") for s in PdfReader(pdf).pages)
        toplam += len(vektor.ekle(universite, pdf.stem, parcala.yonetmeligi_parcala(metin)))
    return toplam


def personel_cevabi_ekle(universite: str, soru: str, cevap: str) -> int:
    parca = {"madde": "Öğrenci İşleri cevabı", "baslik": soru, "metin": cevap}
    return len(vektor.ekle(universite, "Öğrenci İşleri (personel cevabı)", [parca]))


def kampus_bilgisi_ekle(universite: str, kategori: str, baslik: str, icerik: str, tarih: str = "",
                        kaynak_url: str = "") -> list[str]:
    """Personelin girdiği/onayladığı kampüs bilgisini vektör DB'ye ekler, parça id'lerini döndürür.
    Tarih (etkinlik/duyuru için) metnin içine yazılır ki asistan 'en yakın etkinlik' diyebilsin."""
    tarih_metni = f" (Tarih: {tarih})" if tarih else ""
    parca = {"madde": f"{kategori}: {baslik}", "baslik": baslik,
             "metin": f"{kategori} - {baslik}{tarih_metni}: {icerik}"}
    return vektor.ekle(universite, f"Kampüs Bilgileri ({kategori})", [parca],
                       {"kategori": kategori, "tarih": tarih or "", "url": kaynak_url or ""})
