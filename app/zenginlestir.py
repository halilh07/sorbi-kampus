"""
Bir üniversite için bilgi tabanını OTOMATİK zenginleştirir (hepsi ücretsiz, anahtarsız kaynaklar):

  1. kampus    → OpenStreetMap: kampüs içindeki kafe, yemekhane, kütüphane + ana kampüs konumu
  2. cevre     → OpenStreetMap: kampüs ÇEVRESİ (hastane, eczane, otogar, havalimanı, yurt, market, ATM,
                 PTT, polis, kırtasiye, kafe/restoran, spor salonu, sinema, park) — mesafeleriyle
  3. vikipedi  → Türkçe Vikipedi'deki üniversite maddesi (tarihçe, fakülteler, kampüsler...)
  4. lisansustu→ mevzuat.gov.tr: üniversitenin lisansüstü eğitim-öğretim yönetmeliği

Kayıt olunan/yüklenen her yeni üniversite için arka planda kendiliğinden çalışır. Elle:

    .venv\\Scripts\\python -m app.zenginlestir                 (yüklü bütün okullar + ortak yönetmelikler)
    .venv\\Scripts\\python -m app.zenginlestir "Ege Üniversitesi"

DİKKAT: Elle çalıştırırken sunucuyu kapat (iki ayrı program aynı anda veritabanına yazınca takılıyor).
"""
import math
import re
import sys
import threading
import time

import httpx

from . import config, db, mevzuat, osm, parcala, vektor

HEADERS = {"User-Agent": "SorbiKampus/1.0 (hackathon prototype)"}
CEVRE_KAYNAK = "Kampüs Çevresi (OpenStreetMap)"

# (başlık, overpass filtreleri, yarıçap metre, en fazla kaç tane)
CEVRE_KATEGORILERI = [
    ("Hastaneler", ['nwr["amenity"="hospital"]["name"]'], 20000, 6),
    ("Sağlık ocakları, aile sağlığı merkezleri ve klinikler", ['nwr["amenity"~"^(clinic|doctors)$"]["name"]'], 4000, 6),
    ("Eczaneler", ['nwr["amenity"="pharmacy"]'], 3000, 8),
    ("Otobüs terminali (otogar) ve tren istasyonları", ['nwr["amenity"="bus_station"]["name"]', 'nwr["railway"="station"]["name"]'], 25000, 5),
    ("Havalimanları", ['nwr["aeroway"="aerodrome"]["iata"]'], 150000, 2),
    ("Öğrenci yurtları", ['nwr["building"="dormitory"]["name"]', 'nwr["amenity"="dormitory"]["name"]',
                          'nwr["tourism"="hostel"]["name"]'], 7000, 12),
    ("Marketler", ['nwr["shop"~"^(supermarket|convenience)$"]["name"]'], 2000, 10),
    ("Alışveriş merkezleri (AVM)", ['nwr["shop"="mall"]["name"]'], 20000, 5),
    ("ATM ve bankalar", ['nwr["amenity"~"^(atm|bank)$"]'], 2500, 10),
    ("PTT / postane", ['nwr["amenity"="post_office"]'], 6000, 4),
    ("Polis ve jandarma", ['nwr["amenity"="police"]'], 8000, 4),
    ("Kırtasiye ve fotokopi", ['nwr["shop"~"^(stationery|copyshop|books)$"]'], 3000, 8),
    ("Kampüs dışındaki yakın kafe ve restoranlar", ['nwr["amenity"~"^(cafe|restaurant|fast_food)$"]["name"]'], 1500, 15),
    ("Spor salonları", ['nwr["leisure"~"^(fitness_centre|sports_centre)$"]["name"]'], 5000, 6),
    ("Sinema, tiyatro, kültür merkezi ve halk kütüphaneleri", ['nwr["amenity"~"^(cinema|theatre|arts_centre|library)$"]["name"]'], 15000, 8),
    ("Parklar", ['nwr["leisure"="park"]["name"]'], 3000, 6),
]

_calisanlar: set[str] = set()
_kilit = threading.Lock()


def _durum(universite: str, adim: str, durum: str, ayrinti: str = ""):
    db.calistir("INSERT OR REPLACE INTO universite_veri (universite, adim, durum, ayrinti, tarih) VALUES (?,?,?,?,?)",
                universite, adim, durum, ayrinti[:300], db.simdi())


def durumlar(universite: str) -> list[dict]:
    return db.satirlar("SELECT adim, durum, ayrinti, tarih FROM universite_veri WHERE universite=?", universite)


def _mesafe_km(lat1, lon1, lat2, lon2) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


