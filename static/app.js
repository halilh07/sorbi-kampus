/*
  Sorbi Kampüs - UYGULAMA MANTIĞI

  Nereyi değiştirirsem ne olur?
  - KATEGORILER: Ana sayfadaki renkli butonlar (her alanın kendi listesi).
      soru: basınca sohbete otomatik gönderilen soru
      git:  basınca açılan ekran (ör. "araclar:agno" = Araçlarım ekranı, Ortalama sekmesi)
  - ORNEK_SORULAR: Boş sohbette görünen hazır soru önerileri.
  - MENU: Menü sekmeleri (telefonda altta, bilgisayarda solda).
  - HARF_NOTLARI: Ortalama hesaplayıcının katsayıları (yaygın 4'lük sistem).
  - api(): Sunucuyla konuşan tek fonksiyon (giriş anahtarını her isteğe ekler).

  Güvenlik notu: Ekranları gizlemek sadece görünüm içindir. Asıl yetki kontrolü sunucuda
  (app/main.py → rol_gerekli) yapılır; alan değiştirerek başkasının verisine erişilemez.
*/

// ======================================================================== Ayarlanabilir içerik
const S = {   // ortak sorular
  etkinlik: "Kampüste yakın zamanda hangi etkinlikler ve faaliyetler var, ne zaman yapılacak?",
  kafe: "Kampüsteki kafeler, kantinler ve yemekhaneler neler, hangi saatlerde açık?",
  kutuphane: "Kütüphane nerede, hangi saatlerde açık? Gece çalışabileceğim salon var mı?",
  spor: "Kampüsteki spor tesisleri hangi saatlerde açık?",
  cevre: "Kampüse en yakın hastane, eczane ve market nerede, ne kadar uzakta?",
  ulasim: "Kampüse nasıl ulaşırım? En yakın otogar, tren istasyonu ve havalimanı nerede?",
  yurt: "Kampüse yakın öğrenci yurtları hangileri, ne kadar uzaktalar?",
  burs: "Hangi burs ve destek imkanları var? Kısmi zamanlı çalışabilir miyim?",
};
const KATEGORILER = {
  ogrenci: [
    { ikon: "🎉", ad: "Etkinlikler", alt: "Yakında neler var?", renk: "from-pink-500 to-rose-600", soru: S.etkinlik },
    { ikon: "☕", ad: "Kafe & Yemek", alt: "Mekanlar ve saatler", renk: "from-amber-500 to-orange-600", soru: S.kafe },
    { ikon: "🏥", ad: "Kampüs Çevresi", alt: "Hastane, eczane, market", renk: "from-red-500 to-rose-700", soru: S.cevre },
    { ikon: "🚌", ad: "Ulaşım", alt: "Otogar, havalimanı", renk: "from-orange-500 to-amber-700", soru: S.ulasim },
    { ikon: "🧑‍🏫", ad: "Hocam Nerede?", alt: "Kapı durumu, ofis saati", renk: "from-teal-500 to-cyan-700", git: "hocalar" },
    { ikon: "📒", ad: "Devamsızlık Takibim", alt: "Kaç hakkım kaldı?", renk: "from-rose-500 to-red-700", git: "araclar:devam" },
    { ikon: "🧮", ad: "Ortalama Hesapla", alt: "AGNO hesaplayıcı", renk: "from-lime-600 to-green-700", git: "araclar:agno" },
    { ikon: "📝", ad: "Sınav & Bütünleme", alt: "Kimler girebilir?", renk: "from-violet-500 to-purple-700", soru: "Bütünleme sınavına kimler girebilir, şartları nelerdir?" },
    { ikon: "⏰", ad: "Devamsızlık Kuralı", alt: "Sınır ne, aşarsam?", renk: "from-sky-500 to-blue-700", soru: "Devamsızlık sınırı nedir, aşarsam ne olur?" },
    { ikon: "📚", ad: "Kütüphane", alt: "Yer ve saatler", renk: "from-indigo-500 to-blue-800", soru: S.kutuphane },
    { ikon: "🏠", ad: "Yurtlar", alt: "Kampüse yakın yurtlar", renk: "from-fuchsia-600 to-purple-800", soru: S.yurt },
    { ikon: "💰", ad: "Burs & Destek", alt: "Burs, kısmi zamanlı iş", renk: "from-emerald-500 to-teal-700", soru: S.burs },
    { ikon: "⏸️", ad: "Kayıt Dondurma", alt: "İzinli sayılma", renk: "from-slate-500 to-slate-700", soru: "Kaydımı nasıl dondurabilirim, hangi durumlarda izin alabilirim?" },
    { ikon: "🔀", ad: "Çift Anadal & Geçiş", alt: "Şartlar", renk: "from-pink-600 to-fuchsia-700", soru: "Çift anadal veya yatay geçiş için hangi şartları sağlamam gerekiyor?" },
    { ikon: "🎓", ad: "Mezuniyet", alt: "Ne gerekiyor?", renk: "from-green-500 to-emerald-700", soru: "Mezun olabilmek için hangi şartları sağlamam gerekiyor?" },
    { ikon: "🏊", ad: "Spor Tesisleri", alt: "Saatler", renk: "from-cyan-500 to-sky-700", soru: S.spor },
  ],
  akademisyen: [
    { ikon: "🚪", ad: "Kapı Durumum", alt: "Odada / derste...", renk: "from-teal-500 to-cyan-700", git: "durum" },
    { ikon: "🧑‍🏫", ad: "Meslektaşlarım", alt: "Kim nerede?", renk: "from-indigo-500 to-blue-800", git: "hocalar" },
    { ikon: "🗓️", ad: "Sınav Kuralları", alt: "Ara sınav, final", renk: "from-violet-500 to-purple-700", soru: "Ara sınav, final ve bütünleme sınavları nasıl ve ne zaman yapılır?" },
    { ikon: "✍️", ad: "Not İlanı & İtiraz", alt: "Süreler", renk: "from-emerald-500 to-teal-700", soru: "Sınav notları ne zamana kadar ilan edilmeli, öğrencinin not itirazı nasıl işliyor?" },
    { ikon: "🩺", ad: "Mazeret Sınavı", alt: "Kimlere verilir?", renk: "from-sky-500 to-blue-700", soru: "Hangi durumlarda öğrenciye mazeret sınavı hakkı verilir?" },
    { ikon: "⏰", ad: "Devam Takibi", alt: "Devamsızlık kuralları", renk: "from-red-500 to-rose-700", soru: "Öğrencilerin devam zorunluluğu nedir, devamsızlık nasıl değerlendirilir?" },
    { ikon: "🧪", ad: "Lisansüstü & Tez", alt: "Süreler, jüri, savunma", renk: "from-fuchsia-500 to-pink-700", soru: "Lisansüstü programlarda tez savunması, jüri ve azami süre kuralları nelerdir?" },
    { ikon: "📋", ad: "Arş. Gör. Alımı", alt: "ALES, sınav şartları", renk: "from-orange-500 to-amber-700", soru: "Araştırma görevlisi ve öğretim görevlisi alımında sınav ve başvuru şartları nelerdir?" },
    { ikon: "🧭", ad: "Danışmanlık", alt: "Görevler", renk: "from-cyan-500 to-sky-700", soru: "Akademik danışmanın görevleri nelerdir?" },
    { ikon: "🎓", ad: "Tek Ders & Mezuniyet", alt: "Şartlar", renk: "from-lime-600 to-green-700", soru: "Tek ders sınavına kimler girebilir, mezuniyet şartları nelerdir?" },
    { ikon: "🎉", ad: "Etkinlikler", alt: "Yakında neler var?", renk: "from-pink-500 to-rose-600", soru: S.etkinlik },
    { ikon: "☕", ad: "Kafe & Yemek", alt: "Mekanlar ve saatler", renk: "from-amber-500 to-orange-600", soru: S.kafe },
  ],
  personel: [
    { ikon: "📨", ad: "Bekleyen Sorular", alt: "Cevapla, Sorbi öğrensin", renk: "from-amber-500 to-orange-600", git: "panel:sorular", rozet: "bekleyen_soru" },
    { ikon: "🔑", ad: "Doğrulama Kodu", alt: "Personel/akademisyen ekle", renk: "from-violet-500 to-purple-700", git: "panel:kodlar" },
    { ikon: "📊", ad: "İstatistikler", alt: "Ne soruluyor?", renk: "from-sky-500 to-blue-700", git: "panel:istatistik" },
    { ikon: "🌐", ad: "Veri Kaynakları", alt: "Resmi sayfa, harita", renk: "from-teal-500 to-cyan-700", git: "panel:kaynaklar" },
    { ikon: "📌", ad: "Kampüs Bilgisi", alt: "Kafe, etkinlik ekle", renk: "from-pink-500 to-rose-600", git: "panel:bilgi" },
    { ikon: "🧾", ad: "Kayıt İşlemleri", alt: "Kayıt & yenileme", renk: "from-indigo-500 to-blue-800", soru: "Öğrenci kayıt ve kayıt yenileme işlemleri nasıl yapılır?" },
    { ikon: "🔀", ad: "Yatay Geçiş", alt: "Başvuru şartları", renk: "from-fuchsia-500 to-pink-700", soru: "Yatay geçiş başvuruları hangi şartlarla kabul edilir?" },
    { ikon: "📄", ad: "Diploma & Belgeler", alt: "Transkript, diploma", renk: "from-emerald-500 to-teal-700", soru: "Diploma, geçici mezuniyet belgesi ve not dökümü nasıl verilir?" },
    { ikon: "🚪", ad: "Kayıt Silme", alt: "Hangi durumlarda?", renk: "from-red-500 to-rose-700", soru: "Hangi durumlarda öğrencinin kaydı silinir?" },
    { ikon: "🩺", ad: "Rapor & İzin", alt: "Hastalık, refakat izni", renk: "from-cyan-500 to-sky-700", soru: "Memurlar için hastalık raporu ve refakat izni kuralları nelerdir?" },
    { ikon: "🎭", ad: "SKS Hizmetleri", alt: "Burs, yemek, kültür", renk: "from-lime-600 to-green-700", soru: "Sağlık, Kültür ve Spor Daire Başkanlığı öğrencilere hangi hizmetleri vermek zorunda? Burs ve yemek yardımı nasıl düzenlenir?" },
    { ikon: "☕", ad: "Kafe & Yemek", alt: "Mekanlar ve saatler", renk: "from-orange-500 to-amber-700", soru: S.kafe },
  ],
};
const ORNEK_SORULAR = {
  ogrenci: ["Kampüse en yakın hastane nerede?", "Bütünlemeye kimler girebilir?", "Kütüphane gece açık mı?", "Erasmus'a nasıl başvurulur?"],
  akademisyen: ["Not itirazı kaç gün içinde yapılır?", "Tez savunma jürisi nasıl oluşur?", "Kampüse en yakın eczane nerede?"],
  personel: ["Kayıt dondurma için hangi belgeler gerekir?", "Refakat izni kaç gün?", "Yatay geçiş başvuru şartları neler?"],
};
// [ekran, ikon, ad, telefondaki kısa ad]
const MENU = {
  ogrenci: [["ana", "🏠", "Ana Sayfa", "Ana Sayfa"], ["sohbet", "💬", "Sohbet", "Sohbet"], ["araclar", "🧰", "Araçlarım", "Araçlar"],
            ["hocalar", "🧑‍🏫", "Hocam Nerede?", "Hocalar"], ["ayarlar", "⚙️", "Ayarlar", "Ayarlar"]],
  akademisyen: [["ana", "🏠", "Ana Sayfa", "Ana Sayfa"], ["sohbet", "💬", "Sohbet", "Sohbet"], ["durum", "🚪", "Kapı Durumum", "Durumum"],
                ["hocalar", "🧑‍🏫", "Meslektaşlar", "Hocalar"], ["ayarlar", "⚙️", "Ayarlar", "Ayarlar"]],
  personel: [["ana", "🏠", "Ana Sayfa", "Ana Sayfa"], ["sohbet", "💬", "Sohbet", "Sohbet"], ["panel", "🛠️", "Personel Paneli", "Panel"],
             ["ayarlar", "⚙️", "Ayarlar", "Ayarlar"]],
};
const EKRAN_ROL = { araclar: ["ogrenci"], durum: ["akademisyen"], panel: ["personel"] };
const ROL_IKON = { ogrenci: "🎓", akademisyen: "👨‍🏫", personel: "🏢" };
const HARF_NOTLARI = { AA: 4.0, BA: 3.5, BB: 3.0, CB: 2.5, CC: 2.0, DC: 1.5, DD: 1.0, FD: 0.5, FF: 0.0 };
const PANEL_SEKMELER = [["sorular", "📨 Sorular"], ["bilgi", "📌 Kampüs Bilgisi"], ["kaynaklar", "🌐 Veri Kaynakları"],
                        ["kodlar", "🔑 Kodlar"], ["istatistik", "📊 İstatistik"]];

