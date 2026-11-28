"""
FastAPI sunucusu. En kolay çalıştırma: proje klasöründeki baslat.bat'a çift tıkla. Ya da:

    .venv\\Scripts\\python -m uvicorn app.main:app --port 8000

YETKİ: Her uç nokta aşağıdaki kapılardan birini kullanır:
  - aktif_kullanici            → giriş yapmış, e-postası doğrulanmış, aktif kimliği doğrulanmış herkes
  - rol_gerekli("ogrenci")     → sadece öğrenci kimliğindeyken (ör. devamsızlık takibim)
  - rol_gerekli("akademisyen") → sadece akademisyen kimliğindeyken (ör. kapı durumum)
  - rol_gerekli("personel")    → sadece idari personel kimliğindeyken (panel, kodlar...)
Kullanıcı alan değiştirse bile bu kontroller sunucuda yapıldığı için yetki kazanamaz.
"""
import json
from collections import Counter
from datetime import datetime, timedelta

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import config, db, eposta, hesap, rag, vektor, web_kaynak, yukleyici, zenginlestir

app = FastAPI(title="Sorbi Kampüs")
db.kur()
STATIC = config.KOK / "static"


@app.get("/")
def uygulama():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")


# =========================================================================== Yetki kapıları
def _token(authorization: str | None) -> str:
    return (authorization or "").removeprefix("Bearer ").strip()


def oturumdaki(authorization: str | None = Header(None)) -> dict:
    """Sadece giriş yapmış olmak yeter (e-posta doğrulama ekranı için)."""
    k = hesap.token_kullanici(_token(authorization)) if authorization else None
    if not k:
        raise HTTPException(401, "Oturumun sona ermiş, tekrar giriş yap.")
    return k


def aktif_kullanici(k: dict = Depends(oturumdaki)) -> dict:
    if not k["eposta_dogrulandi"]:
        raise HTTPException(403, "E-posta adresini doğrulamalısın.")
    if not k["dogrulanmis"]:
        raise HTTPException(403, "Aktif kimliğin doğrulanmamış. Ayarlardan doğrulanmış bir kimliğe geç.")
    return k


def rol_gerekli(*roller: str):
    def kapi(k: dict = Depends(aktif_kullanici)) -> dict:
        if k["rol"] not in roller:
            adlar = " / ".join(config.ROLLER[r] for r in roller)
            raise HTTPException(403, f"Bu bölüm sadece {adlar} kimliğiyle kullanılabilir.")
        return k
    return kapi


def _hesap_islemi(fonksiyon, *args, **kwargs):
    try:
        return fonksiyon(*args, **kwargs)
    except hesap.YetkiHatasi as e:
        raise HTTPException(403, str(e))
    except hesap.HesapHatasi as e:
        raise HTTPException(400, str(e))


# =========================================================================== Hesap
class KayitIstek(BaseModel):
    ad: str = Field(max_length=80)
    eposta: str = Field(max_length=120)
    sifre: str = Field(max_length=200)
    universite: str
    rol: str
    kod: str = ""


class GirisIstek(BaseModel):
    eposta: str
    sifre: str


class ProfilIstek(BaseModel):
    ad: str | None = Field(default=None, max_length=80)
    universite: str | None = None
    rol: str | None = None
    kod: str = ""
    bolum: str | None = Field(default=None, max_length=80)
    sinif: str | None = Field(default=None, max_length=20)


@app.post("/api/kayit")
def kayit(istek: KayitIstek):
    token, k, gonderim = _hesap_islemi(hesap.kayit, istek.ad, istek.eposta, istek.sifre, istek.universite,
                                       istek.rol, istek.kod)
    return {"token": token, "kullanici": k, "eposta": gonderim}


@app.post("/api/giris")
def giris(istek: GirisIstek):
    token, k = _hesap_islemi(hesap.giris, istek.eposta, istek.sifre)
    return {"token": token, "kullanici": k}


@app.get("/api/ben")
def ben(k: dict = Depends(oturumdaki)):
    return k


@app.put("/api/ben")
def profil_guncelle(istek: ProfilIstek, k: dict = Depends(oturumdaki)):
    return _hesap_islemi(hesap.guncelle, k["id"], istek.ad, istek.universite, istek.rol, istek.kod,
                         istek.bolum, istek.sinif)


@app.post("/api/cikis")
def cikis(authorization: str | None = Header(None)):
    hesap.cikis(_token(authorization))
    return {"ok": True}


# --- E-posta doğrulama ve şifre sıfırlama -----------------------------------------------------
class KodIstek(BaseModel):
    kod: str = Field(max_length=10)


