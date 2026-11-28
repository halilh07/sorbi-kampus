"""
Küçük SQLite veritabanı (tek dosya: sorbi.sqlite3). Tablolar:

- kullanici:        Hesaplar (ad, e-posta, şifre özeti, AKTİF üniversite + rol,
                    dogrulamalar = geçebildiği doğrulanmış "üniversite|rol" kimlikleri)
- oturum:           Giriş yapmış kullanıcıların oturum anahtarları (token)
- dogrulama_kodu:   Personelin ürettiği tek kullanımlık kodlar (bir kimliğe geçiş izni)
- bekleyen:         Asistanın cevaplayamadığı sorular (personel paneli)
- kampus_bilgi:     Personelin girdiği / onayladığı kampüs bilgileri (kafe, etkinlik...)
- web_kaynak:       Sorbi'nin okuyup öğrendiği resmi web sayfaları
- oneri:            Öğrenci/akademisyenlerin önerdiği bilgiler (personel onaylar)
- ders:             Öğrencinin kişisel devamsızlık takibi
- akademisyen_durum: Akademisyenin kapı durumu ve ofis saatleri
- soru_log:         İstatistik için sorulan sorular
- onbellek:         Başarılı cevapların kopyası (internetsiz demo modu)
"""
import json
import sqlite3
from datetime import datetime

from . import config


def baglan():
    con = sqlite3.connect(config.SQLITE_YOLU)
    con.row_factory = sqlite3.Row
    return con


_baglan = baglan


def _kolon_ekle(con, tablo, kolon, tanim):
    """Eski veritabanına yeni kolon ekler (varsa dokunmaz)."""
    kolonlar = {r["name"] for r in con.execute(f"PRAGMA table_info({tablo})")}
    if kolon not in kolonlar:
        con.execute(f"ALTER TABLE {tablo} ADD COLUMN {kolon} {tanim}")