// ======================================================================== Durum ve yardımcılar
const $ = (id) => document.getElementById(id);
let token = localStorage.getItem("sorbi_token");
let ben = null;
let META = { tumu: [], yuklu: [], roller: {}, kampus_kategorileri: [], akademisyen_durumlari: {}, web_kaynak_turleri: {} };
let hazirlaniyor = false, gonderiliyor = false;
let aktifEkran = "giris", panelSekme = "sorular", aracSekme = "devam";
let hocaListesi = [];
let benimEpostaTuru = null;   // kendi e-postam hangi üniversitenin kurum e-postası?

const kacis = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const ilkAd = () => (ben?.ad || "").split(" ")[0];
const masaustu = () => window.matchMedia("(min-width: 768px)").matches;

function md(metin) {
  const satirlar = kacis(metin).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
    .replace(/(^|[^*])\*(?!\s)([^*\n]+?)\*(?!\*)/g, "$1<i>$2</i>")      // *italik*
    .split("\n");
  let html = "", liste = null;
  const kapat = () => { if (liste) { html += `</${liste}>`; liste = null; } };
  for (const s of satirlar) {
    const madde = s.match(/^\s*[-*•]\s+(.*)/), sira = s.match(/^\s*\d+[.)]\s+(.*)/);
    if (madde || sira) {
      const tur = madde ? "ul" : "ol";
      if (liste !== tur) { kapat(); html += `<${tur}>`; liste = tur; }
      html += `<li>${(madde || sira)[1]}</li>`;
      continue;
    }
    kapat();
    if (s.trim()) html += `<p>${s}</p>`;
  }
  kapat();
  return html;
}

function neZaman(tarih) {
  if (!tarih) return "";
  const fark = (Date.now() - new Date(tarih.replace(" ", "T")).getTime()) / 60000;
  if (fark < 1) return "az önce";
  if (fark < 60) return `${Math.round(fark)} dk önce`;
  if (fark < 1440) return `${Math.round(fark / 60)} saat önce`;
  return `${Math.round(fark / 1440)} gün önce`;
}