class SifreKodIstek(BaseModel):
    eposta: str = Field(max_length=120)


class SifreYenileIstek(BaseModel):
    eposta: str = Field(max_length=120)
    kod: str = Field(max_length=10)
    yeni_sifre: str = Field(max_length=200)


@app.post("/api/eposta/kod-gonder")
def eposta_kod_gonder(k: dict = Depends(oturumdaki)):
    if k["eposta_dogrulandi"]:
        return {"gonderildi": False, "zaten_dogrulandi": True}
    return _hesap_islemi(hesap.eposta_kodu_gonder, k["eposta"], "dogrulama")


@app.post("/api/eposta/dogrula")
def eposta_dogrula(istek: KodIstek, k: dict = Depends(oturumdaki)):
    return _hesap_islemi(hesap.eposta_dogrula, k["id"], istek.kod)


@app.post("/api/sifre/kod")
def sifre_kodu(istek: SifreKodIstek):
    return _hesap_islemi(hesap.sifre_kodu_iste, istek.eposta)


@app.post("/api/sifre/yenile")
def sifre_yenile(istek: SifreYenileIstek):
    _hesap_islemi(hesap.sifre_sifirla, istek.eposta, istek.kod, istek.yeni_sifre)
    return {"ok": True}


@app.get("/api/eposta/oneri")
def eposta_onerisi(eposta: str):
    """Kayıt ekranı: e-posta alan adından üniversiteyi tahmin eder ve akademisyen olabilir mi söyler."""
    uni = hesap.eposta_universitesi(eposta)
    return {"universite": uni, "tur": hesap.kurum_eposta_turu(eposta, uni) if uni else None}


# =========================================================================== Genel bilgiler
@app.get("/api/universiteler")
def universiteler():
    tumu = json.loads(config.UNIVERSITE_LISTESI.read_text(encoding="utf-8"))
    return {"tumu": tumu, "yuklu": vektor.yuklu_universiteler(), "roller": config.ROLLER,
            "kampus_kategorileri": config.KAMPUS_KATEGORILERI,
            "akademisyen_durumlari": config.AKADEMISYEN_DURUMLARI, "web_kaynak_turleri": web_kaynak.TURLER,
            "eposta_ayarli": eposta.ayarli_mi()}


@app.post("/api/universite/hazirla")
def universite_hazirla(k: dict = Depends(aktif_kullanici)):
    """Kullanıcının üniversitesi hazır değilse yönetmeliğini çekip yükler; kampüs haritası, çevresi,
    Vikipedi ve lisansüstü yönetmeliği arka planda öğrenilir."""
    try:
        sonuc = yukleyici.universite_yukle(k["universite"])
        if sonuc["durum"] == "zaten_yuklu" and not any(d["durum"] == "tamam" for d in zenginlestir.durumlar(k["universite"])):
            zenginlestir.arka_planda(k["universite"])
        return sonuc
    except Exception as e:
        raise HTTPException(502, f"Yönetmelik çekilemedi: {e}")


# =========================================================================== Sohbet (hafızalı)
class SoruIstek(BaseModel):
    soru: str = Field(max_length=600)


def _kimlik(k: dict) -> str:
    return hesap.kimlik(k["universite"], k["rol"])


def _sohbet_no(k: dict) -> int:
    return db.satir("SELECT sohbet_no FROM kullanici WHERE id=?", k["id"])["sohbet_no"] or 1


def _sohbet_mesajlari(k: dict, adet: int = 60) -> list[dict]:
    satirlar = db.satirlar("SELECT rol, metin, ek_json, tarih FROM sohbet_mesaj WHERE kullanici_id=? AND sohbet_no=?"
                           " AND kimlik=? ORDER BY id DESC LIMIT ?", k["id"], _sohbet_no(k), _kimlik(k), adet)
    return [{"rol": r["rol"], "metin": r["metin"], "ek": json.loads(r["ek_json"] or "{}"), "tarih": r["tarih"]}
            for r in reversed(satirlar)]


@app.get("/api/sohbet")
def sohbet(k: dict = Depends(aktif_kullanici)):
    """Mevcut sohbet (uygulama yeniden açılınca ya da başka cihazdan girilince geri gelir)."""
    return _sohbet_mesajlari(k)


@app.post("/api/sohbet/yeni")
def yeni_sohbet(k: dict = Depends(aktif_kullanici)):
    db.calistir("UPDATE kullanici SET sohbet_no=COALESCE(sohbet_no,1)+1 WHERE id=?", k["id"])
    return {"ok": True}


