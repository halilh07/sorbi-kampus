"""
RAG = "önce bul, sonra cevap üret". Sorbi'nin beyni burası.

  1. Devam sorusu ise ("peki bunun için dilekçe lazım mı?") önceki konuşmayla birleştirip
     tek başına anlaşılır bir arama sorgusuna çevrilir.
  2. HİBRİT ARAMA (vektor.ara): anlam araması + kelime araması → en ilgili 8 parça
     (yönetmelikler, YÖK, kampüs bilgileri, kampüs haritası, kampüs çevresi, Vikipedi, resmi sayfalar).
  3. Gemini cevabı üretir: kaynaktaki bilgiyi SADE dille anlatır; kaynakta yoksa genel bilgiyle
     yardım eder (etiketli); okula özel ve bilinmeyen bilgiyi uydurmaz.
  4. Model zinciri: 3 farklı Gemini modeli sırayla denenir (biri meşgulse diğeri), sonra Groq
     (anahtar varsa). Hiçbiri olmazsa "hata" yerine bulunan bilgiler doğrudan gösterilir.

Asistanın üslubunu / kurallarını değiştirmek istersen SISTEM_TALIMATI'nı düzenle.
"""
import difflib
import json
import re
import time
from datetime import datetime

from google import genai
from google.genai import types

from . import config, db, vektor

_client = genai.Client(api_key=config.GEMINI_API_KEY)
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]

SISTEM_TALIMATI = """Sen "Sorbi" adlı, {universite} için çalışan Türkçe kampüs asistanısın. Öğrencilere,
akademisyenlere ve idari personele üniversite hayatıyla ilgili HER konuda yardım edersin: yönetmelikler ve
akademik işlemler, sınavlar, burslar, kampüs mekanları ve saatleri, kampüs çevresi (hastane, eczane, ulaşım,
yurt, market, banka...), etkinlikler, sosyal hayat, kariyer ve günlük öğrenci sorunları.

Konuştuğun kişi: {kisi}.
Bugün: {bugun}, {gun}.

NASIL CEVAP VERİRSİN:
1. Önce KAYNAKLAR'a bak. Cevap kaynaklarda varsa onu kullan → kaynak_turu = "kaynak".
2. Kaynağı okuyucuya havale etme: "Madde 21'e göre şöyle" deyip bırakma. Maddede/kaynakta ne yazıyorsa,
   soruyla ilgili kısmını SADE ve ANLAŞILIR cümlelerle KENDİN anlat (sayılar, yüzdeler, süreler, şartlar,
   istisnalar dahil). İstersen cümle sonunda parantez içinde kısaca kaynağı an: "(yönetmelik, Madde 21)".
3. Kaynaklarda yoksa ama soru GENEL bir konuysa (ör. Erasmus nedir, KYK bursu genel şartları, CV nasıl yazılır,
   sınav stresi, ilk yardım, 112 acil): kendi genel bilginle gerçekten yardımcı ol → kaynak_turu = "genel".
   Okula göre değişebilecek ayrıntı varsa tek cümleyle belirt.
4. Soru BU ÜNİVERSİTEYE ÖZGÜ bir ayrıntıysa (belirli tarih, ücret, saat, kişi, oda, telefon) ve kaynaklarda
   yoksa UYDURMA: bilmediğini söyle, nereye/kime sorulabileceğini öner (Öğrenci İşleri, bölüm sekreterliği,
   SKS vb.) → kaynak_turu = "yok".
5. Mekan ve mesafe sorularında kaynaktaki mesafeleri kullan ("kampüse yaklaşık 1,2 km"). Sağlıkla ilgili acil
   durumlarda 112'yi hatırlat. Kaynakta "üçüncü taraf" yazan bilgiyi öyle belirt.
6. Kaynakta saat yoksa saat uydurma; mekanları söyle, saatin kayıtlı olmadığını belirt → "eksik_bilgi": true.
7. Üslup: sıcak, net, öğrenci dostu Türkçe. ÖNCE 1-2 cümleyle doğrudan cevap, sonra gerekiyorsa madde
   işaretli ayrıntılar ve "Ne yapmalısın?" adımları. Önemli sayıları **kalın** yaz. Genelde 60-220 kelime.
8. Kişiye göre uyarla: öğrenciye "yapman gerekiyor", akademisyene "öğrencinin... / sizin...", personele
   süreç ve mevzuat odaklı. Kişinin bölüm/sınıf bilgisi varsa dikkate al.
9. Önceki konuşmayı dikkate al; devam sorularını bağlamla cevapla.
10. Köşeli parantezli kaynak numaralarını ([1], [2]) cevap metnine YAZMA; sadece "kullanilan"a koy.

SADECE şu JSON'u döndür:
{{"cevap": "...", "kaynak_turu": "kaynak|genel|yok", "eksik_bilgi": true/false, "kullanilan": [1, 3]}}"""

