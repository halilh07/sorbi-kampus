"""
OpenStreetMap'ten kampüs içi mekanları (kafe, yemekhane, restoran, kütüphane...) OTOMATİK bulur.

Nasıl çalışır?
  1. Overpass API ile Türkiye'de adı "<Üniversite Adı>" ile başlayan kampüs alanları bulunur
     (amenity=university).
  2. Bu alanların İÇİNDEKİ yeme-içme ve kütüphane noktaları listelenir.
  3. Sonuç tek bir bilgi parçası olarak bilgi tabanına eklenir: "Kampüsteki mekanlar: ...".

Bilmen gereken: OSM'de mekan ADLARI ve KONUMLARI genelde var, AÇILIŞ SAATLERİ çoğu zaman yok.
Eksik saatleri personel panelden ya da öğrenciler "Bilgi Öner" ile tamamlar.

Sorgu 1-2 dakika sürebildiği için arka planda (thread) çalıştırılır.
"""
import threading

import httpx

from . import db, vektor

# Herkese açık Overpass sunucuları (ölçümde en hızlısı ilk sırada). Biri meşgulse sıradaki denenir.
SUNUCULAR = ["https://maps.mail.ru/osm/tools/overpass/api/interpreter",
             "https://overpass-api.de/api/interpreter",
             "https://overpass.kumi.systems/api/interpreter"]
HEADERS = {"User-Agent": "SorbiKampus/1.0 (hackathon prototype)"}
KAYNAK = "Kampüs Haritası (OpenStreetMap)"

TUR_AD = {"cafe": "kafe", "restaurant": "restoran", "fast_food": "fast food / kantin", "food_court": "yemekhane",
          "canteen": "yemekhane", "ice_cream": "dondurmacı", "library": "kütüphane"}

_calisanlar: set[str] = set()
_kilit = threading.Lock()


def _sorgu(universite: str) -> str:
    ad = universite.replace('"', "")
    return f"""[out:json][timeout:90];
area["ISO3166-1"="TR"][admin_level=2]->.tr;
(way(area.tr)["amenity"="university"]["name"~"^{ad}",i];
 relation(area.tr)["amenity"="university"]["name"~"^{ad}",i];)->.u;
.u out tags center;
.u map_to_area->.a;
nwr(area.a)["amenity"~"^(cafe|restaurant|fast_food|food_court|canteen|ice_cream|library)$"];
out center tags;"""


def mekanlari_getir(universite: str) -> dict:
    """{'kampusler': [...], 'mekanlar': [{ad, tur, saat, lat, lon}]} döndürür."""
    son_hata = None
    for sunucu in SUNUCULAR:
        try:
            r = httpx.post(sunucu, data={"data": _sorgu(universite)}, headers=HEADERS, timeout=120)
            r.raise_for_status()
            veri = r.json()
            # Sunucu zaman aşımına uğrarsa 200 + boş liste + "remark" döndürüyor: başarı sayma
            if "remark" in veri and not veri.get("elements"):
                raise RuntimeError(veri["remark"][:120])
            elemanlar = veri["elements"]
            break
        except Exception as e:      # sunucu meşgulse sıradakini dene
            son_hata = e
    else:
        raise RuntimeError(f"OpenStreetMap'e ulaşılamadı: {son_hata}")

    kampusler, mekanlar = [], []
    for e in elemanlar:
        t = e.get("tags", {})
        merkez = e.get("center") or {"lat": e.get("lat"), "lon": e.get("lon")}
        if t.get("amenity") == "university":
            kampusler.append({"ad": t.get("name", ""), "lat": merkez.get("lat"), "lon": merkez.get("lon")})
        elif t.get("name"):          # isimsiz noktalar öğrenciye bir şey anlatmaz
            mekanlar.append({"ad": t["name"], "tur": TUR_AD.get(t.get("amenity"), t.get("amenity")),
                             "saat": t.get("opening_hours", ""), "lat": merkez.get("lat"), "lon": merkez.get("lon")})
    # Aynı isimli tekrarları (ör. aynı kafenin iki noktası) birleştir
    gorulen, tekil = set(), []
    for m in mekanlar:
        if (m["ad"], m["tur"]) not in gorulen:
            gorulen.add((m["ad"], m["tur"]))
            tekil.append(m)
    return {"kampusler": kampusler, "mekanlar": tekil}


