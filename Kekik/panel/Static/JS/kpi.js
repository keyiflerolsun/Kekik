// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Gösterge kutusu ve şeridi. ad metindir (kaçışlanır); deger, alt ve ek HTML'dir (çağıran kaçışlar). alt null ise satır çıkmaz
//     (tamam hâlde açıklama yok); ek kutunun tabanındaki eğri ya da şerit. nitelik kökün ek öznitelikleri (ürünün data-*) ===

import { kacir, sinif, ayracli } from "./bicim.js";

// dugme: kutu ayrıntı açıyorsa düğme; açmıyorsa (yalnız gösterge) düz kutu, tıklanır görünmez. href: ayrıntısı başka yerde olan kutu, bağlantı
// seviye null: durum taşımayan bilgi (kur, hava, eşiksiz sayaç) noktasız; gri nokta "veri yok" okutuyordu
export function kpiKart({ ad, deger, alt = "", seviye = "ok", ek = "", nitelik = "", dugme = true, href = "" }) {
    const etiket = href ? "a" : dugme ? "button" : "div";
    return ayracli(`<${etiket} class="kp-kart kp-kpi${seviye ? ` ${sinif(seviye)}` : ""}"${href ? ` href="${kacir(href)}"` : ""}${nitelik ? ` ${nitelik}` : ""}><span class="kp-kpi-ad">${seviye ? '<span class="kp-nokta"></span>' : ""}${kacir(ad)}</span><span class="kp-kpi-deger">${deger}</span>${
        alt == null ? "" : `<span class="kp-kpi-alt">${alt}</span>`}${ek}</${etiket}>`);
}

// Kutu yoksa şerit çıkmaz; sinif şeridin ürüne özgü yerleşimi
export const kpiIzgara = (kutular, { etiket = "Göstergeler", sinif : ek = "" } = {}) => (kutular.length
    ? `<section class="kp-kpiler${ek ? ` ${ek}` : ""}" aria-label="${kacir(etiket)}">${kutular.map(kpiKart).join("")}</section>`
    : "");

// Yükleniyor: ad yerinde, değer, alt ve eğri yerinde parça; veri gelince kutu boyu oynamaz. adlar: ad ya da { ad, nokta : false }
// (gerçek kutusu noktasız gösterge: seviye null; iskelet yalnız gerçek kutunun taşıdığı noktayı çizer). egri: kutunun eğrisiyle
// aynı seçenek (egri.js yukseklik, imlec); verilmezse 28 px, false: eğrisiz kutu (parça yok). İmleçli eğrinin altındaki etiket
// satırı (17 px) da yer tutar
export const kpiIskelet = (adlar, { sinif : ek = "", egri = null } = {}) => `<section class="kp-kpiler${ek ? ` ${ek}` : ""}" aria-label="Göstergeler yükleniyor">${adlar.map((a) => (typeof a === "string" ? { ad : a } : a)).map(({ ad, nokta = true }) => `<div class="kp-kart kp-kpi" aria-busy="true">
    <span class="kp-kpi-ad">${nokta ? '<span class="kp-nokta kp-isk-parca"></span>' : ""}${kacir(ad)}</span><span class="kp-kpi-deger"><i class="kp-isk-parca kp-isk-deger"></i></span><span class="kp-kpi-alt"><i class="kp-isk-parca kp-isk-hap"></i></span>
    ${egri === false ? "" : `<i class="kp-isk-parca kp-kpi-isk-egri"${egri ? ` style="height:${(egri.yukseklik ?? 22) + (egri.imlec ? 17 : 0)}px"` : ""}></i>`}</div>`).join("")}</section>`;