async function api(yol, { method = "GET", body } = {}) {
  const r = await fetch(yol, {
    method,
    headers: { "Content-Type": "application/json", ...(token ? { Authorization: "Bearer " + token } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  const j = await r.json().catch(() => ({}));
  if (r.status === 401 && token && yol !== "/api/giris") { oturumuKapat(); throw new Error(j.detail || "Oturum kapandı"); }
  if (r.status === 403 && j.detail === "E-posta adresini doğrulamalısın.") { ekran("dogrula"); throw new Error(j.detail); }
  if (!r.ok) {
    const d = j.detail;
    throw new Error(Array.isArray(d) ? "Alanları kontrol et (boş ya da çok uzun alan var)." : d || "Bir hata oluştu");
  }
  return j;
}

function bildir(mesaj, tur = "ok") {
  const renk = { ok: "bg-emerald-500 text-slate-950", hata: "bg-rose-500 text-white", bilgi: "bg-violet-500 text-white" }[tur];
  const b = $("bildirim");
  b.className = `absolute top-4 left-4 right-4 md:left-auto md:w-96 z-50 rounded-2xl px-4 py-3 text-sm font-medium shadow-xl ${renk}`;
  b.textContent = mesaj;
  clearTimeout(bildir.t);
  bildir.t = setTimeout(() => b.classList.add("gizli"), 3500);
}

function onayla(mesaj, evet = "Evet") {
  return new Promise((coz) => {
    $("onay-mesaj").textContent = mesaj;
    $("onay-evet").textContent = evet;
    $("onay").classList.remove("gizli");
    const bitir = (sonuc) => { $("onay").classList.add("gizli"); coz(sonuc); };
    $("onay-evet").onclick = () => bitir(true);
    $("onay-hayir").onclick = () => bitir(false);
  });
}

function gelistiriciKodu(kutuId, kod) {
  const k = $(kutuId);
  if (!kod) { k.classList.add("gizli"); return; }
  k.innerHTML = `🛠️ <b>Geliştirici modu:</b> E-posta gönderimi henüz ayarlanmadığı için kod burada gösteriliyor: <b class="tracking-widest text-lg">${kacis(kod)}</b><br><span class="text-xs text-amber-300/70">Gerçek e-posta için .env dosyasındaki SMTP ayarlarını doldur (app/eposta.py'de anlatılıyor).</span>`;
  k.classList.remove("gizli");
}

// ======================================================================== Ekranlar arası geçiş
const EKRANLAR = ["giris", "dogrula", "ana", "sohbet", "araclar", "durum", "hocalar", "panel", "ayarlar"];
function ekran(hedef) {
  let [ad, alt] = hedef.split(":");
  if (EKRAN_ROL[ad] && !EKRAN_ROL[ad].includes(ben?.rol)) ad = "ana";
  aktifEkran = ad;
  EKRANLAR.forEach((v) => $("v-" + v).classList.toggle("gizli", v !== ad));
  const disarida = ["giris", "dogrula"].includes(ad);
  $("alt-menu").classList.toggle("gizli", disarida || ad === "sohbet");
  $("yan-menu").classList.toggle("gizli", disarida);
  document.querySelectorAll("[data-git].menu-btn, [data-git].yan-btn").forEach((b) => {
    const aktif = b.dataset.git === ad;
    if (b.classList.contains("menu-btn"))
      b.className = `menu-btn flex flex-col items-center gap-0.5 px-2 py-1 rounded-xl ${aktif ? "bg-slate-800 text-white" : "text-slate-400"}`;
    else
      b.className = `yan-btn flex items-center gap-3 px-3 py-2.5 rounded-xl text-left font-medium ${aktif ? "bg-slate-800 text-white" : "text-slate-400 hover:bg-slate-900 hover:text-slate-200"}`;
  });
  if (ad === "ana") anaYenile();
  if (ad === "sohbet") sohbetAc();
  if (ad === "araclar") { if (alt) aracSekme = alt; araclarCiz(); }
  if (ad === "durum") durumCiz();
  if (ad === "hocalar") hocalarYukle();
  if (ad === "panel") { if (alt) panelSekme = alt; panelCiz(); }
  if (ad === "ayarlar") ayarlarDoldur();
  if (ad === "dogrula") $("dogrula-eposta").textContent = ben?.eposta || "";
}

// ======================================================================== Alan (rol) seçici
function rolSeciciCiz(kutu, secili, degisince) {
  kutu.dataset.secili = secili || "";
  kutu.innerHTML = Object.entries(META.roller).map(([k, ad]) => `
    <button type="button" data-rol="${k}" class="rounded-2xl border px-1 py-3 text-center transition
      ${k === secili ? "border-transparent bg-gradient-to-br from-violet-500 to-fuchsia-500 font-bold shadow-lg shadow-fuchsia-900/30"
                     : "border-slate-700 bg-slate-900 text-slate-300 hover:border-violet-500"}">
      <div class="text-2xl">${ROL_IKON[k] || "👤"}</div><div class="text-xs mt-1">${kacis(ad)}</div>
    </button>`).join("");
  kutu.querySelectorAll("button").forEach((b) => (b.onclick = () => { rolSeciciCiz(kutu, b.dataset.rol, degisince); degisince?.(); }));
}
const rolKutusu = (form) => document.querySelector(`.rol-secici[data-form="${form}"]`);

// ======================================================================== Giriş / Kayıt / Şifre
function girisSekmesi(ad) {
  const aktif = "bg-gradient-to-r from-violet-500 to-fuchsia-500 text-white shadow", pasif = "text-slate-400";
  $("sekme-giris").className = `py-2.5 rounded-xl font-semibold ${ad === "giris" ? aktif : pasif}`;
  $("sekme-kayit").className = `py-2.5 rounded-xl font-semibold ${ad === "kayit" ? aktif : pasif}`;
  $("giris-sekmeler").classList.toggle("gizli", ad === "sifre");
  $("form-giris").classList.toggle("gizli", ad !== "giris");
  $("form-kayit").classList.toggle("gizli", ad !== "kayit");
  $("form-sifre").classList.toggle("gizli", ad !== "sifre");
  $("giris-hata").textContent = "";
  $("gelistirici-kutu-giris").classList.add("gizli");
}

async function girisYap(e) {
  e.preventDefault();
  try { oturumAc(await api("/api/giris", { method: "POST", body: Object.fromEntries(new FormData(e.target)) })); }
  catch (err) { $("giris-hata").textContent = err.message; }
}

let kayitEpostaTuru = null;
async function kayitEpostaKontrol() {
  const f = $("form-kayit"), e = f.eposta.value.trim();
  kayitEpostaTuru = null;
  $("eposta-ipucu").textContent = "";
  if (!e.includes("@")) return kayitRolIpucu();
  try {
    const o = await api(`/api/eposta/oneri?eposta=${encodeURIComponent(e)}`);
    if (o.universite) {
      if (!f.universite.value) f.universite.value = o.universite;
      kayitEpostaTuru = o.universite === f.universite.value ? o.tur : null;
      $("eposta-ipucu").className = "block text-xs mt-1 text-emerald-300";
      $("eposta-ipucu").textContent = `✓ ${o.universite} ${o.tur === "personel" ? "kurum" : "öğrenci"} e-postası algılandı`;
    }
  } catch {}
  kayitRolIpucu();
}

function kayitRolIpucu() {
  const rol = rolKutusu("kayit").dataset.secili;
  const kurumla = rol === "akademisyen" && kayitEpostaTuru === "personel";
  const kodLazim = rol === "personel" || (rol === "akademisyen" && !kurumla);
  $("kayit-kod-alani").classList.toggle("gizli", !kodLazim);
  $("kayit-rol-ipucu").innerHTML = rol === "ogrenci" ? "🎓 Öğrenciler sadece e-posta doğrulamasıyla kayıt olur."
    : kurumla ? "✅ Kurum e-postanla akademisyen olarak <b>kodsuz</b> doğrulanacaksın."
    : rol === "akademisyen" ? "🔒 Akademisyen kimliği için üniversitenin kurum e-postası (ör. ad.soyad@pau.edu.tr) <b>ya da</b> personelden alınan doğrulama kodu gerekir."
    : "🔒 İdari personel yetkisi sadece mevcut personelin panelden ürettiği tek kullanımlık kodla verilir.";
}

async function kayitOl(e) {
  e.preventDefault();
  const f = Object.fromEntries(new FormData(e.target));
  f.rol = rolKutusu("kayit").dataset.secili;
  if (!META.tumu.includes(f.universite)) { $("giris-hata").textContent = "Üniversiteni listeden seç (yazmaya başlayınca çıkar)."; return; }
  try {
    const j = await api("/api/kayit", { method: "POST", body: f });
    oturumAc(j);
    gelistiriciKodu("gelistirici-kutu", j.eposta?.gelistirici_kodu);
    if (j.eposta?.hata) $("dogrula-hata").textContent = j.eposta.hata;
  } catch (err) { $("giris-hata").textContent = err.message; }
}

function oturumAc({ token: t, kullanici }) {
  token = t;
  localStorage.setItem("sorbi_token", t);
  ben = kullanici;
  ["form-giris", "form-kayit"].forEach((id) => $(id).reset());
  rolSeciciCiz(rolKutusu("kayit"), "ogrenci", kayitRolIpucu);
  kayitRolIpucu();
  if (!ben.eposta_dogrulandi) { ekran("dogrula"); return; }
  kimlikDegisti();
}

function oturumuKapat() {
  token = null; ben = null; sohbetYuklendi = false;
  localStorage.removeItem("sorbi_token");
  $("mesajlar").innerHTML = "";
  girisSekmesi("giris");
  ekran("giris");
}

async function cikisYap() {
  if (!(await onayla("Çıkış yapılsın mı?", "Çıkış Yap"))) return;
  try { await api("/api/cikis", { method: "POST" }); } catch {}
  oturumuKapat();
}

async function sifreKodGonder() {
  const e = $("sifre-eposta").value.trim();
  if (!e.includes("@")) { $("giris-hata").textContent = "E-posta adresini yaz."; return; }
  try {
    const j = await api("/api/sifre/kod", { method: "POST", body: { eposta: e } });
    $("sifre-adim2").classList.remove("gizli");
    $("giris-hata").textContent = "";
    gelistiriciKodu("gelistirici-kutu-giris", j.gelistirici_kodu);
    bildir("Hesap varsa kod e-postana gönderildi ✓", "bilgi");
  } catch (err) { $("giris-hata").textContent = err.message; }
}

async function sifreKaydet() {
  try {
    await api("/api/sifre/yenile", { method: "POST", body: { eposta: $("sifre-eposta").value.trim(), kod: $("sifre-kod").value.trim(), yeni_sifre: $("sifre-yeni").value } });
    bildir("Şifren yenilendi, giriş yapabilirsin ✓");
    girisSekmesi("giris");
  } catch (err) { $("giris-hata").textContent = err.message; }
}

// ---- e-posta doğrulama ekranı
async function epostaDogrula(e) {
  e.preventDefault();
  try {
    ben = await api("/api/eposta/dogrula", { method: "POST", body: { kod: $("dogrula-kod").value.trim() } });
    $("dogrula-kod").value = ""; $("dogrula-hata").textContent = "";
    $("gelistirici-kutu").classList.add("gizli");
    bildir(`E-postan doğrulandı, hoş geldin ${ilkAd()}! 🎉`);
    kimlikDegisti();
  } catch (err) { $("dogrula-hata").textContent = err.message; }
}

async function kodTekrar() {
  try {
    const j = await api("/api/eposta/kod-gonder", { method: "POST" });
    gelistiriciKodu("gelistirici-kutu", j.gelistirici_kodu);
    bildir("Yeni kod gönderildi ✓", "bilgi");
  } catch (err) { $("dogrula-hata").textContent = err.message; }
}

// Aktif kimlik değişince (giriş, geçiş) bütün arayüz yeniden kurulur
async function kimlikDegisti() {
  $("mesajlar").innerHTML = "";
  menuKur();
  ekran("ana");
  universiteHazirla();
  try { benimEpostaTuru = await api(`/api/eposta/oneri?eposta=${encodeURIComponent(ben.eposta)}`); } catch { benimEpostaTuru = null; }
}

// ======================================================================== Menü ve ana sayfa
function menuKur() {
  const liste = MENU[ben.rol] || MENU.ogrenci;
  $("menu-butonlar").innerHTML = liste.map(([git, ikon, , kisa]) =>
    `<button data-git="${git}" class="menu-btn flex flex-col items-center gap-0.5 px-2 py-1 rounded-xl"><span class="text-xl">${ikon}</span>${kisa}</button>`).join("");
  $("yan-butonlar").innerHTML = liste.map(([git, ikon, ad]) =>
    `<button data-git="${git}" class="yan-btn flex items-center gap-3 px-3 py-2.5 rounded-xl text-left font-medium"><span class="text-xl">${ikon}</span>${ad}</button>`).join("");
  document.querySelectorAll(".menu-btn, .yan-btn").forEach((b) => (b.onclick = () => ekran(b.dataset.git)));
  $("sohbet-uni").textContent = `${ben.universite} · ${ben.rol_ad}`;
  $("yan-kullanici").innerHTML = `<p class="font-semibold truncate">${kacis(ben.ad)}</p><p class="text-xs text-slate-400 truncate">${ROL_IKON[ben.rol]} ${kacis(ben.rol_ad)} · ${kacis(ben.universite)}</p>`;
}

async function anaYenile() {
  $("ana-ad").textContent = ilkAd();
  $("ana-rol").textContent = `${ROL_IKON[ben.rol] || ""} ${ben.rol_ad}`;
  $("ana-uni").textContent = "🏛️ " + ben.universite + (ben.bolum ? ` · ${ben.bolum}` : "");
  let rozetler = {};
  if (ben.rol === "personel") { try { rozetler = await api("/api/istatistik"); } catch {} }
  const liste = KATEGORILER[ben.rol] || KATEGORILER.ogrenci;
  $("kategoriler").innerHTML = liste.map((k, i) => {
    const n = k.rozet ? rozetler[k.rozet] || 0 : 0;
    return `<button data-i="${i}" class="kategori relative text-left rounded-3xl p-4 md:p-5 min-h-[112px] md:min-h-[132px] bg-gradient-to-br ${k.renk}
            shadow-lg shadow-black/30 hover:brightness-110 hover:-translate-y-0.5 active:scale-95 transition">
      ${n ? `<span class="absolute top-3 right-3 min-w-[1.6rem] h-6 px-1.5 rounded-full bg-white text-slate-900 text-xs font-black grid place-items-center">${n}</span>` : ""}
      <div class="text-3xl md:text-4xl drop-shadow">${k.ikon}</div>
      <div class="mt-2 font-extrabold leading-tight md:text-lg">${kacis(k.ad)}</div>
      <div class="text-[11px] md:text-xs text-white/80 mt-0.5">${kacis(k.alt)}</div>
    </button>`;
  }).join("");
  $("kategoriler").querySelectorAll(".kategori").forEach((b) => (b.onclick = async () => {
    const k = liste[+b.dataset.i];
    if (k.git) return ekran(k.git);
    await yeniSohbet(false); ekran("sohbet"); gonder(k.soru);
  }));
  anaOzet();
}

async function anaOzet() {
  const kutu = $("ana-ozet");
  kutu.innerHTML = "";
  try {
    if (ben.rol === "ogrenci") {
      const dersler = await api("/api/ogrenci/dersler");
      const riskli = dersler.filter((d) => d.kalan <= Math.max(1, d.hak * 0.25));
      if (riskli.length) kutu.innerHTML = `<button data-git="araclar:devam" class="w-full text-left kart border-rose-500/40 bg-rose-500/10">
        <p class="font-bold text-rose-300">⚠️ Devamsızlık sınırına yaklaştın</p>
        <p class="text-sm text-rose-200/80">${riskli.map((d) => `${kacis(d.ad)}: ${d.kalan} saat hakkın kaldı`).join(" · ")}</p></button>`;
    } else if (ben.rol === "akademisyen") {
      const d = await api("/api/akademisyen/durum");
      kutu.innerHTML = `<button data-git="durum" class="w-full text-left kart border-teal-500/40 bg-teal-500/10">
        <p class="font-bold text-teal-300">${d.durum ? kacis(META.akademisyen_durumlari[d.durum]) : "🚪 Kapı durumunu henüz ayarlamadın"}</p>
        <p class="text-sm text-teal-200/80">${d.durum ? `${neZaman(d.guncelleme)} güncellendi · değiştirmek için dokun` : "Öğrenciler seni 'Hocam Nerede?' ekranında görsün →"}</p></button>`;
    }
  } catch {}
  kutu.querySelectorAll("[data-git]").forEach((b) => (b.onclick = () => ekran(b.dataset.git)));
}

async function universiteHazirla() {
  const kutu = $("uni-durum");
  const goster = (renk, html) => { kutu.className = `mt-4 rounded-2xl border px-4 py-3 text-sm ${renk}`; kutu.innerHTML = html; };
  if (META.yuklu.includes(ben.universite)) { kutu.classList.add("gizli"); return; }
  if (hazirlaniyor) return;
  hazirlaniyor = true;
  goster("bg-violet-500/10 border-violet-500/30 text-violet-200",
    `<span class="dots">📥 <b>${kacis(ben.universite)}</b> yönetmeliği mevzuat.gov.tr'den alınıyor ve öğreniliyor<span>.</span><span>.</span><span>.</span></span><br><span class="text-xs text-violet-300/70">İlk seferde 20-60 sn sürer. Kampüs haritası, çevresi ve Vikipedi bilgisi de arka planda öğreniliyor.</span>`);
  try {
    const j = await api("/api/universite/hazirla", { method: "POST" });
    if (j.durum === "bulunamadi") {
      goster("bg-amber-500/10 border-amber-500/30 text-amber-200",
        `⚠️ ${kacis(ben.universite)} için mevzuat.gov.tr'de eğitim-öğretim yönetmeliği bulunamadı. YÖK'ün ortak yönetmelikleri, kampüs bilgileri ve genel bilgiyle cevap vereceğim.`);
    } else {
      META.yuklu = [...new Set([...META.yuklu, ben.universite])];
      if (j.durum === "yuklendi") {
        goster("bg-emerald-500/10 border-emerald-500/30 text-emerald-200", `✅ Hazır! <b>${kacis(j.yonetmelik)}</b> öğrenildi (${j.parca} parça).`);
        setTimeout(() => kutu.classList.add("gizli"), 7000);
      } else kutu.classList.add("gizli");
    }
  } catch (err) {
    goster("bg-rose-500/10 border-rose-500/30 text-rose-200", `⚠️ Yönetmelik şu an alınamadı. <button id="tekrar-dene" class="underline font-semibold">Tekrar dene</button>`);
    $("tekrar-dene").onclick = universiteHazirla;
  }
  hazirlaniyor = false;
}

// ======================================================================== Sohbet (sunucuda hafızalı)
function balon(rol, html) {
  const d = document.createElement("div");
  d.className = rol === "user"
    ? "self-end max-w-[85%] md:max-w-[75%] rounded-2xl rounded-br-md px-4 py-2.5 bg-gradient-to-br from-violet-600 to-fuchsia-600 shadow-lg shadow-fuchsia-950/40"
    : "self-start max-w-[94%] md:max-w-[88%] rounded-2xl rounded-bl-md px-4 md:px-5 py-3 md:py-4 bg-slate-900 border border-slate-800 bubble text-slate-200 leading-relaxed";
  d.innerHTML = html;
  $("mesajlar").appendChild(d);
  kaydir();
  return d;
}
const kaydir = () => { const k = $("mesaj-kaydir"); k.scrollTop = k.scrollHeight; };

function kaynakEtiketi(k) {
  if (k.universite?.startsWith("ORTAK")) return "YÖK";
  if (k.kaynak?.startsWith("Web:")) return "Resmi sayfa";
  if (k.kaynak?.startsWith("Vikipedi")) return "Vikipedi";
  if (k.kaynak?.includes("Kampüs Çevresi")) return "Harita · çevre";
  if (k.kaynak?.includes("OpenStreetMap")) return "Harita";
  if (k.kaynak?.startsWith("Kampüs Bilgileri")) return "Kampüs";
  if (k.kaynak?.includes("personel cevabı")) return "Öğrenci İşleri";
  return "Yönetmelik";
}

// Kaynaklar sadece küçük etiketler olarak gösterilir (açılır madde metni YOK; cevap zaten açıklıyor)
function ekHtml(j, soru) {
  let html = "";
  const kaynaklar = j.kaynaklar || [];
  if (kaynaklar.length) {
    const gorulen = new Set();
    const ciplar = kaynaklar.filter((k) => { const a = kaynakEtiketi(k) + (k.url || k.kaynak); if (gorulen.has(a)) return false; gorulen.add(a); return true; })
      .map((k) => {
        const yazi = `${kaynakEtiketi(k)}${k.madde && /^Madde|^Geçici/.test(k.madde) ? " · " + k.madde : ""}`;
        return k.url ? `<a href="${kacis(k.url)}" target="_blank" rel="noopener" title="${kacis(k.kaynak)}" class="rounded-full px-2.5 py-1 bg-slate-800 hover:bg-slate-700 text-slate-300">${kacis(yazi)} ↗</a>`
                     : `<span title="${kacis(k.kaynak)}" class="rounded-full px-2.5 py-1 bg-slate-800 text-slate-400">${kacis(yazi)}</span>`;
      });
    html += `<div class="mt-3 pt-2 border-t border-slate-800 flex flex-wrap items-center gap-1.5 text-[11px]"><span class="text-slate-500">📚 Kaynak:</span>${ciplar.join("")}</div>`;
  }
  if (j.kaynak_turu === "genel") html += `<p class="mt-2 text-[11px] text-sky-300/80">💡 Genel bilgi — ayrıntılar üniversiteye göre değişebilir.</p>`;
  if (j.mod === "yedek") html += `<p class="mt-2 text-[11px] text-amber-300">⚡ Yapay zeka yoğun olduğu için bulunan bilgiler doğrudan gösterildi.</p>`;
  if (j.mod === "onbellek") html += `<p class="mt-2 text-[11px] text-amber-300">⚡ Kayıtlı cevap gösteriliyor.</p>`;
  if (j.kaynak_turu === "yok" && j.bekleyen_id) html += `<p class="mt-2 text-xs rounded-lg px-2 py-1 bg-amber-500/10 text-amber-300 border border-amber-500/20">📨 Soru Öğrenci İşleri'ne iletildi. Cevaplanınca Sorbi öğrenecek.</p>`;
  if ((j.eksik_bilgi || j.kaynak_turu === "yok") && ben?.rol === "personel")
    html += `<button class="bilgi-ekle-btn mt-2 text-xs font-semibold rounded-full px-3 py-1.5 bg-amber-500/15 text-amber-300 border border-amber-500/30">📌 Kampüs bilgisi ekle</button>`;
  return html;
}

function cevapCiz(kutu, j) {
  kutu.innerHTML = md(j.cevap) + ekHtml(j);
  kutu.querySelector(".bilgi-ekle-btn")?.addEventListener("click", () => ekran("panel:bilgi"));
}

function selamla() {
  const ornekler = (ORNEK_SORULAR[ben.rol] || []).map((s) =>
    `<button class="ornek-soru rounded-full px-3 py-1.5 text-xs bg-slate-800 hover:bg-violet-600 border border-slate-700 transition">${kacis(s)}</button>`).join("");
  const d = balon("asistan", md(`Selam ${ilkAd()}! Ben **Sorbi**. ${ben.universite} hakkında; yönetmelikten kafeye, kampüs çevresinden burslara kadar ne merak ediyorsan sor bi'.`)
    + (ornekler ? `<div class="mt-3 flex flex-wrap gap-2">${ornekler}</div>` : ""));
  d.querySelectorAll(".ornek-soru").forEach((b) => (b.onclick = () => gonder(b.textContent)));
}

let sohbetYuklendi = false;
async function sohbetAc() {
  if (!sohbetYuklendi) {
    sohbetYuklendi = true;
    try {
      const mesajlar = await api("/api/sohbet");
      if (mesajlar.length && !$("mesajlar").children.length) {
        selamla();
        for (const m of mesajlar) m.rol === "user" ? balon("user", kacis(m.metin)) : cevapCiz(balon("asistan", ""), { cevap: m.metin, ...m.ek });
      }
    } catch {}
  }
  if (!$("mesajlar").children.length) selamla();
  kaydir();
  if (masaustu()) setTimeout(() => $("soru").focus(), 50);
}

async function yeniSohbet(selam = true) {
  try { await api("/api/sohbet/yeni", { method: "POST" }); } catch {}
  $("mesajlar").innerHTML = "";
  sohbetYuklendi = true;
  if (selam) selamla();
}

async function gonder(soru) {
  soru = (soru ?? $("soru").value).trim();
  if (!soru || gonderiliyor) return;
  gonderiliyor = true;
  if (!$("mesajlar").children.length) selamla();
  $("soru").value = "";
  balon("user", kacis(soru));
  const bekle = balon("asistan", `<span class="dots text-slate-400">Kaynaklar taranıyor<span>.</span><span>.</span><span>.</span></span>`);
  $("gonder").disabled = true;
  try { cevapCiz(bekle, await api("/api/sor", { method: "POST", body: { soru } })); }
  catch (err) { bekle.innerHTML = `⚠️ ${kacis(err.message || "Bağlantı hatası")}. Tekrar dener misin?`; }
  $("gonder").disabled = false;
  gonderiliyor = false;
  kaydir();
}

// ======================================================================== ÖĞRENCİ: Araçlarım
function araclarCiz() {
  document.querySelectorAll(".arac-sekme").forEach((b) => {
    const aktif = b.dataset.arac === aracSekme;
    b.className = `arac-sekme py-2 rounded-xl text-sm font-semibold ${aktif ? "bg-gradient-to-r from-red-500 to-rose-600 text-white" : "text-slate-400"}`;
  });
  $("arac-devam").classList.toggle("gizli", aracSekme !== "devam");
  $("arac-agno").classList.toggle("gizli", aracSekme !== "agno");
  aracSekme === "devam" ? devamCiz() : agnoCiz();
}

async function devamCiz() {
  const kutu = $("arac-devam");
  let dersler = [];
  try { dersler = await api("/api/ogrenci/dersler"); } catch (err) { kutu.innerHTML = `<p class="text-rose-400">${kacis(err.message)}</p>`; return; }
  kutu.innerHTML = `
    <div class="space-y-3">${dersler.map((d) => {
      const oran = d.hak ? Math.min(100, Math.round(100 * d.devamsiz_saat / d.hak)) : 100;
      const renk = d.kalan <= 0 ? "bg-rose-500" : oran >= 75 ? "bg-amber-400" : "bg-emerald-500";
      const yazi = d.kalan < 0 ? `❌ Sınırı ${-d.kalan} saat aştın! Devamsızlıktan kalma riski.` : d.kalan === 0 ? "⚠️ Hiç hakkın kalmadı!" : `${d.kalan} saat daha devamsızlık yapabilirsin`;
      return `<div class="kart">
        <div class="flex items-start justify-between gap-2">
          <div class="min-w-0"><p class="font-bold truncate">${kacis(d.ad)}</p>
            <p class="text-[11px] text-slate-500">${d.haftalik_saat} saat/hafta · ${d.hafta} hafta · sınır %${d.sinir_yuzde} = ${d.hak} saat</p></div>
          <button data-sil="${d.id}" class="text-slate-500 hover:text-rose-400">🗑️</button>
        </div>
        <div class="mt-3 h-2.5 rounded-full bg-slate-800 overflow-hidden"><div class="h-full ${renk}" style="width:${oran}%"></div></div>
        <div class="mt-2 flex items-center justify-between gap-2">
          <p class="text-sm ${d.kalan <= 0 ? "text-rose-300 font-semibold" : "text-slate-300"}">${yazi}</p>
          <div class="flex items-center gap-1 shrink-0">
            <button data-id="${d.id}" data-d="${d.devamsiz_saat - 1}" class="devam-btn w-9 h-9 rounded-xl bg-slate-800 font-bold" ${d.devamsiz_saat <= 0 ? "disabled" : ""}>−</button>
            <span class="w-10 text-center font-black">${d.devamsiz_saat}</span>
            <button data-id="${d.id}" data-d="${d.devamsiz_saat + 1}" class="devam-btn w-9 h-9 rounded-xl bg-gradient-to-br from-red-500 to-rose-600 font-bold">+</button>
          </div>
        </div>
      </div>`;
    }).join("") || `<p class="text-center text-slate-500 py-4">Henüz ders eklemedin. Aşağıdan ekle, kaç saat devamsızlık hakkın kaldığını takip et.</p>`}</div>
    <form id="form-ders" class="kart mt-4 space-y-3">
      <p class="font-bold">➕ Ders ekle</p>
      <input name="ad" required maxlength="80" placeholder="Ders adı (ör. Lineer Cebir)" class="girdi-k" />
      <div class="grid grid-cols-3 gap-2">
        <label class="text-[11px] text-slate-400">Haftalık saat<input name="haftalik_saat" type="number" min="1" max="40" value="3" required class="girdi-k mt-1" /></label>
        <label class="text-[11px] text-slate-400">Hafta<input name="hafta" type="number" min="1" max="20" value="14" required class="girdi-k mt-1" /></label>
        <label class="text-[11px] text-slate-400">Sınır %<input name="sinir_yuzde" type="number" min="1" max="100" value="30" required class="girdi-k mt-1" /></label>
      </div>
      <button type="button" id="sinir-sor" class="text-xs text-violet-300 underline">Okulumun devamsızlık sınırı yüzde kaç? Sorbi'ye sor →</button>
      <button class="w-full rounded-xl py-2.5 font-bold bg-gradient-to-r from-red-500 to-rose-600">Ekle</button>
    </form>`;
  kutu.querySelectorAll(".devam-btn").forEach((b) => (b.onclick = async () => {
    try { await api(`/api/ogrenci/dersler/${b.dataset.id}`, { method: "PUT", body: { devamsiz_saat: +b.dataset.d } }); devamCiz(); }
    catch (err) { bildir(err.message, "hata"); }
  }));
  kutu.querySelectorAll("[data-sil]").forEach((b) => (b.onclick = async () => {
    if (!(await onayla("Bu ders takipten çıkarılsın mı?", "Sil"))) return;
    await api(`/api/ogrenci/dersler/${b.dataset.sil}`, { method: "DELETE" }); devamCiz();
  }));
  $("sinir-sor").onclick = async () => { await yeniSohbet(false); ekran("sohbet"); gonder("Devamsızlık sınırı yüzde kaç? Teorik ve uygulamalı derslerde kaç saat devamsızlık hakkım var?"); };
  $("form-ders").onsubmit = async (e) => {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.target));
    ["haftalik_saat", "hafta", "sinir_yuzde"].forEach((k) => (f[k] = +f[k]));
    try { await api("/api/ogrenci/dersler", { method: "POST", body: f }); bildir("Ders eklendi ✓"); devamCiz(); }
    catch (err) { bildir(err.message, "hata"); }
  };
}

function agnoCiz() {
  const anahtar = `sorbi_agno_${ben.id}`;
  let satirlar = JSON.parse(localStorage.getItem(anahtar) || "[]");
  if (!satirlar.length) satirlar = [{ ders: "", kredi: 5, harf: "BB" }];
  const kaydet = () => localStorage.setItem(anahtar, JSON.stringify(satirlar));
  const hesapla = () => {
    const gecerli = satirlar.filter((s) => +s.kredi > 0 && s.harf in HARF_NOTLARI);
    const kredi = gecerli.reduce((t, s) => t + +s.kredi, 0);
    const puan = gecerli.reduce((t, s) => t + +s.kredi * HARF_NOTLARI[s.harf], 0);
    return { kredi, ort: kredi ? puan / kredi : 0 };
  };
  const ciz = () => {
    const { kredi, ort } = hesapla();
    const renk = ort >= 3 ? "from-emerald-500 to-teal-600" : ort >= 2 ? "from-amber-500 to-orange-600" : "from-rose-500 to-red-700";
    $("arac-agno").innerHTML = `
      <div class="rounded-3xl p-5 bg-gradient-to-br ${renk} text-center shadow-lg">
        <p class="text-sm text-white/80">Ağırlıklı not ortalaması</p>
        <p class="text-5xl font-black mt-1">${ort.toFixed(2)}</p>
        <p class="text-xs text-white/80 mt-1">${kredi} kredi · ${satirlar.length} ders</p>
      </div>
      <div class="space-y-2 mt-4">${satirlar.map((s, i) => `
        <div class="flex gap-2 items-center">
          <input data-i="${i}" data-k="ders" value="${kacis(s.ders)}" placeholder="Ders" class="girdi-k flex-1 min-w-0" />
          <input data-i="${i}" data-k="kredi" type="number" min="0" max="30" value="${kacis(s.kredi)}" class="girdi-k w-16" title="Kredi / AKTS" />
          <select data-i="${i}" data-k="harf" class="girdi-k w-20">${Object.keys(HARF_NOTLARI).map((h) => `<option ${h === s.harf ? "selected" : ""}>${h}</option>`).join("")}</select>
          <button data-sil="${i}" class="text-slate-500 hover:text-rose-400 px-1">✕</button>
        </div>`).join("")}</div>
      <button id="agno-ekle" class="mt-3 w-full rounded-xl py-2.5 font-semibold border border-dashed border-slate-600 text-slate-300 hover:border-lime-500">+ Ders ekle</button>
      <p class="mt-3 text-[11px] text-slate-500">Katsayılar yaygın 4'lük sisteme göre (AA=4.00 … FF=0.00). Okulunun tablosu farklı olabilir.
        <button id="agno-sor" class="underline text-violet-300">Okulumun harf notu tablosunu sor →</button></p>`;
    $("arac-agno").querySelectorAll("[data-k]").forEach((el) => (el.onchange = () => {
      satirlar[+el.dataset.i][el.dataset.k] = el.dataset.k === "kredi" ? +el.value : el.value; kaydet(); ciz();
    }));
    $("arac-agno").querySelectorAll("[data-sil]").forEach((b) => (b.onclick = () => { satirlar.splice(+b.dataset.sil, 1); kaydet(); ciz(); }));
    $("agno-ekle").onclick = () => { satirlar.push({ ders: "", kredi: 5, harf: "BB" }); kaydet(); ciz(); };
    $("agno-sor").onclick = async () => { await yeniSohbet(false); ekran("sohbet"); gonder("Harf notları ve katsayıları nelerdir, not ortalaması nasıl hesaplanır?"); };
  };
  ciz();
}

// ======================================================================== AKADEMİSYEN: Kapı durumum
async function durumCiz() {
  let d = {};
  try { d = await api("/api/akademisyen/durum"); } catch (err) { $("durum-icerik").innerHTML = `<p class="text-rose-400">${kacis(err.message)}</p>`; return; }
  const secili = d.durum || "odada";
  $("durum-icerik").innerHTML = `
    <div class="grid grid-cols-1 sm:grid-cols-2 gap-2" id="durum-secenek">${Object.entries(META.akademisyen_durumlari).map(([k, ad]) => `
      <button type="button" data-durum="${k}" class="rounded-2xl px-4 py-3 text-left font-semibold border transition
        ${k === secili ? "border-transparent bg-gradient-to-r from-teal-500 to-cyan-600" : "border-slate-700 bg-slate-900 text-slate-300"}">${kacis(ad)}</button>`).join("")}</div>
    <form id="form-durum" class="kart mt-4 space-y-3">
      <input name="aciklama" maxlength="120" value="${kacis(d.aciklama)}" placeholder="Kısa not (ör. 15:00'te dönerim)" class="girdi-k" />
      <div class="grid grid-cols-2 gap-2">
        <input name="unvan" maxlength="40" value="${kacis(d.unvan)}" placeholder="Unvan (Dr. Öğr. Üyesi)" class="girdi-k" />
        <input name="ofis" maxlength="60" value="${kacis(d.ofis)}" placeholder="Ofis (B-204)" class="girdi-k" />
      </div>
      <input name="bolum" maxlength="80" value="${kacis(d.bolum)}" placeholder="Bölüm" class="girdi-k" />
      <input name="ofis_saatleri" maxlength="120" value="${kacis(d.ofis_saatleri)}" placeholder="Ofis saatleri (Salı 13:00-15:00)" class="girdi-k" />
      <button class="w-full rounded-xl py-3 font-bold bg-gradient-to-r from-teal-500 to-cyan-600">Durumumu Güncelle</button>
      ${d.guncelleme ? `<p class="text-center text-xs text-slate-500">Son güncelleme: ${neZaman(d.guncelleme)}</p>` : ""}
    </form>`;
  let durum = secili;
  $("durum-secenek").querySelectorAll("button").forEach((b) => (b.onclick = () => {
    durum = b.dataset.durum;
    $("durum-secenek").querySelectorAll("button").forEach((x) => {
      x.className = `rounded-2xl px-4 py-3 text-left font-semibold border transition ${x === b ? "border-transparent bg-gradient-to-r from-teal-500 to-cyan-600" : "border-slate-700 bg-slate-900 text-slate-300"}`;
    });
  }));
  $("form-durum").onsubmit = async (e) => {
    e.preventDefault();
    try { await api("/api/akademisyen/durum", { method: "PUT", body: { durum, ...Object.fromEntries(new FormData(e.target)) } }); bildir("Durumun güncellendi ✓"); durumCiz(); }
    catch (err) { bildir(err.message, "hata"); }
  };
}

// ======================================================================== Hocam Nerede?
async function hocalarYukle() {
  $("hocalar-uni").textContent = ben.universite;
  try { hocaListesi = await api("/api/hocalar"); } catch { hocaListesi = []; }
  hocalarCiz();
}

function hocalarCiz() {
  const q = $("hoca-ara").value.toLocaleLowerCase("tr");
  const liste = hocaListesi.filter((h) => `${h.ad} ${h.unvan} ${h.bolum} ${h.ofis}`.toLocaleLowerCase("tr").includes(q));
  const renk = { odada: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30", derste: "bg-sky-500/15 text-sky-300 border-sky-500/30",
                 toplantida: "bg-violet-500/15 text-violet-300 border-violet-500/30", birazdan: "bg-amber-500/15 text-amber-300 border-amber-500/30",
                 disarida: "bg-slate-500/15 text-slate-300 border-slate-500/30" };
  $("hocalar-liste").innerHTML = liste.map((h) => `
    <div class="kart">
      <div class="flex items-start justify-between gap-2">
        <div class="min-w-0"><p class="font-bold">${kacis(h.unvan)} ${kacis(h.ad)}</p><p class="text-xs text-slate-400">${kacis(h.bolum) || "Bölüm belirtilmemiş"}</p></div>
        <span class="shrink-0 text-xs rounded-full px-2.5 py-1 border ${renk[h.durum] || renk.disarida}">${kacis(h.durum_ad)}</span>
      </div>
      ${h.aciklama ? `<p class="mt-2 text-sm text-slate-300">💬 ${kacis(h.aciklama)}</p>` : ""}
      <p class="mt-2 text-xs text-slate-400">${h.ofis ? `📍 ${kacis(h.ofis)} · ` : ""}${h.ofis_saatleri ? `🕑 ${kacis(h.ofis_saatleri)} · ` : ""}${neZaman(h.guncelleme)} güncellendi</p>
    </div>`).join("") || `<p class="md:col-span-2 text-center text-slate-500 py-8">${hocaListesi.length ? "Aramana uyan hoca yok." : "Bu üniversitede henüz kapı durumunu paylaşan akademisyen yok."}</p>`;
}

// ======================================================================== PERSONEL PANELİ
function panelCiz() {
  $("panel-uni").textContent = ben.universite;
  $("panel-sekmeler").innerHTML = PANEL_SEKMELER.map(([k, ad]) =>
    `<button data-ps="${k}" class="shrink-0 rounded-full px-3.5 py-2 text-sm font-semibold ${k === panelSekme ? "bg-gradient-to-r from-amber-400 to-orange-500 text-slate-950" : "bg-slate-900 border border-slate-800 text-slate-400 hover:text-slate-200"}">${ad}</button>`).join("");
  $("panel-sekmeler").querySelectorAll("button").forEach((b) => (b.onclick = () => { panelSekme = b.dataset.ps; panelCiz(); }));
  $("panel-icerik").innerHTML = `<p class="text-slate-500 text-sm dots">Yükleniyor<span>.</span><span>.</span><span>.</span></p>`;
  ({ sorular: panelSorular, bilgi: panelBilgi, kaynaklar: panelKaynaklar, kodlar: panelKodlar, istatistik: panelIstatistik })[panelSekme]();
}

async function panelSorular() {
  const sorular = await api("/api/bekleyen").catch(() => []);
  $("panel-icerik").innerHTML = `<p class="text-xs text-slate-500 mb-3">Sorbi'nin kaynaklarda bulamadığı ve üniversiteye özel sorular. Cevapladığında Sorbi öğrenir ve bir dahaki sefere kendisi cevaplar.</p>
    <div class="grid lg:grid-cols-2 gap-3">${sorular.map((x) => `
    <div class="rounded-2xl p-4 border ${x.durum === "bekliyor" ? "bg-slate-900 border-amber-500/40" : "bg-slate-900/50 border-slate-800"}">
      <div class="flex items-center gap-2 text-[11px] text-slate-500">
        <span class="rounded-full px-2 py-0.5 ${x.durum === "bekliyor" ? "bg-amber-500/15 text-amber-300" : "bg-emerald-500/15 text-emerald-300"}">${x.durum === "bekliyor" ? "Bekliyor" : "Cevaplandı · Sorbi öğrendi ✓"}</span>
        <span>#${x.id} · ${neZaman(x.tarih)}</span></div>
      <p class="mt-2 font-semibold">❓ ${kacis(x.soru)}</p>
      ${x.durum === "bekliyor" ? `<textarea id="c${x.id}" rows="3" maxlength="1500" placeholder="Cevabı yaz..." class="girdi-k mt-3"></textarea>
        <button data-id="${x.id}" class="cevapla mt-2 w-full rounded-xl py-2.5 text-sm font-bold bg-gradient-to-r from-amber-400 to-orange-500 text-slate-950">Cevapla ve Sorbi'ye öğret</button>`
      : `<p class="mt-2 text-sm text-slate-300 bg-slate-950/60 rounded-xl p-3">💬 ${kacis(x.cevap)}</p>`}
    </div>`).join("") || `<p class="lg:col-span-2 text-center text-slate-500 py-10">Bekleyen soru yok 🎉</p>`}</div>`;
  $("panel-icerik").querySelectorAll(".cevapla").forEach((b) => (b.onclick = async () => {
    const cevap = $("c" + b.dataset.id).value.trim();
    if (!cevap) return;
    b.disabled = true;
    try { await api(`/api/bekleyen/${b.dataset.id}/cevapla`, { method: "POST", body: { cevap } }); bildir("Cevap kaydedildi, Sorbi öğrendi ✓"); panelCiz(); }
    catch (err) { bildir(err.message, "hata"); b.disabled = false; }
  }));
}

async function panelBilgi() {
  const bilgiler = await api("/api/kampus-bilgi").catch(() => []);
  $("panel-icerik").innerHTML = `<div class="grid lg:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)] gap-4 items-start">
    <form id="form-bilgi" class="kart space-y-3 lg:sticky lg:top-0">
      <p class="text-sm text-slate-400">Eklediğin bilgiyi Sorbi hemen öğrenir (kafe saatleri, etkinlik, ulaşım...).</p>
      <select name="kategori" class="girdi-k">${META.kampus_kategorileri.map((k) => `<option>${kacis(k)}</option>`).join("")}</select>
      <input name="baslik" required maxlength="120" placeholder="Başlık (ör. Ay Kafe, Bahar Şenliği)" class="girdi-k" />
      <input name="tarih" type="date" class="girdi-k" title="Etkinlik/duyuru tarihi (isteğe bağlı)" />
      <textarea name="icerik" required rows="4" maxlength="1500" placeholder="Bilgi (ör. Hafta içi 08:00-20:00 açık, merkez kütüphane yanında.)" class="girdi-k"></textarea>
      <input name="kaynak_url" placeholder="Kaynak bağlantısı (isteğe bağlı)" class="girdi-k" />
      <button class="w-full rounded-xl py-3 font-bold bg-gradient-to-r from-amber-400 to-orange-500 text-slate-950">Ekle ve Sorbi'ye öğret</button>
    </form>
    <div class="space-y-2">${bilgiler.map((b) => `
      <div class="flex items-start gap-3 kart p-3">
        <div class="flex-1 min-w-0">
          <p class="text-[11px] text-amber-300">${kacis(b.kategori)}${b.tarih ? " · " + kacis(b.tarih) : ""} · ${kacis(b.ekleyen)}</p>
          <p class="font-semibold">${kacis(b.baslik)}</p>
          <p class="text-sm text-slate-400">${kacis(b.icerik)}</p>
          ${b.kaynak_url ? `<a href="${kacis(b.kaynak_url)}" target="_blank" rel="noopener" class="text-[11px] underline text-slate-500">kaynak ↗</a>` : ""}
        </div>
        <button data-sil="${b.id}" class="text-slate-500 hover:text-rose-400" title="Sil">🗑️</button>
      </div>`).join("") || `<p class="text-center text-slate-500 text-sm py-4">Henüz kampüs bilgisi eklenmedi.</p>`}</div></div>`;
  $("form-bilgi").onsubmit = async (e) => {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.target));
    if (f.tarih) f.tarih = f.tarih.split("-").reverse().join(".");
    try { await api("/api/kampus-bilgi", { method: "POST", body: f }); bildir("Eklendi, Sorbi artık bunu biliyor ✓"); panelCiz(); }
    catch (err) { bildir(err.message, "hata"); }
  };
  $("panel-icerik").querySelectorAll("[data-sil]").forEach((b) => (b.onclick = async () => {
    if (!(await onayla("Bu bilgi silinsin mi? Sorbi de unutacak.", "Sil"))) return;
    await api(`/api/kampus-bilgi/${b.dataset.sil}`, { method: "DELETE" }); bildir("Silindi"); panelCiz();
  }));
}

const ADIM_AD = { kampus: "🗺️ Kampüs haritası (kafe, yemekhane)", cevre: "🏥 Kampüs çevresi (hastane, eczane, ulaşım, yurt...)",
                  vikipedi: "📖 Vikipedi maddesi", lisansustu: "🧪 Lisansüstü yönetmeliği" };

async function panelKaynaklar() {
  const [liste, durum] = await Promise.all([api("/api/web-kaynak").catch(() => []), api("/api/personel/veri-durumu").catch(() => [])]);
  const durumRenk = { tamam: "text-emerald-300", "çalışıyor": "text-violet-300", hata: "text-rose-300", "bulunamadı": "text-amber-300" };
  $("panel-icerik").innerHTML = `<div class="grid lg:grid-cols-2 gap-4 items-start">
    <div class="space-y-4">
      <div class="kart space-y-2">
        <p class="font-bold">🤖 Otomatik veri kaynakları</p>
        <p class="text-xs text-slate-500">Sorbi bunları her üniversite için kendiliğinden öğrenir. Yönetmelikler mevzuat.gov.tr'den gelir.</p>
        ${Object.entries(ADIM_AD).map(([k, ad]) => { const d = durum.find((x) => x.adim === k); return `
          <div class="flex items-center justify-between gap-2 text-sm py-1 border-t border-slate-800">
            <span>${ad}</span><span class="text-xs ${durumRenk[d?.durum] || "text-slate-500"}">${d ? kacis(d.durum) + " · " + neZaman(d.tarih) : "henüz yok"}</span></div>`; }).join("")}
        <button id="veri-yenile" class="mt-2 w-full rounded-xl py-2.5 text-sm font-semibold bg-sky-500/10 text-sky-300 border border-sky-500/30">↻ Otomatik verileri yeniden öğren</button>
      </div>
      <form id="form-kaynak" class="kart space-y-3">
        <p class="font-bold">🌐 Resmi sayfa öğret</p>
        <p class="text-sm text-slate-400">Üniversitenin resmi sayfasının adresini ver; Sorbi sayfayı okuyup içindeki etkinlikleri, saatleri ve mekanları öğrenir.</p>
        <input name="url" required placeholder="https://www.universite.edu.tr/etkinlikler" class="girdi-k" />
        <select name="tur" class="girdi-k">${Object.entries(META.web_kaynak_turleri).map(([k, ad]) => `<option value="${k}">${kacis(ad)}</option>`).join("")}</select>
        <button class="w-full rounded-xl py-3 font-bold bg-gradient-to-r from-teal-500 to-cyan-600">Sayfayı Oku ve Öğren</button>
      </form>
      <div id="kaynak-sonuc"></div>
    </div>
    <div class="space-y-2">${liste.map((k) => `
      <div class="kart p-3">
        <p class="text-[11px] text-teal-300">${kacis(META.web_kaynak_turleri[k.tur] || k.tur)} · ${k.bilgi_sayisi} bilgi · ${neZaman(k.son_guncelleme)} güncellendi</p>
        <p class="font-semibold">${kacis(k.baslik)}</p>
        <a href="${kacis(k.url)}" target="_blank" rel="noopener" class="text-[11px] underline text-slate-500 break-all">${kacis(k.url)}</a>
        <div class="grid grid-cols-2 gap-2 mt-2">
          <button data-yenile="${k.id}" class="rounded-xl py-2 text-sm font-semibold bg-teal-500/10 text-teal-300 border border-teal-500/30">↻ Yenile</button>
          <button data-sil="${k.id}" class="rounded-xl py-2 text-sm font-semibold bg-slate-800 text-rose-300">Kaldır</button>
        </div>
      </div>`).join("") || `<p class="text-center text-slate-500 text-sm py-4">Henüz resmi sayfa eklenmedi.</p>`}</div></div>`;
  const sonucGoster = (s) => {
    $("kaynak-sonuc").innerHTML = `<div class="kart border-emerald-500/40"><p class="font-bold text-emerald-300">✅ ${kacis(s.baslik)}: ${s.bilgi_sayisi} bilgi öğrenildi</p>
      <ul class="mt-2 text-xs text-slate-300 space-y-1">${(s.bilgiler || []).slice(0, 12).map((b) => `<li>• ${b.tarih ? `<b>${kacis(b.tarih)}</b> ` : ""}${kacis(b.baslik)}</li>`).join("")}</ul></div>`;
  };
  $("veri-yenile").onclick = async () => { try { bildir((await api("/api/personel/veri-yenile", { method: "POST" })).mesaj, "bilgi"); setTimeout(() => panelSekme === "kaynaklar" && panelCiz(), 1500); } catch (err) { bildir(err.message, "hata"); } };
  $("form-kaynak").onsubmit = async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector("button"); btn.disabled = true; btn.textContent = "Okunuyor... (10-30 sn)";
    try { const s = await api("/api/web-kaynak", { method: "POST", body: Object.fromEntries(new FormData(e.target)) }); await panelKaynaklar(); sonucGoster(s); }
    catch (err) { bildir(err.message, "hata"); btn.disabled = false; btn.textContent = "Sayfayı Oku ve Öğren"; }
  };
  $("panel-icerik").querySelectorAll("[data-yenile]").forEach((b) => (b.onclick = async () => {
    b.disabled = true; b.textContent = "Okunuyor...";
    try { const s = await api(`/api/web-kaynak/${b.dataset.yenile}/yenile`, { method: "POST" }); await panelKaynaklar(); sonucGoster(s); }
    catch (err) { bildir(err.message, "hata"); b.disabled = false; b.textContent = "↻ Yenile"; }
  }));
  $("panel-icerik").querySelectorAll("[data-sil]").forEach((b) => (b.onclick = async () => {
    if (!(await onayla("Bu kaynak ve öğrenilen bilgileri kaldırılsın mı?", "Kaldır"))) return;
    await api(`/api/web-kaynak/${b.dataset.sil}`, { method: "DELETE" }); panelCiz();
  }));
}