def ana_kampus(universite: str, kampusler: list[dict]) -> dict:
    """Birden çok kampüs alanı varsa ana kampüsü seçer (ilçe MYO'ları değil, 'Kampüs/Yerleşke' olanı)."""
    def puan(k):
        ad = k["ad"].upper()
        p = 0
        if any(x in ad for x in ("KAMPÜS", "KAMPUS", "YERLEŞKE")):
            p += 3
        if ad == universite.upper().replace("İ", "İ"):
            p += 2
        if any(x in ad for x in ("MESLEK YÜKSEKOKULU", "MYO", "YÜKSEKOKULU", "M.Y.O", "MERKEZİ", "ENSTİTÜ")):
            p -= 3
        return p
    adaylar = [k for k in kampusler if k.get("lat")]
    return max(adaylar, key=puan) if adaylar else {"ad": universite, "lat": None, "lon": None}


def parcalar(universite: str, veri: dict) -> list[dict]:
    """Mekan listesini bilgi tabanına girecek parçalara çevirir (yeme-içme ve kütüphane ayrı)."""
    kampus_adlari = ", ".join(k["ad"] for k in veri["kampusler"][:6]) or universite
    sonuc = []
    for baslik, turler in [("Kampüsteki kafeler, kantinler ve yemekhaneler", {"kafe", "restoran", "fast food / kantin", "yemekhane", "dondurmacı"}),
                           ("Kampüsteki kütüphaneler", {"kütüphane"})]:
        grup = [m for m in veri["mekanlar"] if m["tur"] in turler]
        if not grup:
            continue
        satirlar = []
        for m in grup:
            saat = f" — açılış saatleri: {m['saat']}" if m["saat"] else " — açılış saatleri kayıtlı değil"
            satirlar.append(f"{m['ad']} ({m['tur']}){saat}")
        metin = (f"{baslik} ({universite}). Kampüs alanları: {kampus_adlari}. "
                 f"OpenStreetMap haritasında kayıtlı mekanlar: " + "; ".join(satirlar) + ". "
                 "Not: Saatleri kayıtlı olmayan mekanlar için güncel saat bilgisi personelden veya mekandan teyit edilmelidir.")
        sonuc.append({"madde": baslik, "baslik": baslik, "metin": metin})
    return sonuc


def kampusu_ogren(universite: str) -> dict:
    """OSM'den mekanları çeker ve bilgi tabanına yazar (eski OSM kaydını değiştirir)."""
    veri = mekanlari_getir(universite)
    if not veri["kampusler"]:
        # Kampüs alanı bulunamadıysa elimizdeki eski bilgiyi silme
        return {"kampus": 0, "mekan": 0, "saatli": 0, "parca": 0, "not": "haritada kampüs alanı bulunamadı"}
    vektor.sil(vektor.kaynak_parcalari(universite, KAYNAK))
    ana = ana_kampus(universite, veri["kampusler"])
    lat, lon = ana["lat"], ana["lon"]
    db.calistir("INSERT OR REPLACE INTO universite_konum (universite, kampus, lat, lon, web) VALUES (?,?,?,?,?)",
                universite, ana["ad"], lat, lon, "")
    url = f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=16/{lat}/{lon}" if lat else ""
    idler = vektor.ekle(universite, KAYNAK, parcalar(universite, veri), {"url": url})
    return {"kampus": len(veri["kampusler"]), "mekan": len(veri["mekanlar"]),
            "saatli": sum(1 for m in veri["mekanlar"] if m["saat"]), "parca": len(idler)}


def arka_planda_ogren(universite: str):
    """Kampüs haritasını arka planda öğrenir; aynı okul için iki kez aynı anda çalışmaz."""
    with _kilit:
        if universite in _calisanlar:
            return
        _calisanlar.add(universite)

    def is_():
        try:
            print(f"[OSM] {universite}: {kampusu_ogren(universite)}")
        except Exception as e:
            print(f"[OSM] {universite} HATA: {e}")
        finally:
            _calisanlar.discard(universite)

    threading.Thread(target=is_, daemon=True).start()
