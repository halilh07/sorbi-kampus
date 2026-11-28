"""
Hesap işlemleri: kayıt, giriş, e-posta doğrulama, şifre sıfırlama, profil ve KİMLİK DOĞRULAMA.

KİMLİK = "üniversite + alan" (ör. "Pamukkale Üniversitesi|akademisyen").

Neden önemli? Personel paneli Sorbi'nin HERKESE söyleyeceği bilgiyi değiştirir (soru cevaplar,
kampüs bilgisi ekler/siler, web kaynağı öğretir, kod üretir) ve öğrencilerin sorularını görür.
Akademisyen kimliği "Hocam Nerede?" ekranında bir hocanın adına durum yayınlar. Bu yüzden bu
kimlikleri sahiplenmek doğrulama ister.

DOĞRULAMA YOLLARI (hepsi ücretsiz):
  1. E-POSTA SAHİPLİĞİ (herkes): Kayıttan sonra e-postaya 6 haneli kod gider. Doğrulanmadan
     uygulama kullanılamaz.
  2. KURUM E-POSTASI (akademisyen): Adres tam olarak üniversitenin resmi alan adındaysa
     (ör. ad.soyad@pau.edu.tr) akademisyen kimliği kodsuz verilir. Öğrenci alt alan adları
     (ör. @ogr.pau.edu.tr) bunu sağlamaz.
  3. DOĞRULAMA KODU (personel ve diğer her durum): O üniversitenin personelinin panelden ürettiği
     tek kullanımlık, 7 gün geçerli kod. İdari personel yetkisi SADECE bu yolla verilir
     (yetkiyi mevcut yetkili verir).

Geçiş kuralları:
  - Öğrenci kaydı serbest. Öğrenci başka üniversitede öğrenci olabilir (yetki kazanmaz).
  - Doğrulanmış kimlikler arasında serbest geçiş; yeni kimlik = yukarıdaki yollardan biri.
  - Personel/akademisyen → öğrenci geçişi de kod ister (öğrenciye özel kişisel araçlar).
  - Her istekte sunucu aktif kimliğin doğrulanmış olduğunu tekrar kontrol eder.
"""
import hashlib
import hmac
import json
import random
import secrets
from datetime import datetime, timedelta

from . import config, db, eposta

KOD_GECERLILIK_GUN = 7
EPOSTA_KOD_DAKIKA = 10
EPOSTA_KOD_DENEME = 5
EPOSTA_TEKRAR_SN = 60
_KOD_HARFLERI = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # karışan harfler (0/O, 1/I) yok


class HesapHatasi(Exception):
    """Kullanıcıya gösterilecek hata (ör. 'Bu e-posta zaten kayıtlı')."""


class YetkiHatasi(HesapHatasi):
    """Doğrulanmamış bir kimliğe geçme denemesi."""


# =============================================================================== yardımcılar
def _ozet(sifre: str, tuz: str | None = None) -> str:
    tuz = tuz or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", sifre.encode(), tuz.encode(), 200_000).hex()
    return f"{tuz}${h}"


def _sifre_dogru(sifre: str, kayitli: str) -> bool:
    return hmac.compare_digest(_ozet(sifre, kayitli.split("$", 1)[0]), kayitli)


def _universiteler() -> set[str]:
    return set(json.loads(config.UNIVERSITE_LISTESI.read_text(encoding="utf-8")))


_alan_onbellek: dict = {"zaman": None, "veri": {}}


def _alan_adlari() -> dict[str, list[str]]:
    """Üniversite → e-posta alan adları (dosya değişince yeniden okunur)."""
    if not config.ALAN_ADLARI.exists():
        return {}
    zaman = config.ALAN_ADLARI.stat().st_mtime
    if _alan_onbellek["zaman"] != zaman:
        _alan_onbellek.update(zaman=zaman, veri=json.loads(config.ALAN_ADLARI.read_text(encoding="utf-8")))
    return _alan_onbellek["veri"]


def kimlik(universite: str, rol: str) -> str:
    return f"{universite}|{rol}"


def kurum_eposta_turu(adres: str, universite: str) -> str | None:
    """'personel' = tam kurum alan adı (pau.edu.tr), 'ogrenci' = alt alan adı (ogr.pau.edu.tr),
    None = bu üniversiteye ait değil."""
    alan = adres.strip().lower().rsplit("@", 1)[-1]
    for a in _alan_adlari().get(universite, []):
        if alan == a:
            return "personel"
        if alan.endswith("." + a):
            return "ogrenci"
    return None


def eposta_universitesi(adres: str) -> str | None:
    """E-posta alan adından üniversiteyi tahmin eder (kayıt ekranında otomatik seçim için)."""
    alan = adres.strip().lower().rsplit("@", 1)[-1]
    for uni, alanlar in _alan_adlari().items():
        if any(alan == a or alan.endswith("." + a) for a in alanlar):
            return uni
    return None