@app.post("/api/sor")
def sor(istek: SoruIstek, k: dict = Depends(aktif_kullanici)):
    """Soru, kullanıcının AKTİF üniversitesi ve alanı için, sohbet hafızasıyla cevaplanır."""
    soru = istek.soru.strip()
    if not soru:
        raise HTTPException(400, "Soru boş olamaz")
    gecmis = [{"rol": m["rol"], "metin": m["metin"]} for m in _sohbet_mesajlari(k, config.HAFIZA_MESAJ)]
    sonuc = rag.sor(soru, k["universite"], gecmis, k["rol"], {"bolum": k["bolum"], "sinif": k["sinif"]})
    no, kim = _sohbet_no(k), _kimlik(k)
    db.calistir("INSERT INTO sohbet_mesaj (kullanici_id, sohbet_no, kimlik, rol, metin, ek_json, tarih) VALUES (?,?,?,?,?,?,?)",
                k["id"], no, kim, "user", soru, "{}", db.simdi())
    ek = {x: sonuc.get(x) for x in ("kaynaklar", "kaynak_turu", "eksik_bilgi", "bekleyen_id", "mod")}
    db.calistir("INSERT INTO sohbet_mesaj (kullanici_id, sohbet_no, kimlik, rol, metin, ek_json, tarih) VALUES (?,?,?,?,?,?,?)",
                k["id"], no, kim, "asistan", sonuc["cevap"], json.dumps(ek, ensure_ascii=False), db.simdi())
    db.soru_kaydet(k["universite"], k["rol"], soru, sonuc.get("bulundu", False),
                   [f"{x['kaynak']} · {x['madde']}" for x in sonuc.get("kaynaklar", [])])
    return sonuc


# =========================================================================== Hocam nerede? (herkes görür)
@app.get("/api/hocalar")
def hocalar(k: dict = Depends(aktif_kullanici)):
    """Aynı üniversitede, akademisyen kimliği hâlâ doğrulanmış olanların kapı durumları."""
    sonuc = []
    for r in db.satirlar("""SELECT d.*, u.ad, u.dogrulamalar FROM akademisyen_durum d
                            JOIN kullanici u ON u.id = d.kullanici_id WHERE d.universite=?
                            ORDER BY d.guncelleme DESC""", k["universite"]):
        if hesap.kimlik(k["universite"], "akademisyen") in json.loads(r["dogrulamalar"] or "[]"):
            r.pop("dogrulamalar")
            r["durum_ad"] = config.AKADEMISYEN_DURUMLARI.get(r["durum"], r["durum"])
            sonuc.append(r)
    return sonuc


# =========================================================================== Öğrenciye özel: devamsızlık takibi
class DersIstek(BaseModel):
    ad: str = Field(max_length=80)
    haftalik_saat: int = Field(ge=1, le=40)
    hafta: int = Field(default=14, ge=1, le=20)
    sinir_yuzde: int = Field(default=30, ge=1, le=100)


class DevamsizIstek(BaseModel):
    devamsiz_saat: int = Field(ge=0, le=800)


def _ders_hesapla(d: dict) -> dict:
    toplam = d["haftalik_saat"] * d["hafta"]
    hak = int(toplam * d["sinir_yuzde"] / 100)
    return {**d, "toplam_saat": toplam, "hak": hak, "kalan": hak - d["devamsiz_saat"]}


@app.get("/api/ogrenci/dersler")
def derslerim(k: dict = Depends(rol_gerekli("ogrenci"))):
    return [_ders_hesapla(d) for d in db.satirlar("SELECT * FROM ders WHERE kullanici_id=? ORDER BY id", k["id"])]


@app.post("/api/ogrenci/dersler")
def ders_ekle(istek: DersIstek, k: dict = Depends(rol_gerekli("ogrenci"))):
    if not istek.ad.strip():
        raise HTTPException(400, "Ders adını yaz.")
    if db.satir("SELECT COUNT(*) AS n FROM ders WHERE kullanici_id=?", k["id"])["n"] >= 20:
        raise HTTPException(400, "En fazla 20 ders ekleyebilirsin.")
    db.calistir("INSERT INTO ders (kullanici_id, ad, haftalik_saat, hafta, sinir_yuzde) VALUES (?,?,?,?,?)",
                k["id"], istek.ad.strip(), istek.haftalik_saat, istek.hafta, istek.sinir_yuzde)
    return {"ok": True}


@app.put("/api/ogrenci/dersler/{id_}")
def devamsizlik_guncelle(id_: int, istek: DevamsizIstek, k: dict = Depends(rol_gerekli("ogrenci"))):
    if not db.calistir("UPDATE ders SET devamsiz_saat=? WHERE id=? AND kullanici_id=?", istek.devamsiz_saat, id_, k["id"]):
        raise HTTPException(404, "Ders bulunamadı")
    return _ders_hesapla(db.satir("SELECT * FROM ders WHERE id=?", id_))


