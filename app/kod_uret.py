"""
Sistem yöneticisi için: bir üniversitenin İLK personelini (veya akademisyenini) sisteme almak
üzere tek kullanımlık doğrulama kodu üretir. Sonraki kodları o personel panelden kendisi üretir.

    .venv\\Scripts\\python -m app.kod_uret "Pamukkale Üniversitesi" personel
    .venv\\Scripts\\python -m app.kod_uret "Ege Üniversitesi" akademisyen

Kod 7 gün geçerlidir ve tek kullanımlıktır.
"""
import sys

from . import config, db, hesap


def main():
    if len(sys.argv) != 3 or sys.argv[2] not in config.ROLLER:
        print(__doc__)
        sys.exit(1)
    db.kur()
    k = hesap.kod_uret(sys.argv[1], sys.argv[2], None)
    print(f"{k['universite']} · {k['rol_ad']} için kod: {k['kod']}  (son kullanma: {k['son_kullanma']})")


if __name__ == "__main__":
    main()