async function panelKodlar() {
  const liste = await api("/api/kodlar").catch(() => []);
  const simdi = new Date().toISOString().slice(0, 16).replace("T", " ");
  $("panel-icerik").innerHTML = `<div class="grid lg:grid-cols-2 gap-4 items-start">
    <div class="kart space-y-3">
      <p class="text-sm text-slate-400">Yeni bir <b>idari personel</b> panel yetkisini ancak senin üreteceğin <b>tek kullanımlık</b> kodla alabilir (7 gün geçerli). Akademisyenler kurum e-postasıyla kendiliğinden doğrulanır; kurum e-postası olmayan akademisyene de buradan kod verebilirsin.</p>
      <div class="grid grid-cols-3 gap-2">${Object.entries(META.roller).map(([k, ad]) =>
        `<button data-rol="${k}" class="kod-uret rounded-xl py-3 text-xs font-bold bg-gradient-to-br from-violet-500 to-purple-700">${ROL_IKON[k]}<br>${kacis(ad)}</button>`).join("")}</div>
      <div id="yeni-kod"></div>
    </div>
    <div class="space-y-2">${liste.map((k) => {
      const durum = k.kullanan ? [`✓ ${kacis(k.kullanan)} kullandı`, "text-emerald-300"] : k.son_kullanma < simdi ? ["Süresi doldu", "text-slate-500"] : ["Aktif", "text-amber-300"];
      return `<div class="kart p-3 flex items-center justify-between gap-2">
        <div><p class="font-mono font-bold tracking-widest">${kacis(k.kod)}</p><p class="text-[11px] text-slate-500">${kacis(k.rol_ad)} · ${neZaman(k.olusturma)} üretildi</p></div>
        <span class="text-xs ${durum[1]}">${durum[0]}</span></div>`;
    }).join("") || `<p class="text-center text-slate-500 text-sm py-4">Henüz kod üretilmedi.</p>`}</div></div>`;
  $("panel-icerik").querySelectorAll(".kod-uret").forEach((b) => (b.onclick = async () => {
    try {
      const k = await api("/api/kodlar", { method: "POST", body: { rol: b.dataset.rol } });
      await panelKodlar();
      $("yeni-kod").innerHTML = `<div class="rounded-2xl p-4 text-center bg-gradient-to-br from-violet-600 to-fuchsia-600">
        <p class="text-xs text-white/80">${kacis(k.rol_ad)} doğrulama kodu</p>
        <p class="text-3xl font-black font-mono tracking-widest mt-1 select-all">${kacis(k.kod)}</p>
        <p class="text-[11px] text-white/70 mt-1">Tek kullanımlık · ${kacis(k.son_kullanma)} tarihine kadar geçerli</p></div>`;
    } catch (err) { bildir(err.message, "hata"); }
  }));
}

