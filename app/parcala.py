"""
Metni vektör veritabanına girecek küçük parçalara böler.

- Yönetmelikler MADDE MADDE bölünür; böylece her cevap "Madde 23" gibi
  kesin bir kaynak gösterebilir.
- Kampüs bilgi dosyaları (.md) her "## Başlık" bir parça olacak şekilde bölünür.

Parça boyutunu değiştirmek istersen MAKS_KARAKTER değerini düzenle.
"""
import re

MAKS_KARAKTER = 3000   # çok uzun maddeler bu uzunlukta alt parçalara bölünür

# "MADDE 12-", "MADDE 12 –", "GEÇİCİ MADDE 1-" gibi başlangıçları yakalar
MADDE_RE = re.compile(r"^\s*((?:GEÇİCİ\s+|EK\s+)?MADDE\s+\d+)\s*[-–—]?", re.MULTILINE)


def _tek_satir(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def yonetmeligi_parcala(metin: str) -> list[dict]:
    """Dönen her öğe: {"madde": "MADDE 12", "baslik": "Devam zorunluluğu", "metin": "..."}"""
    eslesmeler = list(MADDE_RE.finditer(metin))
    parcalar = []
    for i, m in enumerate(eslesmeler):
        bas = m.start()
        son = eslesmeler[i + 1].start() if i + 1 < len(eslesmeler) else len(metin)
        govde = metin[bas:son]
        # Maddenin üstündeki satır genelde konu başlığıdır ("Devam zorunluluğu")
        onceki = metin[:bas].rstrip().split("\n")[-1].strip() if bas > 0 else ""
        baslik = onceki if 0 < len(onceki) < 90 and not onceki.endswith(".") else ""
        madde = (_tek_satir(m.group(1)).replace("GEÇİCİ", "Geçici")
                 .replace("MADDE", "Madde").replace("EK ", "Ek "))
        govde = _tek_satir(govde)
        # Bir sonraki maddenin başlığı bu maddenin sonuna yapışmasın
        if i + 1 < len(eslesmeler):
            sonraki_baslik = metin[:eslesmeler[i + 1].start()].rstrip().split("\n")[-1].strip()
            if sonraki_baslik and govde.endswith(sonraki_baslik) and len(sonraki_baslik) < 90:
                govde = govde[: -len(sonraki_baslik)].rstrip()
        for j in range(0, len(govde), MAKS_KARAKTER):
            parcalar.append({"madde": madde, "baslik": baslik, "metin": govde[j:j + MAKS_KARAKTER]})
    return parcalar


def markdown_parcala(metin: str) -> list[dict]:
    """Kampüs bilgi dosyasını '## ' başlıklarına göre böler."""
    parcalar = []
    for blok in re.split(r"^##\s+", metin, flags=re.MULTILINE):
        blok = blok.strip()
        if not blok or blok.startswith("#"):
            continue
        baslik, _, govde = blok.partition("\n")
        parcalar.append({"madde": baslik.strip(), "baslik": baslik.strip(),
                         "metin": _tek_satir(baslik + ": " + govde)})
    return parcalar