@app.delete("/api/ogrenci/dersler/{id_}")
def ders_sil(id_: int, k: dict = Depends(rol_gerekli("ogrenci"))):
    db.calistir("DELETE FROM ders WHERE id=? AND kullanici_id=?", id_, k["id"])
    return {"ok": True}


# =========================================================================== Akademisyene özel: kapı durumu
class DurumIstek(BaseModel):
    durum: str
    unvan: str = Field(default="", max_length=40)
    bolum: str = Field(default="", max_length=80)
    ofis: str = Field(default="", max_length=60)
    aciklama: str = Field(default="", max_length=120)
    ofis_saatleri: str = Field(default="", max_length=120)


@app.get("/api/akademisyen/durum")
def durumum(k: dict = Depends(rol_gerekli("akademisyen"))):
    return db.satir("SELECT * FROM akademisyen_durum WHERE kullanici_id=?", k["id"]) or {}


@app.put("/api/akademisyen/durum")
def durum_guncelle(istek: DurumIstek, k: dict = Depends(rol_gerekli("akademisyen"))):
    if istek.durum not in config.AKADEMISYEN_DURUMLARI:
        raise HTTPException(400, "Geçersiz durum")
    db.calistir("""INSERT INTO akademisyen_durum (kullanici_id, universite, unvan, bolum, ofis, durum, aciklama, ofis_saatleri, guncelleme)
                   VALUES (?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(kullanici_id) DO UPDATE SET universite=excluded.universite, unvan=excluded.unvan,
                     bolum=excluded.bolum, ofis=excluded.ofis, durum=excluded.durum, aciklama=excluded.aciklama,
                     ofis_saatleri=excluded.ofis_saatleri, guncelleme=excluded.guncelleme""",
                k["id"], k["universite"], istek.unvan.strip(), istek.bolum.strip(), istek.ofis.strip(), istek.durum,
                istek.aciklama.strip(), istek.ofis_saatleri.strip(), db.simdi())
    return {"ok": True}


# =========================================================================== Personele özel: panel
personel = rol_gerekli("personel")


@app.get("/api/bekleyen")
def bekleyen_listesi(k: dict = Depends(personel)):
    return db.bekleyenler(k["universite"])


class CevapIstek(BaseModel):
    cevap: str = Field(max_length=1500)


@app.post("/api/bekleyen/{id_}/cevapla")
def bekleyen_cevapla(id_: int, istek: CevapIstek, k: dict = Depends(personel)):
    """Personel cevabı kaydedilir VE bilgi tabanına eklenir (öğrenen sistem)."""
    kayit = db.bekleyen_getir(id_)
    if not kayit or kayit["universite"] != k["universite"]:
        raise HTTPException(404, "Soru bulunamadı")
    if not istek.cevap.strip():
        raise HTTPException(400, "Cevap boş olamaz")
    db.bekleyen_cevapla(id_, istek.cevap.strip())
    yukleyici.personel_cevabi_ekle(kayit["universite"], kayit["soru"], istek.cevap.strip())
    return {"ok": True}


class KampusBilgiIstek(BaseModel):
    kategori: str
    baslik: str = Field(max_length=120)
    icerik: str = Field(max_length=1500)
    tarih: str = ""
    kaynak_url: str = ""


@app.get("/api/kampus-bilgi")
def kampus_bilgi_listesi(k: dict = Depends(personel)):
    return db.kampus_bilgileri(k["universite"])


@app.post("/api/kampus-bilgi")
def kampus_bilgi_ekle(istek: KampusBilgiIstek, k: dict = Depends(personel)):
    if istek.kategori not in config.KAMPUS_KATEGORILERI:
        raise HTTPException(400, "Geçersiz kategori")
    if not istek.baslik.strip() or not istek.icerik.strip():
        raise HTTPException(400, "Başlık ve içerik boş olamaz")
    idler = yukleyici.kampus_bilgisi_ekle(k["universite"], istek.kategori, istek.baslik.strip(), istek.icerik.strip(),
                                          istek.tarih.strip(), istek.kaynak_url.strip())
    yeni = db.kampus_bilgi_ekle(k["universite"], istek.kategori, istek.baslik.strip(), istek.icerik.strip(),
                                istek.tarih.strip(), k["ad"], idler, istek.kaynak_url.strip())
    return {"ok": True, "id": yeni}