async function panelIstatistik() {
  let s;
  try { s = await api("/api/istatistik"); } catch (err) { $("panel-icerik").innerHTML = `<p class="text-rose-400">${kacis(err.message)}</p>`; return; }
  const kart = (deger, ad, renk) => `<div class="rounded-2xl p-3 md:p-4 bg-gradient-to-br ${renk}"><p class="text-2xl md:text-3xl font-black">${deger}</p><p class="text-[11px] md:text-xs text-white/80">${ad}</p></div>`;
  const roller = Object.entries(s.rol_dagilimi), enCok = Math.max(1, ...roller.map(([, n]) => n));
  $("panel-icerik").innerHTML = `
    <div class="grid grid-cols-3 lg:grid-cols-6 gap-2">${kart(s.toplam, "toplam soru", "from-violet-500 to-purple-700")}${kart(s.son7gun, "son 7 gün", "from-sky-500 to-blue-700")}${kart("%" + s.cevaplanan_yuzde, "cevaplanan", "from-emerald-500 to-teal-700")}
      ${kart(s.bekleyen_soru, "bekleyen soru", "from-amber-500 to-orange-600")}${kart(s.kampus_bilgi, "kampüs bilgisi", "from-pink-500 to-rose-600")}${kart(s.bilgi_kaynagi, "bilgi kaynağı", "from-teal-500 to-cyan-700")}</div>
    <div class="grid lg:grid-cols-3 gap-3 mt-3">
      <div class="kart"><p class="font-bold mb-2">Kim soruyor?</p>${roller.map(([r, n]) => `
        <div class="flex items-center gap-2 text-sm my-1"><span class="w-28 text-slate-400">${kacis(r)}</span>
          <div class="flex-1 h-2.5 rounded-full bg-slate-800"><div class="h-full rounded-full bg-gradient-to-r from-violet-500 to-fuchsia-500" style="width:${100 * n / enCok}%"></div></div><span class="w-8 text-right">${n}</span></div>`).join("") || `<p class="text-sm text-slate-500">Henüz soru yok.</p>`}</div>
      <div class="kart"><p class="font-bold mb-2">En çok başvurulan kaynaklar</p>${s.en_cok_kullanilan.map((x) => `<p class="text-sm text-slate-300 my-1">• ${kacis(x.kaynak)} <span class="text-slate-500">(${x.sayi})</span></p>`).join("") || `<p class="text-sm text-slate-500">—</p>`}</div>
      <div class="kart"><p class="font-bold mb-2">Son cevaplanamayan sorular</p>${s.son_cevaplanamayan.map((q) => `<p class="text-sm text-slate-300 my-1">❓ ${kacis(q)}</p>`).join("") || `<p class="text-sm text-slate-500">Hepsi cevaplandı 🎉</p>`}</div>
    </div>
    <p class="text-xs text-slate-500 mt-3">Kullanıcılar: ${Object.entries(s.kullanici).map(([r, n]) => `${kacis(r)} ${n}`).join(", ") || "—"}</p>`;
}