def _kontrol(ad=None, eposta_=None, sifre=None, universite=None, rol=None):
    if ad is not None and len(ad.strip()) < 2:
        raise HesapHatasi("Adını yazmalısın.")
    if eposta_ is not None and ("@" not in eposta_ or "." not in eposta_.split("@")[-1] or " " in eposta_.strip()):
        raise HesapHatasi("Geçerli bir e-posta adresi yaz.")
    if sifre is not None and len(sifre) < 6:
        raise HesapHatasi("Şifre en az 6 karakter olmalı.")
    if universite is not None and universite not in _universiteler():
        raise HesapHatasi("Üniversiteni listeden seç.")
    if rol is not None and rol not in config.ROLLER:
        raise HesapHatasi("Alanını seç (öğrenci, akademisyen, personel).")


def disari(k: dict) -> dict:
    """Kullanıcı kaydının uygulamaya gönderilecek hali (şifre özeti hariç)."""
    dogrulamalar = json.loads(k.get("dogrulamalar") or "[]")
    return {"id": k["id"], "ad": k["ad"], "eposta": k["eposta"], "universite": k["universite"],
            "rol": k["rol"], "rol_ad": config.ROLLER.get(k["rol"], k["rol"]),
            "bolum": k.get("bolum") or "", "sinif": k.get("sinif") or "",
            "eposta_dogrulandi": bool(k.get("eposta_dogrulandi")),
            "kurum_epostasi": kurum_eposta_turu(k["eposta"], k["universite"]) is not None,
            "kimlikler": [{"universite": d.split("|")[0], "rol": d.split("|")[1],
                           "rol_ad": config.ROLLER.get(d.split("|")[1], "")} for d in dogrulamalar],
            "dogrulanmis": kimlik(k["universite"], k["rol"]) in dogrulamalar}


# =============================================================================== kurum kodları
def kod_uret(universite: str, rol: str, olusturan_id: int | None) -> dict:
    _kontrol(universite=universite, rol=rol)
    kisa = "".join(c for c in universite.upper() if c.isalpha())[:3] or "UNI"
    kisa = kisa.translate(str.maketrans("ÇĞİÖŞÜ", "CGIOSU"))
    kod = f"{kisa}-" + "".join(secrets.choice(_KOD_HARFLERI) for _ in range(6))
    son = (datetime.now() + timedelta(days=KOD_GECERLILIK_GUN)).strftime("%Y-%m-%d %H:%M")
    db.calistir("INSERT INTO dogrulama_kodu (kod, universite, rol, olusturan_id, olusturma, son_kullanma)"
                " VALUES (?,?,?,?,?,?)", kod, universite, rol, olusturan_id, db.simdi(), son)
    return {"kod": kod, "universite": universite, "rol": rol, "rol_ad": config.ROLLER[rol], "son_kullanma": son}


def kodlar(universite: str) -> list[dict]:
    return db.satirlar("""SELECT d.kod, d.rol, d.olusturma, d.son_kullanma, d.kullanma, k.ad AS kullanan
                          FROM dogrulama_kodu d LEFT JOIN kullanici k ON k.id = d.kullanan_id
                          WHERE d.universite=? ORDER BY d.olusturma DESC LIMIT 50""", universite)


def _kod_gecerli(kod: str, universite: str, rol: str) -> dict:
    kayit = db.satir("SELECT * FROM dogrulama_kodu WHERE kod=?", (kod or "").strip().upper())
    if not kayit or kayit["universite"] != universite or kayit["rol"] != rol:
        raise YetkiHatasi(f"Bu doğrulama kodu {universite} · {config.ROLLER.get(rol, rol)} için geçerli değil.")
    if kayit["kullanan_id"]:
        raise YetkiHatasi("Bu doğrulama kodu daha önce kullanılmış.")
    if kayit["son_kullanma"] < db.simdi():
        raise YetkiHatasi("Bu doğrulama kodunun süresi dolmuş. Yenisini iste.")
    return kayit


def _kodu_kullan(kod: str, universite: str, rol: str, kullanici_id: int):
    kayit = _kod_gecerli(kod, universite, rol)
    db.calistir("UPDATE dogrulama_kodu SET kullanan_id=?, kullanma=? WHERE kod=?", kullanici_id, db.simdi(), kayit["kod"])


