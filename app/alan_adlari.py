"""
Üniversitelerin resmi e-posta / web alan adlarını (ör. pau.edu.tr) Wikidata'dan çıkarır ve
data/universite_alanlari.json dosyasına yazar. Akademisyenlerin kurum e-postasıyla kendini
doğrulaması bu listeye dayanır. Bir kez çalıştırmak yeterli:

    .venv\\Scripts\\python -m app.alan_adlari

Listede eksik / yanlış alan adı varsa EK_ALAN_ADLARI sözlüğüne elle ekle ve tekrar çalıştır.
"""
import json
import re
import time
from urllib.parse import urlparse

import httpx

from . import config

DOSYA = config.DATA / "universite_alanlari.json"

# Wikidata'da olmayan ya da ek alan adı kullanan okullar (elle doğrulanmış)
EK_ALAN_ADLARI = {
    "Pamukkale Üniversitesi": ["pau.edu.tr", "pamukkale.edu.tr"],
}

SORGU = """SELECT ?u ?ad ?site WHERE {
  ?u wdt:P17 wd:Q43; wdt:P856 ?site.
  { ?u wdt:P31 wd:Q3918 } UNION { ?u wdt:P31 wd:Q875538 } UNION { ?u wdt:P31 wd:Q902104 }
  UNION { ?u wdt:P31 wd:Q23002054 } UNION { ?u wdt:P31 wd:Q15936437 } UNION { ?u wdt:P31 wd:Q38723 }
  { ?u rdfs:label ?ad } UNION { ?u skos:altLabel ?ad }
  FILTER(LANG(?ad) = "tr")
}"""


def normal(ad: str) -> str:
    ad = ad.replace("İ", "i").replace("I", "ı").lower()
    return re.sub(r"\s+", " ", ad).strip()


def alan_adi(url: str) -> str | None:
    """'http://www.pau.edu.tr/pau/' → 'pau.edu.tr' (sadece .edu.tr alan adları)."""
    host = (urlparse(url).hostname or "").lower()
    host = re.sub(r"^www\d*\.", "", host)
    m = re.search(r"([a-z0-9-]+\.edu\.tr)$", host)
    return m.group(1) if m else None


def _wikidata_api(universiteler: list[str]) -> dict[str, set]:
    """Wikidata'nın normal API'si: Türkçe Vikipedi başlığıyla (50'şerli) öğeyi bulup
    'resmi web sitesi' (P856) değerini alır. Sorgu servisi (SPARQL) kapalıyken de çalışır."""
    sonuc: dict[str, set] = {}
    for i in range(0, len(universiteler), 50):
        grup = universiteler[i:i + 50]
        for bekle in (0, 10, 30, 60, 90):
            time.sleep(bekle)
            r = httpx.get("https://www.wikidata.org/w/api.php", timeout=60,
                          headers={"User-Agent": "SorbiKampus/1.0 (hackathon prototype)"},
                          params={"action": "wbgetentities", "sites": "trwiki", "titles": "|".join(grup),
                                  "props": "claims|sitelinks", "sitefilter": "trwiki", "format": "json"})
            if r.status_code != 429:
                break
            print("Wikidata meşgul, bekleniyor...", flush=True)
        r.raise_for_status()
        for oge in r.json().get("entities", {}).values():
            baslik = oge.get("sitelinks", {}).get("trwiki", {}).get("title")
            if not baslik:
                continue
            for c in oge.get("claims", {}).get("P856", []):
                url = c.get("mainsnak", {}).get("datavalue", {}).get("value")
                alan = alan_adi(url) if isinstance(url, str) else None
                if alan:
                    sonuc.setdefault(normal(baslik), set()).add(alan)
        time.sleep(5)
    return sonuc


def _wikidata_sparql() -> dict[str, set]:
    r = httpx.get("https://query.wikidata.org/sparql", params={"query": SORGU, "format": "json"},
                  headers={"User-Agent": "SorbiKampus/1.0 (hackathon prototype)",
                           "Accept": "application/sparql-results+json"}, timeout=120)
    r.raise_for_status()
    wd: dict[str, set] = {}
    for b in r.json()["results"]["bindings"]:
        alan = alan_adi(b["site"]["value"])
        if alan:
            wd.setdefault(normal(b["ad"]["value"]), set()).add(alan)
    return wd


def olustur() -> dict:
    universiteler = json.loads(config.UNIVERSITE_LISTESI.read_text(encoding="utf-8"))
    wd = _wikidata_api(universiteler)
    try:                               # ek isimler (kısaltma, eski ad) için sorgu servisi; kapalıysa geç
        for k, v in _wikidata_sparql().items():
            wd.setdefault(k, set()).update(v)
    except Exception as e:
        print("(Wikidata sorgu servisi kullanılamadı, sadece API sonuçları kullanılıyor:", str(e)[:60], ")")
    sonuc = {}
    for u in universiteler:
        alanlar = set(wd.get(normal(u), set())) | set(EK_ALAN_ADLARI.get(u, []))
        if alanlar:
            sonuc[u] = sorted(alanlar)
    DOSYA.write_text(json.dumps(sonuc, ensure_ascii=False, indent=1), encoding="utf-8")
    return sonuc


if __name__ == "__main__":
    s = olustur()
    print(f"{len(s)} üniversitenin alan adı yazıldı → {DOSYA}")