# Sırayla denenecek modeller (her birinin ücretsiz kotası ayrı; biri meşgulse diğeri)
MODEL_ZINCIRI = [
    (config.CEVAP_MODELI, None),
    ("gemini-3.1-flash-lite", None),
    (config.YEDEK_GEMINI_MODELI, "low"),
]


# =============================================================================== model çağrıları
def _cagir(model: str, dusunme: str | None, sistem: str, icerik, json_mu: bool, sure: int) -> str:
    r = _client.models.generate_content(
        model=model, contents=icerik,
        config=types.GenerateContentConfig(
            system_instruction=sistem, temperature=0.2,
            response_mime_type="application/json" if json_mu else None,
            thinking_config=types.ThinkingConfig(thinking_level=dusunme) if dusunme else None,
            http_options=types.HttpOptions(timeout=sure * 1000, retry_options=types.HttpRetryOptions(attempts=1))))
    if not r.text:
        raise RuntimeError("boş cevap")
    return r.text


def uret(sistem: str, icerik, json_mu: bool = True, sure: int = 15, tur: int = 2) -> tuple[str, str]:
    """Model zincirini dener; (metin, kullanılan model) döndürür. Hepsi başarısızsa son hatayı fırlatır."""
    son_hata = None
    for tekrar in range(tur):
        for model, dusunme in MODEL_ZINCIRI:
            try:
                return _cagir(model, dusunme, sistem, icerik, json_mu, sure), model
            except Exception as e:
                son_hata = e
        time.sleep(1.5)            # hepsi meşgulse kısa bir nefes, bir tur daha
    if config.GROQ_API_KEY:
        try:
            from groq import Groq
            metin = icerik if isinstance(icerik, str) else "\n\n".join(
                p.text for c in icerik for p in c.parts if getattr(p, "text", None))
            r = Groq(api_key=config.GROQ_API_KEY).chat.completions.create(
                model=config.GROQ_MODELI, temperature=0.2,
                response_format={"type": "json_object"} if json_mu else None,
                messages=[{"role": "system", "content": sistem}, {"role": "user", "content": metin}])
            return r.choices[0].message.content, "groq"
        except Exception as e:
            son_hata = e
    raise son_hata


def json_uret(sistem: str, metin: str, sure_sn: int = 60) -> dict | list:
    """Genel amaçlı: talimat + metin → JSON (web sayfası okuma gibi arka plan işleri kullanır).
    Hız sınırına takılırsa Google'ın söylediği süre kadar bekleyip tekrar dener."""
    son_hata = None
    for _ in range(3):
        try:
            return json.loads(uret(sistem, metin, json_mu=True, sure=sure_sn, tur=1)[0])
        except Exception as e:
            son_hata = e
            m = re.search(r"retry in ([\d.]+)s", str(e))
            time.sleep(min(float(m.group(1)) + 1, 45) if m else 3)
    raise son_hata


# =============================================================================== yardımcılar
def _kaynak_metni(parcalar: list[dict]) -> str:
    satirlar = []
    for i, p in enumerate(parcalar, 1):
        etiket = "ORTAK (YÖK, tüm üniversiteler)" if p["universite"] == config.ORTAK else p["universite"]
        satirlar.append(f"[{i}] ({etiket} | {p['kaynak']} | {p['madde']})\n{p['metin']}")
    return "\n\n".join(satirlar)


def _bagimsiz_soru(soru: str, gecmis: list[dict]) -> str:
    """Devam sorusunu tek başına anlaşılır bir arama sorgusuna çevirir (bulamazsa birleştirir)."""
    if not gecmis:
        return soru
    konusma = "\n".join(f"{'Kullanıcı' if m['rol'] == 'user' else 'Asistan'}: {m['metin'][:400]}" for m in gecmis[-4:])
    try:
        metin, _ = uret("Konuşmadaki SON kullanıcı sorusunu, önceki bağlamı bilmeyen birinin de anlayacağı TEK bir "
                        "arama sorgusuna çevir. Sadece sorguyu yaz, başka hiçbir şey yazma.",
                        f"{konusma}\nKullanıcı: {soru}", json_mu=False, sure=6, tur=1)
        return metin.strip().strip('"')[:300] or soru
    except Exception:
        onceki = next((m["metin"] for m in reversed(gecmis) if m["rol"] == "user"), "")
        return f"{onceki} {soru}"


def _demo_cevap(universite: str, soru: str) -> dict | None:
    """Önbellekte (daha önce verilmiş cevaplar) en benzer soruyu bulur."""
    havuz = db.onbellek(universite)
    yakin = difflib.get_close_matches(soru.strip().lower(), list(havuz), n=1, cutoff=0.75)
    return {**havuz[yakin[0]], "mod": "onbellek"} if yakin else None


