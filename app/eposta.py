"""
E-posta gönderimi (doğrulama kodu, şifre sıfırlama). ÜCRETSİZ: Gmail'in SMTP sunucusu kullanılır.

KURULUM (bir kez, 3 dakika) — .env dosyasına şunları yaz:
    SMTP_SUNUCU=smtp.gmail.com
    SMTP_PORT=465
    SMTP_KULLANICI=senin.adresin@gmail.com
    SMTP_SIFRE=xxxx xxxx xxxx xxxx        ← Gmail "Uygulama şifresi" (normal şifren DEĞİL)
    SMTP_GONDEREN=Sorbi Kampüs <senin.adresin@gmail.com>

Uygulama şifresi: Google Hesabı → Güvenlik → 2 Adımlı Doğrulama'yı aç → "Uygulama şifreleri"
→ ad olarak "Sorbi" yaz → çıkan 16 haneli şifreyi SMTP_SIFRE'ye yapıştır. Gmail günde ~500 e-posta
gönderir, ücret yoktur. (Outlook/Yandex gibi başka bir SMTP de aynı ayarlarla çalışır.)

SMTP ayarlı DEĞİLSE "geliştirici modu" devreye girer: e-posta gönderilmez, kod sunucu
penceresine yazılır ve uygulamada uyarıyla gösterilir (sadece yerel demo için).
"""
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr

from . import config


def ayarli_mi() -> bool:
    return bool(config.SMTP_SUNUCU and config.SMTP_KULLANICI and config.SMTP_SIFRE)


def _html(baslik: str, kod: str, aciklama: str) -> str:
    return f"""<div style="font-family:Arial,sans-serif;background:#020617;padding:32px;color:#e2e8f0">
  <div style="max-width:420px;margin:auto;background:#0f172a;border:1px solid #1e293b;border-radius:20px;padding:28px">
    <div style="font-size:26px;font-weight:900">Sor bi'<span style="color:#d946ef">.</span></div>
    <div style="color:#94a3b8;font-size:13px;margin-bottom:20px">Sorbi Kampüs</div>
    <div style="font-size:17px;font-weight:bold;margin-bottom:8px">{baslik}</div>
    <div style="color:#cbd5e1;font-size:14px;margin-bottom:18px">{aciklama}</div>
    <div style="font-size:34px;letter-spacing:10px;font-weight:900;text-align:center;
                background:linear-gradient(135deg,#8b5cf6,#d946ef);border-radius:14px;padding:16px;color:#fff">{kod}</div>
    <div style="color:#64748b;font-size:12px;margin-top:18px">Kod 10 dakika geçerlidir. Bu isteği sen yapmadıysan bu e-postayı yok sayabilirsin.</div>
  </div></div>"""


def kod_gonder(alici: str, kod: str, amac: str) -> dict:
    """amac: 'dogrulama' | 'sifre'. Dönen: {'gonderildi': bool, 'gelistirici_kodu': kod veya None}"""
    if amac == "sifre":
        konu, baslik, aciklama = ("Sorbi şifre sıfırlama kodun", "Şifre sıfırlama",
                                  "Şifreni sıfırlamak için uygulamaya bu kodu yaz:")
    else:
        konu, baslik, aciklama = ("Sorbi e-posta doğrulama kodun", "E-postanı doğrula",
                                  "Sorbi Kampüs hesabını etkinleştirmek için uygulamaya bu kodu yaz:")
    if not ayarli_mi():
        print(f"[E-POSTA · GELİŞTİRİCİ MODU] {alici} için {amac} kodu: {kod}", flush=True)
        return {"gonderildi": False, "gelistirici_kodu": kod}

    mesaj = EmailMessage()
    mesaj["Subject"] = konu
    mesaj["From"] = config.SMTP_GONDEREN or formataddr(("Sorbi Kampüs", config.SMTP_KULLANICI))
    mesaj["To"] = alici
    mesaj.set_content(f"{aciklama} {kod}\n\nKod 10 dakika geçerlidir.")
    mesaj.add_alternative(_html(baslik, kod, aciklama), subtype="html")
    baglam = ssl.create_default_context()
    if config.SMTP_PORT == 465:
        with smtplib.SMTP_SSL(config.SMTP_SUNUCU, 465, context=baglam, timeout=20) as s:
            s.login(config.SMTP_KULLANICI, config.SMTP_SIFRE)
            s.send_message(mesaj)
    else:
        with smtplib.SMTP(config.SMTP_SUNUCU, config.SMTP_PORT, timeout=20) as s:
            if config.SMTP_TLS:
                s.starttls(context=baglam)
            if config.SMTP_KULLANICI and config.SMTP_SIFRE:
                s.login(config.SMTP_KULLANICI, config.SMTP_SIFRE)
            s.send_message(mesaj)
    return {"gonderildi": True, "gelistirici_kodu": None}