# ================================================================================ 2) kampüs çevresi
def cevre_ogren(universite: str) -> dict:
    konum = db.satir("SELECT * FROM universite_konum WHERE universite=?", universite)
    if not konum or konum["lat"] is None:
        raise RuntimeError("Önce kampüs konumu (adım 1) öğrenilmeli.")
    lat, lon = konum["lat"], konum["lon"]

    def kutu(yaricap: int) -> str:
        """Yarıçapı kapsayan enlem/boylam kutusu (Overpass'ta 'around'dan hızlı; mesafe sonra süzülür)."""
        dlat = yaricap / 111_000
        dlon = yaricap / (111_000 * max(0.2, math.cos(math.radians(lat))))
        return f"{lat - dlat:.5f},{lon - dlon:.5f},{lat + dlat:.5f},{lon + dlon:.5f}"

    def sorgula(kategoriler) -> list:
        """Küçük bir kategori grubunu sorgular (tek dev sorgu Overpass'ta takılıyordu)."""
        satirlar = [f'{f}({kutu(yaricap)});' for _, filtreler, yaricap, _ in kategoriler for f in filtreler]
        sorgu = "[out:json][timeout:45];(\n" + "\n".join(satirlar) + "\n);out center tags qt 600;"
        son_hata = None
        for sunucu in osm.SUNUCULAR:
            try:
                r = httpx.post(sunucu, data={"data": sorgu}, headers=HEADERS, timeout=60)
                r.raise_for_status()
                v = r.json()
                if "remark" in v and not v.get("elements"):
                    raise RuntimeError(v["remark"][:100])
                return v["elements"]
            except Exception as e:
                son_hata = e
        print(f"   (çevre grubu atlandı: {str(son_hata)[:80]})", flush=True)
        return []

    elemanlar = []
    for i in range(0, len(CEVRE_KATEGORILERI), 4):           # 4'erli gruplar
        elemanlar += sorgula(CEVRE_KATEGORILERI[i:i + 4])
        time.sleep(1)
    if not elemanlar:
        raise RuntimeError("OpenStreetMap'ten kampüs çevresi alınamadı (sunucular meşgul).")

    def kategoriye_uyar(t: dict, filtreler: list[str]) -> bool:
        for f in filtreler:
            uyar = True
            for anahtar, op, deger in re.findall(r'\["([^"]+)"(?:(=|~)"([^"]*)")?(?:,i)?\]', f):
                v = t.get(anahtar)
                if op == "=":
                    uyar &= v == deger
                elif op == "~":
                    uyar &= v is not None and re.search(deger, v, re.I) is not None
                else:
                    uyar &= v is not None
            if uyar:
                return True
        return False

    parcalar_ = []
    for baslik, filtreler, yaricap, en_fazla in CEVRE_KATEGORILERI:
        bulunan, gorulen = [], set()
        for e in elemanlar:
            t = e.get("tags", {})
            if not kategoriye_uyar(t, filtreler):
                continue
            merkez = e.get("center") or {"lat": e.get("lat"), "lon": e.get("lon")}
            if merkez.get("lat") is None:
                continue
            km = _mesafe_km(lat, lon, merkez["lat"], merkez["lon"])
            if km * 1000 > yaricap * 1.05:
                continue
            ad = t.get("name") or t.get("brand") or t.get("operator") or ""
            if not ad:
                ad = {"pharmacy": "Eczane", "atm": "ATM", "bank": "Banka", "post_office": "PTT",
                      "police": "Polis noktası"}.get(t.get("amenity"), "")
            if not ad or (ad, round(km, 1)) in gorulen:
                continue
            gorulen.add((ad, round(km, 1)))
            adres = " ".join(x for x in [t.get("addr:street"), t.get("addr:housenumber"), t.get("addr:district")] if x)
            ek = []
            if t.get("opening_hours"):
                ek.append(f"saatler: {t['opening_hours']}")
            if t.get("emergency") == "yes" or t.get("healthcare:speciality") == "emergency":
                ek.append("acil servis var")
            if t.get("iata"):
                ek.append(f"IATA: {t['iata']}")
            bulunan.append((km, f"{ad} — {km:.1f} km".replace(".", ",") + (f" ({adres})" if adres else "")
                            + (f" [{'; '.join(ek)}]" if ek else "")))
        if not bulunan:
            continue
        bulunan.sort()
        liste = "; ".join(f"{i}) {x}" for i, (_, x) in enumerate(bulunan[:en_fazla], 1))
        metin = (f"Kampüs çevresi — {baslik} ({universite}, {konum['kampus']} merkezine kuş uçuşu uzaklığa göre, "
                 f"en yakından uzağa): {liste}. Mesafeler yaklaşıktır; yol tarifi için harita uygulaması kullanın.")
        if baslik == "Hastaneler":
            metin += " Acil durumlarda 112 Acil Çağrı Merkezi aranmalıdır."
        parcalar_.append({"madde": f"Kampüs çevresi: {baslik}", "baslik": baslik, "metin": metin})

    vektor.sil(vektor.kaynak_parcalari(universite, CEVRE_KAYNAK))
    url = f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=14/{lat}/{lon}"
    idler = vektor.ekle(universite, CEVRE_KAYNAK, parcalar_, {"url": url})
    return {"kategori": len(parcalar_), "parca": len(idler)}


