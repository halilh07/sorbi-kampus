"""
"Web kaynağı": Personelin verdiği RESMİ bir web sayfasını (etkinlik takvimi, yemekhane,
kütüphane saatleri...) Sorbi okur, içindeki kampüs bilgilerini yapay zekayla madde madde
çıkarır ve bilgi tabanına ekler. Her üniversitede çalışır, çünkü sayfa yapısına bağlı değildir.

  URL → sayfa metni → Gemini (bilgileri JSON olarak çıkar) → her bilgi bir parça → vektör DB

"Yenile" denince eski parçalar silinip sayfa yeniden okunur (etkinlikler güncellenir).
Çıkarma talimatını değiştirmek istersen CIKARMA_TALIMATI'nı düzenle.
"""
import json
import re
from datetime import datetime, timedelta

import httpx
from bs4 import BeautifulSoup

from . import config, db, rag, vektor

TURLER = {"etkinlik": "Etkinlik takvimi", "yemek": "Kafe & yemekhane", "genel": "Genel kampüs bilgisi"}
MAKS_METIN = 18000
MAKS_BILGI = 25

CIKARMA_TALIMATI = """Sen bir bilgi çıkarma aracısın. Sana {universite} ile ilgili resmi bir web sayfasının
metni verilecek. Bugünün tarihi: {bugun}. Sayfa türü: {tur}.

Görevin: Öğrencilerin, akademisyenlerin ve personelin kampüs yaşamında işine yarayacak SOMUT bilgileri
çıkarmak: etkinlikler (ad, tarih, saat, yer), mekanlar (kafe, yemekhane, kütüphane, spor tesisi) ve
çalışma/hizmet saatleri, iletişim bilgileri, önemli duyurular.

Kurallar:
- SADECE sayfada yazanı çıkar. Tahmin etme, uydurma, genel bilgi ekleme.
- Her mekan, salon, birim veya etkinlik için AYRI bir bilgi yaz (hepsini tek maddede birleştirme).
  Sayfada hizmet/çalışma saati yazıyorsa içeriğe MUTLAKA saatleriyle birlikte ekle
  (ör. "Öğrenciler için 11:00-13:30, personel için 12:00-13:30 arası hizmet verir").
- Etkinliklerde {esik} tarihinden ESKİ olanları ALMA. Tarihi "GG.AA.YYYY" biçiminde yaz.
- Yemek menüsü gibi her gün değişen uzun listeleri tek tek alma; sadece hizmet saatlerini ve yerleri al.
- Parantez içindeki notlar hemen önündeki mekana/salona aittir. "SAYFADAKİ NOTLAR" bölümündeki
  notların hangi mekana ait olduğu belli DEĞİLDİR: bunları bir mekana bağlama; gerekirse
  "Sayfada ayrıca belirtilen hizmet saati" diye ayrı ve mekansız yaz.
- En fazla {maks} bilgi çıkar, en faydalılarından başla.
- kategori şunlardan biri olsun: {kategoriler}

SADECE şu JSON'u döndür:
{{"sayfa_basligi": "...", "bilgiler": [{{"kategori": "...", "baslik": "...", "icerik": "...", "tarih": "GG.AA.YYYY veya boş"}}]}}"""


def sayfayi_oku(url: str) -> tuple[str, str]:
    """(sayfa başlığı, düz metin) döndürür."""
    r = httpx.get(url, headers={"User-Agent": "Mozilla/5.0 SorbiKampus/1.0"}, timeout=30, follow_redirects=True)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    baslik = (soup.title.string or "").strip() if soup.title else url
    # Bazı siteler bilgiyi (ör. yemekhane saatleri) sayfaya jQuery ile sonradan ekliyor:
    #   $('.salon2 .baslik').after('<div>11:30 - 14:00 arası hizmet verir</div>')
    # Bu metni, script'in hedeflediği yere yerleştiriyoruz ki hangi salona ait olduğu kaybolmasın.
    # Hedef bulunamazsa metin sayfanın başına "SAYFADAKİ NOTLAR" olarak eklenir.
    script_notlari = []
    jquery = re.compile(r"""\$\(\s*(['"])(.+?)\1\s*\)\s*\.(after|append|before|prepend|html)\(\s*(['"])(.+?)\4\s*\)""", re.S)
    for s in soup.find_all("script"):
        for _, secici, islem, _, html in jquery.findall(s.string or ""):
            yazi = BeautifulSoup(html, "html.parser").get_text(" ", strip=True)
            if len(yazi) < 10:
                continue
            hedef = None
            for aday in (secici, re.sub(r":has\([^)]*\)", "", secici), secici.split()[0]):
                try:
                    hedef = soup.select_one(aday)
                except Exception:
                    hedef = None
                if hedef:
                    break
            if hedef is not None:
                yer = hedef.parent if islem in ("after", "before") and hedef.parent else hedef
                yer.append(f" ({yazi}) ")
            elif yazi not in script_notlari:
                script_notlari.append(yazi)
    # Not: "form" silinmez; bazı siteler (ASP.NET) bütün sayfayı tek bir <form> içine koyar.
    for t in soup(["script", "style", "noscript", "svg", "header", "footer", "nav"]):
        t.decompose()
    govde = soup.find("main") or soup.body or soup
    metin = re.sub(r"[ \t\xa0]+", " ", govde.get_text("\n"))
    metin = re.sub(r"\n\s*\n+", "\n", metin).strip()
    if script_notlari:
        metin = "SAYFADAKİ NOTLAR: " + " | ".join(script_notlari[:20]) + "\n" + metin
    return baslik, metin[:MAKS_METIN]