def _yedek_cevap(parcalar: list[dict]) -> dict:
    """Yapay zekaya hiç ulaşılamazsa: hata yerine bulunan en ilgili bilgileri doğrudan aktar."""
    if not parcalar:
        return {"cevap": "Şu an yapay zeka servisi çok yoğun ve bu soruyla ilgili kayıtlı bir bilgi de bulamadım. "
                         "Birkaç saniye sonra tekrar sorar mısın?", "kaynak_turu": "yok", "kaynaklar": [], "mod": "yedek"}
    satirlar = ["Yapay zeka servisi şu an yoğun, bu yüzden bulduğum en ilgili bilgileri doğrudan aktarıyorum:"]
    for p in parcalar[:3]:
        metin = re.sub(r"\s+", " ", p["metin"])
        satirlar.append(f"- **{p['baslik'] or p['madde']}**: {metin[:420]}{'…' if len(metin) > 420 else ''}")
    return {"cevap": "\n".join(satirlar), "kaynak_turu": "kaynak", "kaynaklar": [_kaynak_ozeti(p) for p in parcalar[:3]],
            "mod": "yedek"}


def _kaynak_ozeti(p: dict) -> dict:
    return {k: p.get(k, "") for k in ("universite", "kaynak", "madde", "baslik", "url")}


# =============================================================================== ana fonksiyon
def sor(soru: str, universite: str, gecmis: list[dict] | None = None, rol: str = "ogrenci",
        profil: dict | None = None) -> dict:
    """gecmis: [{"rol": "user"/"asistan", "metin": "..."}] (sunucudaki sohbet hafızası)
    profil: {"bolum": ..., "sinif": ...} kişiye göre cevap için."""
    gecmis = (gecmis or [])[-config.HAFIZA_MESAJ:]
    profil = profil or {}

    # 1) BUL
    sorgu = _bagimsiz_soru(soru, gecmis)
    try:
        parcalar = vektor.ara(sorgu, universite)
    except Exception as e:                       # veritabanı bile okunamıyorsa
        print("[rag] arama hatası:", e)
        parcalar = []

    # 2) ÜRET
    kisi = config.ROLLER.get(rol, "Öğrenci")
    ek = ", ".join(x for x in [profil.get("bolum"), f"{profil['sinif']}. sınıf" if profil.get("sinif") else ""] if x)
    simdi = datetime.now()
    sistem = SISTEM_TALIMATI.format(universite=universite, kisi=f"{kisi} ({ek})" if ek else kisi,
                                    bugun=simdi.strftime("%d.%m.%Y %H:%M"), gun=GUNLER[simdi.weekday()])
    icerik = [types.Content(role="user" if m["rol"] == "user" else "model", parts=[types.Part(text=m["metin"])])
              for m in gecmis]
    icerik.append(types.Content(role="user", parts=[types.Part(
        text=f"KAYNAKLAR:\n{_kaynak_metni(parcalar) or '(ilgili kaynak bulunamadı)'}\n\nSORU: {soru}")]))
    try:
        ham, model = uret(sistem, icerik)
    except Exception as e:
        print("[rag] bütün modeller başarısız:", str(e)[:120])
        return _demo_cevap(universite, soru) or _yedek_cevap(parcalar)

    try:
        veri = json.loads(ham)
        if isinstance(veri, list):
            veri = veri[0] if veri and isinstance(veri[0], dict) else {"cevap": str(veri)}
    except json.JSONDecodeError:
        veri = {"cevap": ham, "kaynak_turu": "genel"}

    tur = veri.get("kaynak_turu") if veri.get("kaynak_turu") in ("kaynak", "genel", "yok") else "kaynak"
    kullanilan = []
    for i in veri.get("kullanilan", []) or []:
        if isinstance(i, int) and 1 <= i <= len(parcalar) and i not in kullanilan:
            kullanilan.append(i)
    cevap = (veri.get("cevap") or "").strip()
    cevap = re.sub(r"\s*\(\s*\[\d+(?:\s*[,-]\s*\d+)*\]\s*\)", "", cevap)     # "([6])" kalıntıları
    cevap = re.sub(r"\s*\[\d+(?:\s*[,-]\s*\d+)*\]", "", cevap)               # "[1, 3]" kalıntıları
    sonuc = {"cevap": cevap, "kaynak_turu": tur, "bulundu": tur != "yok",
             "eksik_bilgi": bool(veri.get("eksik_bilgi")),
             "kaynaklar": [_kaynak_ozeti(parcalar[i - 1]) for i in kullanilan] if tur == "kaynak" else [],
             "mod": model}

    # 3) Okula özel ve bilinmiyorsa → personel paneline; bulunduysa → önbelleğe
    if tur == "yok":
        sonuc["bekleyen_id"] = db.bekleyen_ekle(universite, soru)
    elif tur == "kaynak":
        db.onbellege_yaz(universite, soru, sonuc)
    return sonuc