// ======================================================================== Ayarlar
function ayarlarDoldur() {
  const f = $("form-profil");
  f.ad.value = ben.ad; f.bolum.value = ben.bolum || ""; f.sinif.value = ben.sinif || "";
  f.sinif.classList.toggle("gizli", ben.rol !== "ogrenci");
  f.bolum.classList.toggle("col-span-2", ben.rol === "ogrenci");
  f.bolum.classList.toggle("col-span-3", ben.rol !== "ogrenci");
  $("avatar").textContent = ben.ad.trim()[0]?.toLocaleUpperCase("tr") || "?";
  $("ayar-ad-baslik").textContent = ben.ad;
  $("ayar-eposta").innerHTML = `${kacis(ben.eposta)} ${ben.eposta_dogrulandi ? `<span class="text-emerald-300">✓ doğrulandı</span>` : ""}${ben.kurum_epostasi ? ` · <span class="text-sky-300">kurum e-postası</span>` : ""}`;
  $("kimlikler").innerHTML = ben.kimlikler.map((k) => {
    const aktif = k.universite === ben.universite && k.rol === ben.rol;
    return `<div class="kart p-3 flex items-center justify-between gap-2 ${aktif ? "border-violet-500/60" : ""}">
      <div class="min-w-0"><p class="font-semibold text-sm truncate">${ROL_IKON[k.rol] || ""} ${kacis(k.rol_ad)}</p><p class="text-[11px] text-slate-400 truncate">${kacis(k.universite)}</p></div>
      ${aktif ? `<span class="text-xs text-violet-300 shrink-0">Aktif ✓</span>` : `<button data-u="${kacis(k.universite)}" data-r="${k.rol}" class="kimlik-gec shrink-0 text-xs font-semibold rounded-full px-3 py-1.5 bg-violet-500/15 text-violet-300 border border-violet-500/30">Geç</button>`}
    </div>`;
  }).join("");
  $("kimlikler").querySelectorAll(".kimlik-gec").forEach((b) => (b.onclick = () => kimlikGec(b.dataset.u, b.dataset.r, "")));
  $("form-kimlik").universite.value = ben.universite;
  $("form-kimlik").kod.value = "";
  rolSeciciCiz(rolKutusu("ayar"), ben.rol, kimlikIpucu);
  $("kimlik-mesaj").textContent = "";
  kimlikIpucu();
}

