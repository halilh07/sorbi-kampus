"""
mevzuat.gov.tr'den bir üniversitenin yönetmeliğini OTOMATİK bulup metnini çeker.

Nasıl çalışır?
  1. Sitenin kendi arama servisine (/anasayfa/MevzuatDatatable) üniversite adını
     "başlıkta ara" olarak gönderir. Site aranan ifadeyi base64 ile bekler.
  2. Dönen yönetmelikler arasından lisans eğitim-öğretim/sınav yönetmeliğini seçer.
  3. Yönetmeliğin tam metnini iframe sayfasından alıp düz metne çevirir.

Hangi yönetmeliklerin seçileceğini değiştirmek istersen `_puan()` fonksiyonuna bak.
"""
import base64
import re

import httpx
from bs4 import BeautifulSoup

BASE = "https://www.mevzuat.gov.tr"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) SorbiKampus/1.0",
    "X-Requested-With": "XMLHttpRequest",
    "Accept": "application/json, text/javascript, */*; q=0.01",
}


def _temizle_baslik(s: str) -> str:
    """Arama sonucundaki <span> vurgularını ve satır sonlarını temizler."""
    s = re.sub(r"<[^>]+>", "", s or "")
    return re.sub(r"\s+", " ", s).strip()


def ara(ifade: str, adet: int = 100) -> list[dict]:
    """mevzuat.gov.tr'de başlığında `ifade` geçen mevzuatları döndürür."""
    body = {
        "draw": 1, "columns": [], "order": [], "start": 0, "length": adet,
        "search": {"value": "", "regex": False},
        "parameters": {
            "AranacakIfade": base64.b64encode(ifade.encode("utf-8")).decode(),
            "AranacakYer": "Baslik", "TamCumle": False,
            "MevzuatTur": 0, "GenelArama": True,
        },
    }
    with httpx.Client(headers=HEADERS, timeout=30, follow_redirects=True) as c:
        c.get(BASE + "/")  # oturum çerezi için ana sayfaya bir kez uğra
        r = c.post(BASE + "/anasayfa/MevzuatDatatable", json=body)
        r.raise_for_status()
        veri = r.json().get("data", [])
    sonuc = []
    for d in veri:
        sonuc.append({
            "no": d["mevzuatNo"],
            "tur": d["mevzuatTur"],
            "tertip": d["mevzuatTertip"],
            "baslik": _temizle_baslik(d["mevAdi"]),
            "rg_tarih": d.get("resmiGazeteTarihi"),
            "url": f"{BASE}/{d['url']}",
        })
    return sonuc


def _puan(baslik: str) -> int:
    """Bir yönetmelik başlığının 'öğrencinin en çok soracağı yönetmelik' olma puanı.
    En yüksek puanlı olan seçilir. 0 = hiç uygun değil."""
    b = baslik.upper()
    # Lisansüstü ve araştırma merkezi yönetmelikleri öğrencinin aradığı şey değil
    if "LİSANSÜSTÜ" in b or "MERKEZİ" in b:
        return 0
    puan = 0
    if "EĞİTİM" in b and "ÖĞRETİM" in b:   # "EĞİTİM-ÖĞRETİM" veya "EĞİTİM VE ÖĞRETİM"
        puan += 5
    if "LİSANS" in b:
        puan += 2
    if "SINAV" in b:
        puan += 3
    if "ÖN LİSANS" in b or "ÖNLİSANS" in b:
        puan += 2
    if puan == 0:
        return 0
    # Sadece tek bir fakülteye özel yönetmelikleri (tıp, diş vb.) geri plana at
    for k in ("FAKÜLTESİ", "YÜKSEKOKULU", "TIP", "DİŞ HEKİMLİĞİ", "HUKUK", "HAZIRLIK", "YABANCI DİL"):
        if k in b:
            puan -= 4
    return max(puan, 0)


def universite_yonetmeligi_bul(universite: str) -> dict | None:
    """Üniversitenin ana lisans eğitim-öğretim yönetmeliğini bulur (yoksa None)."""
    adaylar = [d for d in ara(universite) if d["tur"] == 8]  # 8 = Üniversite Yönetmelikleri
    adaylar = [(d, _puan(d["baslik"])) for d in adaylar]
    adaylar = [a for a in adaylar if a[1] > 0]
    if not adaylar:
        return None
    adaylar.sort(key=lambda a: a[1], reverse=True)
    return adaylar[0][0]


def ortak_yonetmelik_bul(baslik_parcasi: str, beklenen_bas: str = "") -> dict | None:
    """Ortak (YÖK / ulusal) bir yönetmeliği başlık parçasıyla bulur. beklenen_bas verilirse
    başlığı onunla başlayanı seçer (ör. kurumların kendi lisansüstü yönetmelikleri karışmasın)."""
    sonuc = ara(baslik_parcasi, adet=50)
    if beklenen_bas:
        sonuc = [d for d in sonuc if d["baslik"].startswith(beklenen_bas)]
        sonuc.sort(key=lambda d: len(d["baslik"]))     # en kısa = en genel olanı
    return sonuc[0] if sonuc else None


def lisansustu_yonetmeligi_bul(universite: str) -> dict | None:
    """Üniversitenin kendi lisansüstü eğitim-öğretim yönetmeliği."""
    adaylar = [d for d in ara(universite) if d["tur"] == 8 and "LİSANSÜSTÜ" in d["baslik"]
               and "EĞİTİM" in d["baslik"] and "MERKEZİ" not in d["baslik"]]
    adaylar.sort(key=lambda d: len(d["baslik"]))
    return adaylar[0] if adaylar else None


def metni_cek(mevzuat: dict) -> str:
    """Yönetmeliğin tam metnini düz yazı olarak döndürür."""
    url = (f"{BASE}/anasayfa/MevzuatFihristDetayIframe?"
           f"MevzuatTur={mevzuat['tur']}&MevzuatNo={mevzuat['no']}&MevzuatTertip={mevzuat['tertip']}")
    r = httpx.get(url, headers={"User-Agent": HEADERS["User-Agent"]}, timeout=60, follow_redirects=True)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    for t in soup(["script", "style"]):
        t.decompose()
    metin = soup.get_text("\n")
    metin = re.sub(r"[ \t\xa0]+", " ", metin)
    metin = re.sub(r"\n\s*\n+", "\n", metin)
    return metin.strip()