def kur():
    with baglan() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS kullanici (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad TEXT, eposta TEXT UNIQUE, sifre TEXT,
            universite TEXT, rol TEXT, tarih TEXT)""")
        _kolon_ekle(con, "kullanici", "dogrulamalar", "TEXT")
        _kolon_ekle(con, "kullanici", "eposta_dogrulandi", "INTEGER DEFAULT 1")   # eski hesaplar doğrulanmış sayılır
        _kolon_ekle(con, "kullanici", "bolum", "TEXT DEFAULT ''")
        _kolon_ekle(con, "kullanici", "sinif", "TEXT DEFAULT ''")
        _kolon_ekle(con, "kullanici", "sohbet_no", "INTEGER DEFAULT 1")
        con.execute("""CREATE TABLE IF NOT EXISTS eposta_kodu (
            eposta TEXT, amac TEXT, kod_ozet TEXT, son_kullanma TEXT, deneme INTEGER, olusturma TEXT,
            PRIMARY KEY (eposta, amac))""")
        con.execute("""CREATE TABLE IF NOT EXISTS sohbet_mesaj (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kullanici_id INTEGER, sohbet_no INTEGER, kimlik TEXT,
            rol TEXT, metin TEXT, ek_json TEXT, tarih TEXT)""")
        con.execute("""CREATE TABLE IF NOT EXISTS universite_veri (
            universite TEXT, adim TEXT, durum TEXT, ayrinti TEXT, tarih TEXT,
            PRIMARY KEY (universite, adim))""")
        con.execute("""CREATE TABLE IF NOT EXISTS universite_konum (
            universite TEXT PRIMARY KEY, kampus TEXT, lat REAL, lon REAL, web TEXT)""")
        # Eski hesaplar: o anki kimlikleri doğrulanmış sayılır
        con.execute("UPDATE kullanici SET dogrulamalar = json_array(universite || '|' || rol) WHERE dogrulamalar IS NULL")
        con.execute("""CREATE TABLE IF NOT EXISTS oturum (
            token TEXT PRIMARY KEY, kullanici_id INTEGER, tarih TEXT)""")
        con.execute("""CREATE TABLE IF NOT EXISTS dogrulama_kodu (
            kod TEXT PRIMARY KEY, universite TEXT, rol TEXT,
            olusturan_id INTEGER, olusturma TEXT, son_kullanma TEXT,
            kullanan_id INTEGER, kullanma TEXT)""")
        con.execute("""CREATE TABLE IF NOT EXISTS bekleyen (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            universite TEXT, soru TEXT, tarih TEXT,
            durum TEXT DEFAULT 'bekliyor',      -- bekliyor | cevaplandi
            cevap TEXT)""")
        con.execute("""CREATE TABLE IF NOT EXISTS kampus_bilgi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            universite TEXT, kategori TEXT, baslik TEXT, icerik TEXT,
            tarih TEXT, ekleyen TEXT, eklenme TEXT,
            vektor_idler TEXT)""")
        _kolon_ekle(con, "kampus_bilgi", "kaynak_url", "TEXT DEFAULT ''")
        con.execute("""CREATE TABLE IF NOT EXISTS web_kaynak (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            universite TEXT, url TEXT, baslik TEXT, tur TEXT,
            bilgi_sayisi INTEGER DEFAULT 0, durum TEXT, son_guncelleme TEXT,
            vektor_idler TEXT, ekleyen TEXT)""")
        con.execute("""CREATE TABLE IF NOT EXISTS oneri (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            universite TEXT, kullanici_id INTEGER, oneren TEXT, oneren_rol TEXT,
            kategori TEXT, baslik TEXT, icerik TEXT, tarih TEXT,
            durum TEXT DEFAULT 'bekliyor')      -- bekliyor | onaylandi | reddedildi""")
        con.execute("""CREATE TABLE IF NOT EXISTS ders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kullanici_id INTEGER, ad TEXT, haftalik_saat INTEGER, hafta INTEGER,
            sinir_yuzde INTEGER, devamsiz_saat INTEGER DEFAULT 0)""")
        con.execute("""CREATE TABLE IF NOT EXISTS akademisyen_durum (
            kullanici_id INTEGER PRIMARY KEY, universite TEXT,
            unvan TEXT, bolum TEXT, ofis TEXT, durum TEXT, aciklama TEXT,
            ofis_saatleri TEXT, guncelleme TEXT)""")
        con.execute("""CREATE TABLE IF NOT EXISTS soru_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            universite TEXT, rol TEXT, soru TEXT, bulundu INTEGER,
            kaynaklar TEXT, tarih TEXT)""")
        con.execute("""CREATE TABLE IF NOT EXISTS onbellek (
            universite TEXT, soru TEXT, cevap_json TEXT, tarih TEXT,
            PRIMARY KEY (universite, soru))""")


def simdi():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def satirlar(sql: str, *args) -> list[dict]:
    with baglan() as con:
        return [dict(r) for r in con.execute(sql, args)]


def satir(sql: str, *args) -> dict | None:
    with baglan() as con:
        r = con.execute(sql, args).fetchone()
        return dict(r) if r else None


def calistir(sql: str, *args) -> int:
    """INSERT/UPDATE/DELETE çalıştırır; INSERT'te yeni id'yi, diğerlerinde etkilenen satır sayısını döndürür."""
    with baglan() as con:
        cur = con.execute(sql, args)
        return cur.lastrowid if sql.lstrip().upper().startswith("INSERT") else cur.rowcount


# --- Bekleyen sorular (personel paneli) ------------------------------------------
def bekleyen_ekle(universite: str, soru: str) -> int:
    var = satir("SELECT id FROM bekleyen WHERE universite=? AND soru=? AND durum='bekliyor'", universite, soru)
    if var:
        return var["id"]
    return calistir("INSERT INTO bekleyen (universite, soru, tarih) VALUES (?,?,?)", universite, soru, simdi())


def bekleyenler(universite: str) -> list[dict]:
    return satirlar("SELECT * FROM bekleyen WHERE universite=? ORDER BY durum='cevaplandi', id DESC", universite)


def bekleyen_getir(id_: int) -> dict | None:
    return satir("SELECT * FROM bekleyen WHERE id=?", id_)


def bekleyen_cevapla(id_: int, cevap: str):
    calistir("UPDATE bekleyen SET durum='cevaplandi', cevap=? WHERE id=?", cevap, id_)


# --- Kampüs bilgileri ------------------------------------------------------------------
def kampus_bilgi_ekle(universite, kategori, baslik, icerik, tarih, ekleyen, vektor_idler, kaynak_url="") -> int:
    return calistir(
        "INSERT INTO kampus_bilgi (universite, kategori, baslik, icerik, tarih, ekleyen, eklenme, vektor_idler, kaynak_url)"
        " VALUES (?,?,?,?,?,?,?,?,?)",
        universite, kategori, baslik, icerik, tarih, ekleyen, simdi(), json.dumps(vektor_idler), kaynak_url)


def kampus_bilgileri(universite: str) -> list[dict]:
    return satirlar("SELECT * FROM kampus_bilgi WHERE universite=? ORDER BY id DESC", universite)


def kampus_bilgi_sil(id_: int, universite: str) -> list[str]:
    """Kaydı siler ve vektör DB'den de silinmesi gereken parça id'lerini döndürür."""
    r = satir("SELECT vektor_idler FROM kampus_bilgi WHERE id=? AND universite=?", id_, universite)
    if not r:
        return []
    calistir("DELETE FROM kampus_bilgi WHERE id=?", id_)
    return json.loads(r["vektor_idler"] or "[]")


# --- İstatistik --------------------------------------------------------------------------
def soru_kaydet(universite: str, rol: str, soru: str, bulundu: bool, kaynaklar: list[str]):
    calistir("INSERT INTO soru_log (universite, rol, soru, bulundu, kaynaklar, tarih) VALUES (?,?,?,?,?,?)",
             universite, rol, soru, int(bulundu), json.dumps(kaynaklar, ensure_ascii=False), simdi())


# --- Cevap önbelleği (demo modu) -------------------------------------------------------
def onbellege_yaz(universite: str, soru: str, cevap: dict):
    calistir("INSERT OR REPLACE INTO onbellek VALUES (?,?,?,?)",
             universite, soru.strip().lower(), json.dumps(cevap, ensure_ascii=False), simdi())


def onbellek(universite: str) -> dict[str, dict]:
    return {r["soru"]: json.loads(r["cevap_json"])
            for r in satirlar("SELECT soru, cevap_json FROM onbellek WHERE universite=?", universite)}