def _yol_bul(adres: str, universite: str, rol: str, kod: str) -> str:
    """Bu kimliği almak için hangi doğrulama yolu kullanılacak: 'serbest' | 'kurum' | 'kod'.
    Uygun yol yoksa YetkiHatasi."""
    if kod.strip():
        _kod_gecerli(kod, universite, rol)
        return "kod"
    if rol == "akademisyen" and kurum_eposta_turu(adres, universite) == "personel":
        return "kurum"
    if rol == "akademisyen":
        alanlar = _alan_adlari().get(universite)
        ipucu = f" (ör. ad.soyad@{alanlar[0]})" if alanlar else ""
        raise YetkiHatasi(f"Akademisyen kimliği için {universite} kurum e-postası{ipucu} ya da "
                          "personelden alınan doğrulama kodu gerekiyor.")
    raise YetkiHatasi(f"{config.ROLLER[rol]} kimliği için {universite} personelinin verdiği doğrulama kodu gerekiyor.")


# =============================================================================== e-posta kodları
def _kod_ozet(kod: str) -> str:
    return hashlib.sha256(kod.encode()).hexdigest()


def eposta_kodu_gonder(adres: str, amac: str) -> dict:
    """6 haneli kodu üretir, özetini saklar, e-postayla gönderir (60 sn'de bir)."""
    adres = adres.strip().lower()
    son = db.satir("SELECT olusturma FROM eposta_kodu WHERE eposta=? AND amac=?", adres, amac)
    if son and (datetime.now() - datetime.strptime(son["olusturma"], "%Y-%m-%d %H:%M:%S")).total_seconds() < EPOSTA_TEKRAR_SN:
        raise HesapHatasi("Yeni kod istemek için 1 dakika bekle.")
    kod = f"{random.SystemRandom().randint(0, 999999):06d}"
    simdi = datetime.now()
    db.calistir("INSERT OR REPLACE INTO eposta_kodu (eposta, amac, kod_ozet, son_kullanma, deneme, olusturma)"
                " VALUES (?,?,?,?,0,?)", adres, amac, _kod_ozet(kod),
                (simdi + timedelta(minutes=EPOSTA_KOD_DAKIKA)).strftime("%Y-%m-%d %H:%M:%S"),
                simdi.strftime("%Y-%m-%d %H:%M:%S"))
    try:
        return eposta.kod_gonder(adres, kod, amac)
    except Exception as e:
        db.calistir("DELETE FROM eposta_kodu WHERE eposta=? AND amac=?", adres, amac)
        raise HesapHatasi(f"E-posta gönderilemedi ({str(e)[:80]}). SMTP ayarlarını kontrol et.")


def _eposta_kodunu_kontrol(adres: str, amac: str, kod: str):
    adres = adres.strip().lower()
    k = db.satir("SELECT * FROM eposta_kodu WHERE eposta=? AND amac=?", adres, amac)
    if not k:
        raise HesapHatasi("Önce kod iste.")
    if k["son_kullanma"] < datetime.now().strftime("%Y-%m-%d %H:%M:%S"):
        raise HesapHatasi("Kodun süresi doldu. Yeni kod iste.")
    if k["deneme"] >= EPOSTA_KOD_DENEME:
        raise HesapHatasi("Çok fazla hatalı deneme. Yeni kod iste.")
    if not hmac.compare_digest(_kod_ozet((kod or "").strip()), k["kod_ozet"]):
        db.calistir("UPDATE eposta_kodu SET deneme=deneme+1 WHERE eposta=? AND amac=?", adres, amac)
        kalan = EPOSTA_KOD_DENEME - k["deneme"] - 1
        raise HesapHatasi(f"Kod hatalı. {kalan} deneme hakkın kaldı.")
    db.calistir("DELETE FROM eposta_kodu WHERE eposta=? AND amac=?", adres, amac)


def eposta_dogrula(kid: int, kod: str) -> dict:
    k = db.satir("SELECT * FROM kullanici WHERE id=?", kid)
    _eposta_kodunu_kontrol(k["eposta"], "dogrulama", kod)
    db.calistir("UPDATE kullanici SET eposta_dogrulandi=1 WHERE id=?", kid)
    return kullanici_getir(kid)


def sifre_sifirla(adres: str, kod: str, yeni_sifre: str):
    _kontrol(sifre=yeni_sifre)
    k = db.satir("SELECT id FROM kullanici WHERE eposta=?", adres.strip().lower())
    if not k:
        raise HesapHatasi("Kod hatalı ya da süresi dolmuş.")
    _eposta_kodunu_kontrol(adres, "sifre", kod)
    # Şifre sıfırlanınca e-posta da kanıtlanmış olur; eski oturumlar kapatılır
    db.calistir("UPDATE kullanici SET sifre=?, eposta_dogrulandi=1 WHERE id=?", _ozet(yeni_sifre), k["id"])
    db.calistir("DELETE FROM oturum WHERE kullanici_id=?", k["id"])


