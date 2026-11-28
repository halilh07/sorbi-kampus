"""
Vektör veritabanı (ChromaDB) + embedding (Gemini).

Burası projenin "yapay zeka algoritması" kısmı: metinleri anlamını temsil eden
sayı dizilerine (vektör) çevirir ve bir soruya ANLAMCA en yakın parçaları bulur.
Kelimeler aynı olmasa bile ("derslere gitmedim" ~ "devam zorunluluğu") bulur.

Her parçanın üzerinde bir `universite` etiketi var. Arama yapılırken sadece
seçilen üniversitenin parçaları + ORTAK (YÖK) parçalar taranır.
"""
import hashlib
import re
import time

import chromadb
from google import genai
from google.genai import types

from . import config

_client = genai.Client(api_key=config.GEMINI_API_KEY)
_db = chromadb.PersistentClient(path=str(config.CHROMA_KLASORU))
# cosine = anlam benzerliği için standart ölçü
_koleksiyon = _db.get_or_create_collection("sorbi", metadata={"hnsw:space": "cosine"})


def embed(metinler: list[str], gorev: str, bekle_izni: bool = True) -> list[list[float]]:
    """Metinleri vektöre çevirir. gorev: 'RETRIEVAL_DOCUMENT' (belge) veya 'RETRIEVAL_QUERY' (soru).
    bekle_izni=False: hız sınırında beklemeden hata verir (kullanıcı sorusunda bekletmeyiz,
    kelime aramasına geçeriz)."""
    # Ücretsiz katman dakikada ~100 METİN kabul ediyor (her metin bir istek sayılıyor).
    # Bu yüzden 50'şerlik gruplar halinde gönderip sınıra takılınca Google'ın
    # söylediği süre kadar bekliyoruz. Ücretli anahtarda bu bekleme hiç yaşanmaz.
    sonuc = []
    for i in range(0, len(metinler), 50):
        grup = metinler[i:i + 50]
        for deneme in range(6):
            try:
                r = _client.models.embed_content(
                    model=config.EMBED_MODELI, contents=grup,
                    config=types.EmbedContentConfig(task_type=gorev,
                                                    output_dimensionality=config.EMBED_BOYUTU,
                                                    http_options=types.HttpOptions(
                                                        timeout=30000 if bekle_izni else 8000,
                                                        retry_options=None if bekle_izni else types.HttpRetryOptions(attempts=1))))
                sonuc.extend(e.values for e in r.embeddings)
                break
            except Exception as e:
                if deneme == 5 or "429" not in str(e) or not bekle_izni:
                    raise
                m = re.search(r"retry in ([\d.]+)s", str(e))
                bekle = float(m.group(1)) + 1 if m else 20
                print(f"   (Gemini hız sınırı, {bekle:.0f} sn bekleniyor...)")
                time.sleep(bekle)
    return sonuc


def ekle(universite: str, kaynak: str, parcalar: list[dict], ekstra: dict | None = None) -> list[str]:
    """Parçaları vektörleştirip veritabanına yazar, eklenen parçaların id'lerini döndürür.
    Aynı parça iki kez eklenmez."""
    if not parcalar:
        return []
    metinler = [(p["baslik"] + " - " if p.get("baslik") else "") + p["metin"] for p in parcalar]
    idler = [hashlib.md5(f"{universite}|{kaynak}|{i}|{m}".encode()).hexdigest()
             for i, m in enumerate(metinler)]
    vektorler = embed(metinler, "RETRIEVAL_DOCUMENT")
    meta = [{"universite": universite, "kaynak": kaynak, "madde": p["madde"],
             "baslik": p.get("baslik", ""), **(ekstra or {})} for p in parcalar]
    _koleksiyon.upsert(ids=idler, embeddings=vektorler, documents=metinler, metadatas=meta)
    _sozluk_onbellek.clear()
    return idler


def sil(idler: list[str]):
    """Verilen parçaları vektör DB'den siler (ör. personel bir kampüs bilgisini kaldırınca)."""
    if idler:
        _koleksiyon.delete(ids=idler)
        _sozluk_onbellek.clear()


# ============================================================================ ANLAM araması
_soru_vektor_onbellek: dict[str, list[float]] = {}


def anlam_ara(soru: str, universite: str, adet: int) -> list[dict]:
    """Soruya ANLAMCA en yakın parçalar (embedding + ChromaDB)."""
    if soru not in _soru_vektor_onbellek:
        if len(_soru_vektor_onbellek) > 500:
            _soru_vektor_onbellek.clear()
        _soru_vektor_onbellek[soru] = embed([soru], "RETRIEVAL_QUERY", bekle_izni=False)[0]
    r = _koleksiyon.query(query_embeddings=[_soru_vektor_onbellek[soru]], n_results=adet,
                          where={"universite": {"$in": [universite, config.ORTAK]}})
    return [{**meta, "id": i, "metin": metin, "benzerlik": round(1 - uzaklik, 3)}
            for i, metin, meta, uzaklik in zip(r["ids"][0], r["documents"][0], r["metadatas"][0], r["distances"][0])]