def bilgileri_cikar(universite: str, tur: str, metin: str) -> dict:
    bugun = datetime.now()
    sistem = CIKARMA_TALIMATI.format(
        universite=universite, bugun=bugun.strftime("%d.%m.%Y"), tur=TURLER.get(tur, tur),
        esik=(bugun - timedelta(days=7)).strftime("%d.%m.%Y"), maks=MAKS_BILGI,
        kategoriler=", ".join(config.KAMPUS_KATEGORILERI))
    veri = rag.json_uret(sistem, f"SAYFA METNİ:\n{metin}")
    if isinstance(veri, list):                 # model bazen doğrudan listeyi döndürüyor
        veri = {"sayfa_basligi": "", "bilgiler": veri}
    bilgiler = [b for b in veri.get("bilgiler", [])
                if isinstance(b, dict) and b.get("baslik") and b.get("icerik")][:MAKS_BILGI]
    for b in bilgiler:
        if b.get("kategori") not in config.KAMPUS_KATEGORILERI:
            b["kategori"] = "Diğer"
    return {"sayfa_basligi": veri.get("sayfa_basligi", ""), "bilgiler": bilgiler}


def ogren(universite: str, url: str, tur: str) -> dict:
    """Sayfayı okuyup bilgileri vektör DB'ye ekler. {'baslik', 'bilgiler', 'idler'} döndürür."""
    baslik, metin = sayfayi_oku(url)
    if len(metin) < 80:
        raise ValueError("Sayfadan okunabilir metin çıkmadı (sayfa içeriği JavaScript ile yükleniyor olabilir).")
    veri = bilgileri_cikar(universite, tur, metin)
    sayfa = (veri["sayfa_basligi"] or baslik)[:120]
    kaynak = f"Web: {sayfa}"
    parcalar = []
    for b in veri["bilgiler"]:
        tarih = f" (Tarih: {b['tarih']})" if b.get("tarih") else ""
        parcalar.append({"madde": f"{b['kategori']}: {b['baslik']}", "baslik": b["baslik"],
                         "metin": f"{b['kategori']} - {b['baslik']}{tarih}: {b['icerik']}"})
    idler = vektor.ekle(universite, kaynak, parcalar, {"url": url})
    return {"baslik": sayfa, "bilgiler": veri["bilgiler"], "idler": idler}


def ekle(universite: str, url: str, tur: str, ekleyen: str) -> dict:
    if not re.match(r"^https?://", url or ""):
        raise ValueError("Geçerli bir web adresi yaz (https:// ile başlamalı).")
    if db.satir("SELECT 1 FROM web_kaynak WHERE universite=? AND url=?", universite, url):
        raise ValueError("Bu sayfa zaten ekli. Güncellemek için 'Yenile'ye bas.")
    sonuc = ogren(universite, url, tur)
    yeni_id = db.calistir(
        "INSERT INTO web_kaynak (universite, url, baslik, tur, bilgi_sayisi, durum, son_guncelleme, vektor_idler, ekleyen)"
        " VALUES (?,?,?,?,?,?,?,?,?)", universite, url, sonuc["baslik"], tur, len(sonuc["idler"]), "ok",
        db.simdi(), json.dumps(sonuc["idler"]), ekleyen)
    return {"id": yeni_id, "baslik": sonuc["baslik"], "bilgi_sayisi": len(sonuc["idler"]), "bilgiler": sonuc["bilgiler"]}


def yenile(kaynak_id: int, universite: str) -> dict:
    k = db.satir("SELECT * FROM web_kaynak WHERE id=? AND universite=?", kaynak_id, universite)
    if not k:
        raise ValueError("Kaynak bulunamadı.")
    sonuc = ogren(universite, k["url"], k["tur"])          # önce yenisini al (hata olursa eskisi kalır)
    eski = set(json.loads(k["vektor_idler"] or "[]")) - set(sonuc["idler"])
    vektor.sil(list(eski))
    db.calistir("UPDATE web_kaynak SET baslik=?, bilgi_sayisi=?, durum='ok', son_guncelleme=?, vektor_idler=? WHERE id=?",
                sonuc["baslik"], len(sonuc["idler"]), db.simdi(), json.dumps(sonuc["idler"]), kaynak_id)
    return {"baslik": sonuc["baslik"], "bilgi_sayisi": len(sonuc["idler"]), "bilgiler": sonuc["bilgiler"]}


def sil(kaynak_id: int, universite: str):
    k = db.satir("SELECT * FROM web_kaynak WHERE id=? AND universite=?", kaynak_id, universite)
    if k:
        vektor.sil(json.loads(k["vektor_idler"] or "[]"))
        db.calistir("DELETE FROM web_kaynak WHERE id=?", kaynak_id)


def listele(universite: str) -> list[dict]:
    return db.satirlar("SELECT id, url, baslik, tur, bilgi_sayisi, durum, son_guncelleme, ekleyen"
                       " FROM web_kaynak WHERE universite=? ORDER BY id DESC", universite)