def sifre_kodu_iste(adres: str) -> dict:
    """Kayıtlı olmayan adres için de aynı cevabı verir (hangi e-postaların kayıtlı olduğu sızmasın)."""
    if db.satir("SELECT 1 FROM kullanici WHERE eposta=?", adres.strip().lower()):
        return eposta_kodu_gonder(adres, "sifre")
    return {"gonderildi": True, "gelistirici_kodu": None}


# =============================================================================== kayıt / giriş
def _oturum_ac(kullanici_id: int) -> str:
    token = secrets.token_urlsafe(32)
    db.calistir("INSERT INTO oturum VALUES (?,?,?)", token, kullanici_id, db.simdi())
    return token


def kayit(ad: str, eposta_: str, sifre: str, universite: str, rol: str, kod: str = "",
          eposta_dogrulandi: bool = False) -> tuple[str, dict, dict]:
    """(token, kullanıcı, e-posta gönderim sonucu) döndürür."""
    eposta_ = eposta_.strip().lower()
    _kontrol(ad, eposta_, sifre, universite, rol)
    if db.satir("SELECT 1 FROM kullanici WHERE eposta=?", eposta_):
        raise HesapHatasi("Bu e-posta ile zaten bir hesap var. Giriş yapmayı dene.")
    yol = "serbest" if rol == "ogrenci" else _yol_bul(eposta_, universite, rol, kod)
    kid = db.calistir("INSERT INTO kullanici (ad, eposta, sifre, universite, rol, tarih, dogrulamalar, eposta_dogrulandi)"
                      " VALUES (?,?,?,?,?,?,?,?)", ad.strip(), eposta_, _ozet(sifre), universite, rol, db.simdi(),
                      json.dumps([kimlik(universite, rol)], ensure_ascii=False), int(eposta_dogrulandi))
    if yol == "kod":
        _kodu_kullan(kod, universite, rol, kid)
    gonderim = {"gonderildi": False, "gelistirici_kodu": None}
    if not eposta_dogrulandi:
        try:
            gonderim = eposta_kodu_gonder(eposta_, "dogrulama")
        except HesapHatasi as e:
            gonderim = {"gonderildi": False, "gelistirici_kodu": None, "hata": str(e)}
    return _oturum_ac(kid), kullanici_getir(kid), gonderim


def giris(eposta_: str, sifre: str) -> tuple[str, dict]:
    k = db.satir("SELECT * FROM kullanici WHERE eposta=?", eposta_.strip().lower())
    if not k or not _sifre_dogru(sifre, k["sifre"]):
        raise HesapHatasi("E-posta veya şifre hatalı.")
    return _oturum_ac(k["id"]), disari(k)


def kullanici_getir(kid: int) -> dict | None:
    k = db.satir("SELECT * FROM kullanici WHERE id=?", kid)
    return disari(k) if k else None


def token_kullanici(token: str) -> dict | None:
    r = db.satir("SELECT kullanici_id FROM oturum WHERE token=?", token)
    return kullanici_getir(r["kullanici_id"]) if r else None


def guncelle(kid: int, ad: str | None = None, universite: str | None = None, rol: str | None = None,
             kod: str = "", bolum: str | None = None, sinif: str | None = None) -> dict:
    """Ad/bölüm/sınıf serbestçe değişir. Üniversite/alan değişimi doğrulama kurallarına tabidir."""
    _kontrol(ad=ad, universite=universite, rol=rol)
    k = db.satir("SELECT * FROM kullanici WHERE id=?", kid)
    dogrulamalar = json.loads(k["dogrulamalar"] or "[]")
    hedef_uni, hedef_rol = universite or k["universite"], rol or k["rol"]
    hedef = kimlik(hedef_uni, hedef_rol)

    if hedef != kimlik(k["universite"], k["rol"]) and hedef not in dogrulamalar:
        if hedef_rol == "ogrenci" and k["rol"] == "ogrenci":
            pass                       # öğrenci başka üniversitede öğrenci olabilir (yetki kazanmaz)
        else:
            if _yol_bul(k["eposta"], hedef_uni, hedef_rol, kod) == "kod":
                _kodu_kullan(kod, hedef_uni, hedef_rol, kid)
        dogrulamalar.append(hedef)

    db.calistir("UPDATE kullanici SET ad=?, universite=?, rol=?, dogrulamalar=?, bolum=?, sinif=? WHERE id=?",
                (ad or k["ad"]).strip(), hedef_uni, hedef_rol, json.dumps(dogrulamalar, ensure_ascii=False),
                (bolum if bolum is not None else k["bolum"] or "")[:80],
                (sinif if sinif is not None else k["sinif"] or "")[:20], kid)
    return kullanici_getir(kid)


def cikis(token: str):
    db.calistir("DELETE FROM oturum WHERE token=?", token)