# ============================================================================ KELİME araması (BM25)
# Embedding servisi hız sınırına takılsa bile çalışır; ayrıca özel isimleri ("Ay Kafe",
# "hastane", "Madde 21") anlam aramasından daha iyi yakalar. İkisi birleştirilir (hibrit).
_DURAK = set("ve veya ile bir bu şu o için mı mi mu mü ne nasıl kaç nedir var yok de da ki hangi "
             "en çok daha gibi olan olarak ise ama acaba lütfen bana benim beni sen biz siz neler "
             "nerede ne zaman zaman saat mıdır midir".split())
_sozluk_onbellek: dict[str, tuple[float, dict]] = {}


def _kucuk(s: str) -> str:
    return s.replace("I", "ı").replace("İ", "i").lower()


def _tokenler(metin: str) -> list[str]:
    # Türkçe ekleri kabaca atmak için kelimenin ilk 5 harfi kullanılır (hastanesi → hasta)
    return [k[:5] for k in re.findall(r"[a-zçğıöşü0-9]+", _kucuk(metin)) if len(k) > 1 and k not in _DURAK]


def _belgeler(universite: str) -> dict:
    """Üniversite + ortak parçaların BM25 için hazırlanmış hali (2 dk önbellekli)."""
    simdi = time.time()
    if universite in _sozluk_onbellek and simdi - _sozluk_onbellek[universite][0] < 120:
        return _sozluk_onbellek[universite][1]
    r = _koleksiyon.get(where={"universite": {"$in": [universite, config.ORTAK]}}, include=["documents", "metadatas"])
    tokenler = [_tokenler(d) for d in r["documents"]]
    df: dict[str, int] = {}
    for t in tokenler:
        for k in set(t):
            df[k] = df.get(k, 0) + 1
    veri = {"ids": r["ids"], "docs": r["documents"], "metas": r["metadatas"], "tok": tokenler, "df": df,
            "ort": (sum(map(len, tokenler)) / len(tokenler)) if tokenler else 1}
    _sozluk_onbellek[universite] = (simdi, veri)
    return veri


def kelime_ara(soru: str, universite: str, adet: int) -> list[dict]:
    import math
    v = _belgeler(universite)
    n, sorgu = len(v["docs"]), set(_tokenler(soru))
    if not n or not sorgu:
        return []
    puanlar = []
    for i, t in enumerate(v["tok"]):
        if not t:
            continue
        sayim: dict[str, int] = {}
        for k in t:
            if k in sorgu:
                sayim[k] = sayim.get(k, 0) + 1
        if not sayim:
            continue
        p = 0.0
        for k, f in sayim.items():
            idf = math.log(1 + (n - v["df"][k] + 0.5) / (v["df"][k] + 0.5))
            p += idf * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * len(t) / v["ort"]))
        puanlar.append((p, i))
    puanlar.sort(reverse=True)
    return [{**v["metas"][i], "id": v["ids"][i], "metin": v["docs"][i], "benzerlik": round(p, 2)} for p, i in puanlar[:adet]]


def ara(soru: str, universite: str, adet: int = config.KAC_PARCA) -> list[dict]:
    """HİBRİT arama: anlam + kelime sonuçları Reciprocal Rank Fusion ile birleştirilir.
    Embedding servisi çalışmazsa sadece kelime araması kullanılır (asla hata vermez)."""
    listeler = []
    try:
        listeler.append(anlam_ara(soru, universite, adet + 4))
    except Exception as e:
        print(f"[arama] anlam araması kullanılamadı, kelime aramasıyla devam: {str(e)[:80]}")
    listeler.append(kelime_ara(soru, universite, adet + 4))
    puan: dict[str, float] = {}
    parca: dict[str, dict] = {}
    for liste in listeler:
        for sira, p in enumerate(liste):
            puan[p["id"]] = puan.get(p["id"], 0) + 1 / (60 + sira)
            parca.setdefault(p["id"], p)
    en_iyi = sorted(puan, key=puan.get, reverse=True)[:adet]
    return [parca[i] for i in en_iyi]


def yuklu_universiteler() -> list[str]:
    """Yönetmeliği veritabanında olan üniversiteler (ORTAK hariç).
    Sadece kampüs bilgisi / personel cevabı olan okul 'hazır' sayılmaz."""
    metalar = _koleksiyon.get(include=["metadatas"])["metadatas"]
    return sorted({m["universite"] for m in metalar
                   if m["universite"] != config.ORTAK and "YÖNETMELİ" in m["kaynak"].upper()})


def universite_var_mi(universite: str) -> bool:
    return bool(_koleksiyon.get(where={"universite": universite}, limit=1)["ids"])


def kaynak_parcalari(universite: str, kaynak: str) -> list[str]:
    """Bir üniversitenin belirli bir kaynaktan gelen parça id'leri (güncellerken eskisini silmek için)."""
    return _koleksiyon.get(where={"$and": [{"universite": universite}, {"kaynak": kaynak}]})["ids"]


def kaynaklar(universite: str) -> list[str]:
    metalar = _koleksiyon.get(where={"universite": universite}, include=["metadatas"])["metadatas"]
    return sorted({m["kaynak"] for m in metalar})