// Seçilen hedef kimlik için kod gerekip gerekmediğini (sunucudaki kuralın aynısı) gösterir
function kimlikIpucu() {
  const uni = $("form-kimlik").universite.value.trim(), rol = rolKutusu("ayar").dataset.secili;
  const dogrulanmis = ben.kimlikler.some((k) => k.universite === uni && k.rol === rol);
  const aynisi = uni === ben.universite && rol === ben.rol;
  const serbest = rol === "ogrenci" && ben.rol === "ogrenci";
  const kurumla = rol === "akademisyen" && benimEpostaTuru?.universite === uni && benimEpostaTuru?.tur === "personel";
  const kodLazim = !aynisi && !dogrulanmis && !serbest && !kurumla;
  $("form-kimlik").kod.classList.toggle("gizli", !kodLazim);
  $("kimlik-ipucu").innerHTML = aynisi ? "Şu anki kimliğin." : dogrulanmis ? "✅ Bu kimlik doğrulanmış, kodsuz geçebilirsin."
    : serbest ? "🎓 Öğrenci olarak başka üniversiteye geçebilirsin (yetki kazandırmaz, kod gerekmez)."
    : kurumla ? "✅ Kurum e-postan bu üniversiteye ait; akademisyen kimliğine kodsuz geçebilirsin."
    : `🔒 <b>${kacis(META.roller[rol] || "")}</b> kimliği için ${kacis(uni || "o üniversite")} personelinin verdiği <b>doğrulama kodu</b> gerekir${rol === "akademisyen" ? " (ya da o üniversitenin kurum e-postası)" : ""}.`;
}

