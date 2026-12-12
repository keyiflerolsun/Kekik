// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Biçim: HTML kaçışı, göreli süre, tarih, sayı, bayt, durum sınıfı ===

export const kacir = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&" : "&amp;", "<" : "&lt;", ">" : "&gt;", '"' : "&quot;", "'" : "&#39;" })[c]);

// "10 Ara 14:45": gün ve ay adıyla, sayı ayracı yok (10/12 ay-gün sırası okunmaz)
export const gunBicim    = new Intl.DateTimeFormat("tr-TR", { day : "numeric", month : "short" });
export const saatBicim   = new Intl.DateTimeFormat("tr-TR", { hour : "2-digit", minute : "2-digit" });
export const saniyeBicim = new Intl.DateTimeFormat("tr-TR", { hour : "2-digit", minute : "2-digit", second : "2-digit" });

// Göreli süreler sunucu saatine göre: istemci saati kaymış olabilir. Ürün sunucunun saatini (unix sn) bildirince fark tutulur
let saatFarki = 0;
export const sunucuSaati = (unix) => { saatFarki = unix - Date.now() / 1000; };
export const simdiSn     = () => Date.now() / 1000 + saatFarki;

export function sure(sn) {
    sn = Math.max(0, Math.floor(sn));
    if (sn < 60) return `${sn} sn`;
    if (sn < 3600) return `${Math.floor(sn / 60)} dk`;
    if (sn < 86400) return `${Math.floor(sn / 3600)} sa`;
    return `${Math.floor(sn / 86400)} gün`;
}
export const once  = (unix) => (simdiSn() - unix < 60 ? "az önce" : `${sure(simdiSn() - unix)} önce`);
export const tarih = (unix) => `${gunBicim.format(new Date(unix * 1000))} ${saatBicim.format(new Date(unix * 1000))}`;

export const sayi = (n, ondalik) => new Intl.NumberFormat("tr-TR", ondalik == null ? {} : { minimumFractionDigits : ondalik, maximumFractionDigits : ondalik }).format(n);
// Bayt: birim toplamdan (1 TB altı GB, 1 GB altı MB, 1024 tabanı); "17,3 / 31,1 GB"
const birim        = (toplam) => (toplam >= 2 ** 40 ? [2 ** 40, "TB", 2] : toplam >= 2 ** 30 ? [2 ** 30, "GB", 1] : [2 ** 20, "MB", 0]);
export const bayt  = (n) => { const [b, ad, o] = birim(n); return `${sayi(n / b, o)} ${ad}`; };
export const boyut = ([kullanilan, toplam]) => { const [b, ad, o] = birim(toplam); return `${sayi(kullanilan / b, o)} / ${sayi(toplam / b, o)} ${ad}`; };

// Seviye → durum sınıfı; bilinmeyen ya da verisiz seviye gri
const SINIF        = { ok : "kp-iyi", iyi : "kp-iyi", uyari : "kp-uyari", kritik : "kp-kritik", gri : "kp-gri" };
export const sinif = (seviye) => SINIF[seviye] || "kp-gri";