@app.delete("/api/kampus-bilgi/{id_}")
def kampus_bilgi_sil(id_: int, k: dict = Depends(personel)):
    vektor.sil(db.kampus_bilgi_sil(id_, k["universite"]))
    return {"ok": True}


# --- Web kaynakları (resmi sayfaları okuyup öğrenme) ----------------------------------------
class WebKaynakIstek(BaseModel):
    url: str = Field(max_length=500)
    tur: str = "genel"


def _web_islemi(fonksiyon, *args):
    try:
        return fonksiyon(*args)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(502, f"Sayfa okunamadı: {str(e)[:200]}")


@app.get("/api/web-kaynak")
def web_kaynak_listesi(k: dict = Depends(personel)):
    return web_kaynak.listele(k["universite"])


@app.post("/api/web-kaynak")
def web_kaynak_ekle(istek: WebKaynakIstek, k: dict = Depends(personel)):
    if istek.tur not in web_kaynak.TURLER:
        raise HTTPException(400, "Geçersiz sayfa türü")
    return _web_islemi(web_kaynak.ekle, k["universite"], istek.url.strip(), istek.tur, k["ad"])


@app.post("/api/web-kaynak/{id_}/yenile")
def web_kaynak_yenile(id_: int, k: dict = Depends(personel)):
    return _web_islemi(web_kaynak.yenile, id_, k["universite"])


@app.delete("/api/web-kaynak/{id_}")
def web_kaynak_sil(id_: int, k: dict = Depends(personel)):
    web_kaynak.sil(id_, k["universite"])
    return {"ok": True}


@app.get("/api/personel/veri-durumu")
def veri_durumu(k: dict = Depends(personel)):
    """Otomatik veri kaynaklarının (harita, çevre, Vikipedi, lisansüstü) durumu."""
    return zenginlestir.durumlar(k["universite"])


@app.post("/api/personel/veri-yenile")
def veri_yenile(k: dict = Depends(personel)):
    zenginlestir.arka_planda(k["universite"], yenile=True)
    return {"ok": True, "mesaj": "Kampüs haritası, çevresi, Vikipedi ve lisansüstü yönetmeliği arka planda güncelleniyor (2-4 dk)."}


# --- Doğrulama kodları -------------------------------------------------------------------------
class KodUretIstek(BaseModel):
    rol: str


@app.get("/api/kodlar")
def kod_listesi(k: dict = Depends(personel)):
    return [{**x, "rol_ad": config.ROLLER.get(x["rol"], x["rol"])} for x in hesap.kodlar(k["universite"])]


@app.post("/api/kodlar")
def kod_uret(istek: KodUretIstek, k: dict = Depends(personel)):
    return _hesap_islemi(hesap.kod_uret, k["universite"], istek.rol, k["id"])


# --- İstatistik ---------------------------------------------------------------------------------
@app.get("/api/istatistik")
def istatistik(k: dict = Depends(personel)):
    uni = k["universite"]
    log = db.satirlar("SELECT * FROM soru_log WHERE universite=?", uni)
    hafta_once = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    maddeler = Counter(m for r in log for m in json.loads(r["kaynaklar"] or "[]"))
    kaynaklar = vektor.kaynaklar(uni)
    return {
        "toplam": len(log),
        "son7gun": sum(1 for r in log if r["tarih"] >= hafta_once),
        "cevaplanan_yuzde": round(100 * sum(r["bulundu"] for r in log) / len(log)) if log else 0,
        "rol_dagilimi": {config.ROLLER.get(r, r): n for r, n in Counter(r["rol"] for r in log).items()},
        "en_cok_kullanilan": [{"kaynak": m, "sayi": n} for m, n in maddeler.most_common(5)],
        "son_cevaplanamayan": [r["soru"] for r in sorted(log, key=lambda r: r["id"], reverse=True) if not r["bulundu"]][:5],
        "bekleyen_soru": db.satir("SELECT COUNT(*) AS n FROM bekleyen WHERE universite=? AND durum='bekliyor'", uni)["n"],
        "kampus_bilgi": db.satir("SELECT COUNT(*) AS n FROM kampus_bilgi WHERE universite=?", uni)["n"],
        "web_kaynak": db.satir("SELECT COUNT(*) AS n FROM web_kaynak WHERE universite=?", uni)["n"],
        "bilgi_kaynagi": len(kaynaklar) + len(vektor.kaynaklar(config.ORTAK)),
        "veri_durumu": zenginlestir.durumlar(uni),
        "kullanici": {config.ROLLER.get(r["rol"], r["rol"]): r["n"] for r in
                      db.satirlar("SELECT rol, COUNT(*) AS n FROM kullanici WHERE universite=? GROUP BY rol", uni)},
    }