# ================================================================================ 3) Vikipedi
ATLANACAK_BOLUMLER = ("kaynakça", "dış bağlantılar", "ayrıca bakınız", "notlar", "kaynaklar", "dipnotlar")


def vikipedi_ogren(universite: str) -> dict:
    r = httpx.get("https://tr.wikipedia.org/w/api.php", headers=HEADERS, timeout=30, params={
        "action": "query", "format": "json", "prop": "extracts", "explaintext": 1, "redirects": 1, "titles": universite})
    r.raise_for_status()
    sayfa = next(iter(r.json()["query"]["pages"].values()))
    metin = sayfa.get("extract") or ""
    if len(metin) < 300:
        raise RuntimeError("Vikipedi'de bu üniversitenin maddesi bulunamadı.")
    baslik = sayfa["title"]
    parcalar_, bolum = [], "Genel bilgi"
    for blok in re.split(r"\n(={2,4}\s*[^=\n]+?\s*={2,4})\n", "\n" + metin):
        blok = blok.strip()
        if not blok:
            continue
        m = re.match(r"^={2,4}\s*(.+?)\s*={2,4}$", blok)
        if m:
            bolum = m.group(1)
            continue
        if bolum.lower() in ATLANACAK_BOLUMLER or len(blok) < 80:
            continue
        blok = re.sub(r"\s+", " ", blok)
        for i in range(0, len(blok), 1400):
            parcalar_.append({"madde": f"Vikipedi: {bolum}", "baslik": bolum,
                              "metin": f"{universite} hakkında ({bolum}): {blok[i:i + 1400]}"})
    parcalar_ = parcalar_[:18]
    kaynak = f"Vikipedi: {baslik}"
    vektor.sil(vektor.kaynak_parcalari(universite, kaynak))
    idler = vektor.ekle(universite, kaynak, parcalar_, {"url": f"https://tr.wikipedia.org/wiki/{baslik.replace(' ', '_')}"})
    return {"baslik": baslik, "parca": len(idler)}


# ================================================================================ 4) lisansüstü
def lisansustu_ogren(universite: str) -> dict:
    bulunan = mevzuat.lisansustu_yonetmeligi_bul(universite)
    if not bulunan:
        raise RuntimeError("mevzuat.gov.tr'de lisansüstü yönetmeliği bulunamadı.")
    if bulunan["baslik"] in vektor.kaynaklar(universite):
        return {"baslik": bulunan["baslik"], "parca": 0, "not": "zaten yüklü"}
    parcalar_ = parcala.yonetmeligi_parcala(mevzuat.metni_cek(bulunan))
    idler = vektor.ekle(universite, bulunan["baslik"], parcalar_,
                        {"url": bulunan["url"], "rg_tarih": bulunan.get("rg_tarih") or ""})
    return {"baslik": bulunan["baslik"], "parca": len(idler)}


# ================================================================================ hepsi
ADIMLAR = [("kampus", osm.kampusu_ogren), ("cevre", cevre_ogren), ("vikipedi", vikipedi_ogren),
           ("lisansustu", lisansustu_ogren)]


def zenginlestir(universite: str, yenile: bool = False):
    tamam = {d["adim"] for d in durumlar(universite) if d["durum"] == "tamam"}
    konum_var = db.satir("SELECT 1 FROM universite_konum WHERE universite=? AND lat IS NOT NULL", universite)
    for adim, fonksiyon in ADIMLAR:
        if not yenile and adim in tamam and (adim != "kampus" or konum_var):
            continue
        _durum(universite, adim, "çalışıyor")
        try:
            sonuc = fonksiyon(universite)
            durum = "tamam" if not (adim == "kampus" and not sonuc.get("kampus")) else "bulunamadı"
            _durum(universite, adim, durum, str(sonuc))
            print(f"[zenginleştir] {universite} · {adim}: {sonuc}", flush=True)
        except Exception as e:
            _durum(universite, adim, "hata", str(e))
            print(f"[zenginleştir] {universite} · {adim} HATA: {e}", flush=True)
        time.sleep(2)            # açık servisleri yormamak için


def arka_planda(universite: str, yenile: bool = False):
    """Sunucu içinde arka planda çalıştırır; aynı okul için iki kez aynı anda çalışmaz."""
    with _kilit:
        if universite in _calisanlar:
            return
        _calisanlar.add(universite)

    def is_():
        try:
            zenginlestir(universite, yenile)
        finally:
            _calisanlar.discard(universite)

    threading.Thread(target=is_, daemon=True).start()


def main():
    from . import yukleyici
    db.kur()
    print("Ortak yönetmelikler kontrol ediliyor...", flush=True)
    print("  eklenen parça:", yukleyici.ortak_yukle(), flush=True)
    for uni in sys.argv[1:] or vektor.yuklu_universiteler():
        print(f"== {uni}", flush=True)
        zenginlestir(uni)


if __name__ == "__main__":
    main()
