// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Biçim: HTML kaçışı, göreli süre, tarih, sayı, bayt, durum sınıfı, grafik sayısı ve çizim modeli kaydı ===

export const kacir = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&" : "&amp;", "<" : "&lt;", ">" : "&gt;", '"' : "&quot;", "'" : "&#39;" })[c]);
// Kaçırılmış yol: yalnız bölü işaretinden sonra kırılır, parça ortasından değil ("/api/v1/b·tk"). Baştaki bölü kırılım yeri değildir:
// "/sitemap.xml" satır sonunda yetim "/" bırakırdı
export const yolKir = (s) => kacir(s).replace(/(?<=.)\//g, "/<wbr>");
// Metnin içindeki adres (şemalı, `alan.adı/yol` ya da birden çok bölülü yol) bölüden ve alan adının noktasından sonra kırılır:
// dar satırda "sitem / ap.xml" diye harf arasından bölünürdü. Dosya uzantısı ayrılmaz; harfsiz parça (10/12/2026) adres değildir
const ADRES = /https?:\/\/[^\s<]+|(?<![^\s(])(?=[^\s<]*\p{L})(?:[\w-]+(?:\.[\w-]+)+|\/?[\w.-]+\/[\w.-]+)\/[^\s<]+/gu;
export const adresKir = (s) => kacir(s).replace(ADRES, (u) => u.replace(/(?<!^|:\/)(\/(?=[^./])|\.(?=[^./].*\/))/g, "$1<wbr>"));

// "10 Ara 14:45": gün ve ay adıyla, sayı ayracı yok (10/12 ay-gün sırası okunmaz)
export const gunBicim    = new Intl.DateTimeFormat("tr-TR", { day : "numeric", month : "short" });
export const saatBicim   = new Intl.DateTimeFormat("tr-TR", { hour : "2-digit", minute : "2-digit" });
export const saniyeBicim = new Intl.DateTimeFormat("tr-TR", { hour : "2-digit", minute : "2-digit", second : "2-digit" });

// Göreli süreler sunucu saatine göre: istemci saati kaymış olabilir. Ürün sunucunun saatini (unix sn) bildirince fark tutulur
let saatFarki = null;
export const sunucuSaati = (unix) => { saatFarki = unix - Date.now() / 1000; };
export const saatBilinir = () => saatFarki !== null;
export const simdiSn     = () => Date.now() / 1000 + (saatFarki ?? 0);

// Bölünmez boşluk tek yerde: bitisik parçaları bağlar ("ısı ve SMART yok" gibi tek parça okunan söz), bolunmez metindeki sayıyı
// birimine, oranı ("1 / 274") ve kodlu sayıyı ("5xx 1") bağlar. Dar satırda birim, "önce" ya da sayı tek başına alt satıra
// düşer. Backend metni (sorun mesajı, eşik) susturma ve sorun kimliği için değişmez: bağlama
// yalnız çizimde. Kısa parantez de bütündür: "(4 deneme)" dar satırda ortasından kırılmaz; uzun
// parantez dar satıra sığmaz, kırılabilir
export const bitisik  = (...parcalar) => parcalar.join("\u00a0");
// Ayraç " · " sonraki birime bağlıdır: satır ayraçtan önce kırılır, "·" satır sonunda kalmaz (künye düzeni). Çizilen HTML'e
// yazımdan önce bir kez uygulanır (öznitelikte de zararsız)
export const ayracli  = (html) => String(html).replaceAll(" · ", " ·\u00a0");
const BIRIM_RE        = /(\d) (?=(?:ms|sn|dk|sa|gün|ay|KB|MB|GB|TB|MB\/sn|°C|istek|kayıt|yaprak|çağrı|saatte|günde|dakikada)(?![\p{L}\d]))/gu;
const ORAN_RE         = /(\d) \/ (?=\d)/g;
// Kodlu sayı öndeki sözcük olmadan da bağlanır: ayraçtan sonra gelen "5xx 0" 320'de "5xx" ile "0" arasında bölünürdü
const KOD_RE          = /(?:\b(\w+) )?(\dxx) (?=\d)/g;
const PARANTEZ_RE     = /\([^()]{1,24}\)/g;
export const bolunmez = (metin) => String(metin ?? "").replace(BIRIM_RE, "$1\u00a0").replace(ORAN_RE, "$1\u00a0/\u00a0")
    .replace(KOD_RE, (_, a, k) => bitisik(...[a, k].filter(Boolean), ""))
    .replace(PARANTEZ_RE, (p) => p.replaceAll(" ", "\u00a0"));

export function sure(sn) {
    sn = Math.max(0, Math.floor(sn));
    // Saniyeden kısa süre "0 sn" diye yazılmaz: iş hiç sürmemiş gibi okunur
    if (sn < 1) return bitisik("<1", "sn");
    if (sn < 60) return bitisik(sn, "sn");
    if (sn < 3600) return bitisik(Math.floor(sn / 60), "dk");
    if (sn < 86400) return bitisik(Math.floor(sn / 3600), "sa");
    return bitisik(Math.floor(sn / 86400), "gün");
}
export const once  = (unix) => (simdiSn() - unix < 60 ? bitisik("az", "önce") : bitisik(sure(simdiSn() - unix), "önce"));
export const tarih = (unix) => `${gunBicim.format(new Date(unix * 1000))} ${saatBicim.format(new Date(unix * 1000))}`;

export const sayi = (n, ondalik) => new Intl.NumberFormat("tr-TR", ondalik == null ? {} : { minimumFractionDigits : ondalik, maximumFractionDigits : ondalik }).format(n);
// Bayt: birim toplamdan (1024 tabanı); üst birime dört haneye varmadan geçilir: 1000 MB "1.008 MB" değil "1,0 GB" (dar sütunda dört
// haneli değer kesilir, aynı ekranda GB ile karışırdı). "17,3 / 31,1 GB" tek parça: dar hücrede birim ya da toplam tek başına alt
// satıra düşmez
const birim        = (toplam) => (toplam >= 1000 * 2 ** 30 ? [2 ** 40, "TB", 2] : toplam >= 1000 * 2 ** 20 ? [2 ** 30, "GB", 1] : [2 ** 20, "MB", 0]);
export const bayt  = (n) => { const [b, ad, o] = birim(n); return bitisik(sayi(n / b, o), ad); };
export const boyut = ([kullanilan, toplam]) => { const [b, ad, o] = birim(toplam); return bitisik(sayi(kullanilan / b, o), "/", sayi(toplam / b, o), ad); };

// Değerin listedeki en büyüğe oranı: payIsareti ürünün kendi yazdığı satırın nitelikleri (çubuğu liste.css [data-pay] çizer), payCubugu
// çubuğun kendisi: satirlar bunu çizer, kendi sütunları olan satırda hücredir. En büyük 0 ise çubuk yok. Çubuğun eni SVG özniteliğidir:
// sunucunun çizdiği sayfada satır içi stil uygulanmaz
const pay               = (deger, enBuyuk) => `${Math.min(100, (deger / enBuyuk) * 100).toFixed(1)}%`;
export const payIsareti = (deger, enBuyuk) => (enBuyuk > 0 ? `data-pay style="--pay:${pay(deger, enBuyuk)}"` : "");
export const payCubugu  = (deger, enBuyuk) => `<i class="kp-pay" aria-hidden="true">${enBuyuk > 0 ? `<svg width="${pay(deger, enBuyuk)}"></svg>` : ""}</i>`;

// Seviye → durum sınıfı; bilinmeyen ya da verisiz seviye gri
const SINIF        = { ok : "kp-iyi", iyi : "kp-iyi", uyari : "kp-uyari", kritik : "kp-kritik", gri : "kp-gri" };
export const sinif = (seviye) => SINIF[seviye] || "kp-gri";

// Grafik değeri: 100'ün altında en çok iki ondalık (0,4; 51,15), üstünde tam sayı
export const olcuSayi = (d) => sayi(Math.abs(d) < 100 ? +d.toFixed(2) : Math.round(d));

// Eksen dar: büyük sayılar "150 bin", "1,2 mn" (Intl'in kısa "B"si bayt ya da milyar okunurdu)
export function kisaSayi(n, ondalik = 1) {
    if (Math.abs(n) >= 1e6) return `${sayi(+(n / 1e6).toFixed(ondalik))} mn`;
    if (Math.abs(n) >= 1e3) return `${sayi(+(n / 1e3).toFixed(ondalik))} bin`;
    return sayi(+n.toFixed(1));
}

// Kimliğe bağlı çizim modelleri: sayfadan kalkan figürün kaydı, o çizim DOM'a girdikten sonra (mikro görevde) silinir; aynı
// çizimde üretilen komşu figürler henüz DOM'da olmadığından anında temizlik onları da silerdi
const temizlenecek = new Set();
export function modelKaydet(harita, id, model) {
    harita.set(id, model);
    if (temizlenecek.has(harita)) return;
    temizlenecek.add(harita);
    queueMicrotask(() => {
        temizlenecek.delete(harita);
        for (const k of harita.keys()) if (!document.getElementById(k)) harita.delete(k);
    });
}
