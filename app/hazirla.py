"""
Demodan önce bilgi tabanını hazırlar. Proje klasöründe çalıştır:

    .venv\\Scripts\\python -m app.hazirla                      (config'teki listeyi yükler)
    .venv\\Scripts\\python -m app.hazirla "Ege Üniversitesi"   (sadece verilen okul(lar))

Önceden yüklenecek okulları değiştirmek için config.py → ONCEDEN_YUKLENECEK.
"""
import sys

from . import config, osm, vektor, yukleyici


def main():
    if not vektor.universite_var_mi(config.ORTAK):
        print("Ortak (YÖK) yönetmelikler yükleniyor...")
        print("  ", yukleyici.ortak_yukle(), "parça")
    for uni in sys.argv[1:] or config.ONCEDEN_YUKLENECEK:
        print(f"{uni} yükleniyor...")
        try:
            print("  ", yukleyici.universite_yukle(uni))
        except Exception as e:
            print("   HATA:", e)
        print(f"{uni} kampüs haritası (OpenStreetMap) öğreniliyor... (1-2 dk sürebilir)")
        try:
            print("  ", osm.kampusu_ogren(uni))
        except Exception as e:
            print("   HATA:", e)
    print("Hazır üniversiteler:", vektor.yuklu_universiteler())


if __name__ == "__main__":
    main()
