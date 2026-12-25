// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Durum halkası: bütünün durum dağılımı (bölümler, yanıtlar) dilim dilim; ortada üst değer ve alt etiket. Boyu CSS'te ===

import { kacir, sinif } from "./bicim.js";

const [R, KALIN] = [42, 8];
const CEVRE      = 2 * Math.PI * R;
// Dilimler arası görünen aralık (viewBox birimi): yuvarlak uç her iki yana kalınlığın yarısı kadar taşar, aralık onun üstüne
const ARALIK     = KALIN + 2.5;

// dilimler: [{ sayi, seviye }] çağıranın sırasıyla tepeden saat yönünde (ağırdan hafife). Sıfır dilim çizilmez; hepsi sıfırsa
// (ısınma) yalnız iz kalır: sıfır uzunluklu yuvarlak uç tepede durum renginde nokta çiziyordu
export function durumHalkasi(dilimler, { ust, alt = "", etiket = "" } = {}) {
    const dolu   = dilimler.filter((d) => d.sayi > 0);
    const toplam = dolu.reduce((t, d) => t + d.sayi, 0);
    let bas      = 0;
    const yaylar = dolu.map((d) => {
        const uzun = (CEVRE * d.sayi) / toplam;
        const cizgi = dolu.length > 1 ? Math.max(uzun - ARALIK, 0.01) : CEVRE;
        const yay  = `<circle class="kp-halka-dilim ${sinif(d.seviye)}" cx="50" cy="50" r="${R}" stroke-dasharray="${cizgi.toFixed(2)} ${
            CEVRE.toFixed(2)}" stroke-dashoffset="${(-bas).toFixed(2)}"/>`;
        bas += uzun;
        return yay;
    }).join("");
    const okunan = etiket || [ust, alt].filter(Boolean).join(" ");
    return `<div class="kp-halka" role="img" aria-label="${kacir(okunan)}"><svg viewBox="0 0 100 100" aria-hidden="true">` +
        `<circle class="kp-halka-iz" cx="50" cy="50" r="${R}"/>${yaylar}</svg>` +
        `<span class="kp-halka-orta" aria-hidden="true"><b>${kacir(ust)}</b>${alt ? `<small>${kacir(alt)}</small>` : ""}</span></div>`;
}
