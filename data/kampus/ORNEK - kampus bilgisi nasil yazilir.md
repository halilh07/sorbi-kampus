# Kampüs bilgi dosyası ŞABLONU

Bu dosya sadece örnek, yüklenmez. Bir üniversitenin kampüs bilgilerini eklemek için
bu klasöre üniversitenin listede geçen tam adıyla bir dosya aç, örneğin:
    data/kampus/Pamukkale Üniversitesi.md

Her "## " başlığı ayrı bir bilgi parçası olur. Bilgileri GERÇEK ve DOĞRU yaz;
Sorbi bu dosyada ne yazıyorsa onu söyler. Dosyayı ekledikten sonra o üniversiteyi
yeniden yüklemek için: chroma_db klasörünü sil ve `python -m app.hazirla` çalıştır.

## Öğrenci İşleri
Konum: (bina, kat). Çalışma saatleri: (gün ve saatler). Telefon / e-posta: (...)

## Merkez Kütüphane
Konum: (...). Çalışma saatleri: (...). Sınav döneminde: (...)

## Yemekhane
Konum: (...). Öğle yemeği saatleri: (...). Ödeme: (...)