async function kimlikGec(universite, rol, kod) {
  const eski = `${ben.universite}|${ben.rol}`;
  try {
    ben = await api("/api/ben", { method: "PUT", body: { universite, rol, kod } });
    if (`${ben.universite}|${ben.rol}` !== eski) { bildir(`${ben.rol_ad} · ${ben.universite} kimliğine geçtin ✓`); sohbetYuklendi = false; kimlikDegisti(); }
    else ayarlarDoldur();
  } catch (err) {
    $("kimlik-mesaj").className = "text-center text-sm text-rose-400";
    $("kimlik-mesaj").textContent = err.message;
  }
}

// ======================================================================== Başlangıç
async function basla() {
  META = await api("/api/universiteler");
  $("uni-liste").innerHTML = META.tumu.map((u) => `<option value="${kacis(u)}">`).join("");
  rolSeciciCiz(rolKutusu("kayit"), "ogrenci", kayitRolIpucu);
  kayitRolIpucu();

  $("sekme-giris").onclick = () => girisSekmesi("giris");
  $("sekme-kayit").onclick = () => girisSekmesi("kayit");
  $("sifremi-unuttum").onclick = () => girisSekmesi("sifre");
  $("sifre-geri").onclick = () => girisSekmesi("giris");
  $("sifre-kod-gonder").onclick = sifreKodGonder;
  $("sifre-kaydet").onclick = sifreKaydet;
  $("form-giris").onsubmit = girisYap;
  $("form-kayit").onsubmit = kayitOl;
  $("form-kayit").eposta.addEventListener("change", kayitEpostaKontrol);
  $("form-kayit").universite.addEventListener("change", kayitEpostaKontrol);
  $("form-dogrula").onsubmit = epostaDogrula;
  $("dogrula-tekrar").onclick = kodTekrar;
  $("dogrula-cikis").onclick = () => oturumuKapat();
  $("form-soru").onsubmit = (e) => { e.preventDefault(); gonder(); };
  $("form-profil").onsubmit = async (e) => {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.target));
    try { ben = await api("/api/ben", { method: "PUT", body: { ad: f.ad, bolum: f.bolum, sinif: f.sinif ?? "" } }); ayarlarDoldur(); menuKur(); bildir("Profilin güncellendi ✓"); }
    catch (err) { bildir(err.message, "hata"); }
  };
  $("form-kimlik").onsubmit = (e) => {
    e.preventDefault();
    const uni = e.target.universite.value.trim();
    if (!META.tumu.includes(uni)) { $("kimlik-mesaj").className = "text-center text-sm text-rose-400"; $("kimlik-mesaj").textContent = "Üniversiteyi listeden seç."; return; }
    kimlikGec(uni, rolKutusu("ayar").dataset.secili, e.target.kod.value.trim());
  };
  $("form-kimlik").universite.addEventListener("input", kimlikIpucu);
  $("cikis").onclick = cikisYap;
  document.querySelectorAll("[data-geri]").forEach((b) => (b.onclick = () => ekran("ana")));
  $("yeni-sohbet").onclick = () => yeniSohbet(true);
  const yeniSoru = async () => { await yeniSohbet(true); ekran("sohbet"); setTimeout(() => $("soru").focus(), 60); };
  $("arti").onclick = yeniSoru;
  $("yan-yeni").onclick = yeniSoru;
  $("ana-sor").onclick = () => { ekran("sohbet"); setTimeout(() => $("soru").focus(), 60); };
  $("hoca-ara").addEventListener("input", hocalarCiz);
  document.querySelectorAll(".arac-sekme").forEach((b) => (b.onclick = () => { aracSekme = b.dataset.arac; araclarCiz(); }));
  girisSekmesi("giris");

  if (token) {
    try {
      ben = await api("/api/ben");
      if (!ben.eposta_dogrulandi) { ekran("dogrula"); return; }
      kimlikDegisti(); return;
    } catch { /* oturum geçersiz → giriş */ }
  }
  ekran("giris");
}

basla();
