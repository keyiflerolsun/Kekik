// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Alt durum çubuğu (alt.html.j2, alt.css): ölçüler, sorun sayısı, saat ve bağlantının hâli; hangi ölçünün yazılacağı ürünün ===

import { ayracli, saatBilinir, simdiSn, sunucuSaati, sure } from "./bicim.js";

const bolme      = (ad) => document.querySelector(`.kp-alt-${ad}`);
// Sunucunun yazdığı saatle aynı dilim: cihaz başka dilimdeyken betik saati değiştirmez
const bicim      = (secenek) => new Intl.DateTimeFormat("tr-TR", { timeZone : "Europe/Istanbul", ...secenek });
const haftaBicim = bicim({ weekday : "long" });
const tarihBicim = bicim({ day : "numeric", month : "long", year : "numeric" });
const saatBicim  = bicim({ hour : "2-digit", minute : "2-digit" });
const anBicim    = bicim({ hour : "2-digit", minute : "2-digit", second : "2-digit" });
const BEKLE_MS   = 1000;
const UZUN_KOPMA = 30;   // saniye; kısa kopmayı yalnız çubuk söyler, sonrasında grafikler solar ve yeniden bağlanma sunulur
let   ilkCagri   = null;

// Sunucunun sayfaya yazdığı an, yanıtın geldiği andır: betiğin koşmasına dek geçen süre de sayılır. Süre cihaz saatinden değil
// tarayıcının sayacından: saat bu arada ayarlansa da kaymaz
const sayfaAni = Number(bolme("zaman")?.dataset?.an);
if (sayfaAni) {
    const yanit = performance.getEntriesByType("navigation")[0]?.responseStart ?? 0;
    sunucuSaati(sayfaAni + (performance.now() - yanit) / 1000);
}

// Yalnız değişen yazılır: çubuk her saniye çağrılır, aynı metnin yeniden yazılması ekran okuyucuya durumu yineletir
const yaz     = (oge, metin) => { if (oge.textContent !== metin) oge.textContent = metin; };
const sinifla = (oge, sinif) => { if (oge.className !== sinif) oge.className = sinif; };
const gizle   = (oge, gizli) => { if (oge.hidden !== gizli) oge.hidden = gizli; };

// Ölçüler: ürünün HTML'i, her doğrudan çocuk bir bölme, en önemlisi başta. null: veri yolda, yerleri iskelet
const ISKELET = '<span><i class="kp-isk-parca kp-isk-hap"></i></span>'.repeat(3);
export function altOlcu(html) {
    bolme("olcu").innerHTML = html === null ? ISKELET : ayracli(html);
}

// Açık sorun sayısı; null ise bölme çizilmez (ölçülmedi ya da sayfa zaten söylüyor)
export function altSorun(sayim) {
    const parca = (n, ad, sinif) => `<span class="${n ? `kp-renkli ${sinif}` : ""}">${Number(n)} ${ad}</span>`;
    bolme("sorun").innerHTML = sayim ? parca(sayim.kritik, "kritik", "kp-kritik") + parca(sayim.uyari, "uyarı", "kp-uyari") : "";
}

// Saat, tarih ve bağlantı; ürün her saniye ve akışın `degisti`sinde çağırır.
// - durum, kopukSn: akis.js hal()'i. Canlı akışı olmayan ya da ekrandaki verisi eskide kalan sayfa durum : "veri" verir: "canlı" yerine
//   verinin saati yazılır. "bitti"de çubuk son hâlinde kalır
// - veriAn: ekrandaki verinin alındığı an (Date.now()), yoksa null; kopukta yaşı yazılır
// - baglan: "Şimdi bağlan" düğmesinin işi. Uzun kopmada düğme çıkar ve kök kp-kopuk olur (grafikler solar, kabuk.css): kısa kopmada
//   bütün sayfa nedeni yazılmadan griye dönüyordu
// Saat sunucu saatidir. Sayfayla (alt_bolmeler `an`) gelmediyse ilk bağlantıya dek bilinmez, yanlış gün yazılmasın diye tarih boştur.
// "bağlanıyor…" yalnız bağlantı BEKLE_MS'yi aşınca yazılır: çok sayfalı üründe her geçişte bir an görünüp "canlı"ya dönüyordu
export function altBaglanti({ durum, kopukSn = null, veriAn = null, baglan }) {
    if (durum === "bitti") return;
    const uzun = durum === "kopuk" && kopukSn >= UZUN_KOPMA;
    document.body.classList.toggle("kp-kopuk", uzun);

    const simdi = new Date(simdiSn() * 1000);
    yaz(bolme("saat"), anBicim.format(simdi));
    yaz(bolme("tarih"), durum === "baglaniyor" && !saatBilinir() ? "" : `${haftaBicim.format(simdi)}, ${tarihBicim.format(simdi)}`);
    gizle(bolme("zaman"), false);

    ilkCagri ??= performance.now();
    const bekler = durum === "baglaniyor" && performance.now() - ilkCagri < BEKLE_MS;
    const kutu   = bolme("baglanti"), canli = durum === "canli", veri = durum === "veri";
    const nokta  = kutu.querySelector(".kp-nokta"), dugme = kutu.querySelector("button");
    const yazi   = { baglaniyor : "bağlanıyor…", canli : "canlı", kopuk : "koptu", veri : veriAn ? `Veri ${saatBicim.format(new Date(simdi - (Date.now() - veriAn)))}` : "" };
    sinifla(nokta, `kp-nokta ${canli ? "kp-iyi kp-nabiz" : "kp-gri"}`);
    gizle(nokta, veri);
    // Yaş okunan bölgenin dışında: içindeyken ekran okuyucu her saniye yeniden okuyordu
    const hal = bolme("hal");
    sinifla(hal, `kp-alt-hal${canli ? " kp-renkli kp-iyi" : bekler ? " kp-alt-bekler" : ""}`);
    yaz(hal, yazi[bekler ? "canli" : durum]);
    yaz(bolme("yas"), durum === "kopuk" && veriAn ? ` · ${sure((Date.now() - veriAn) / 1000)}` : "");
    dugme.onclick = baglan;
    gizle(dugme, !uzun);
    gizle(kutu, veri && !veriAn);
}
