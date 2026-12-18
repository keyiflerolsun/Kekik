// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Gösterge kutusu ve şeridi. ad metindir (kaçışlanır); deger, alt ve ek HTML'dir (çağıran kaçışlar). alt null ise satır çıkmaz
//     (tamam hâlde açıklama yok); ek kutunun tabanındaki eğri ya da şerit. nitelik kökün ek öznitelikleri (ürünün data-*) ===

import { kacir, sinif } from "./bicim.js";

// dugme: kutu ayrıntı açıyorsa düğme; açmıyorsa (yalnız gösterge) düz kutu, tıklanır görünmez
// seviye null: durum taşımayan bilgi (kur, hava, eşiksiz sayaç) noktasız; gri nokta "veri yok" okutuyordu
export const kpiKart = ({ ad, deger, alt = "", seviye = "ok", ek = "", nitelik = "", dugme = true }) => `<${dugme ? "button" : "div"} class="kp-kart kp-kpi${
    seviye ? ` ${sinif(seviye)}` : ""}" ${nitelik}>
        <span class="kp-kpi-ad">${seviye ? '<span class="kp-nokta"></span>' : ""}${kacir(ad)}</span>
        <span class="kp-kpi-deger">${deger}</span>${alt == null ? "" : `
        <span class="kp-kpi-alt">${alt}</span>`}
        ${ek}
    </${dugme ? "button" : "div"}>`;

// Kutu yoksa şerit çıkmaz; sinif şeridin ürüne özgü yerleşimi
export const kpiIzgara = (kutular, { etiket = "Göstergeler", sinif : ek = "" } = {}) => (kutular.length
    ? `<section class="kp-kpiler${ek ? ` ${ek}` : ""}" aria-label="${kacir(etiket)}">${kutular.map(kpiKart).join("")}</section>`
    : "");

// Yükleniyor: ad yerinde, değer, alt ve eğri yerinde parça; veri gelince kutu boyu oynamaz. egri: kutunun eğrisiyle aynı seçenek
// (egri.js yukseklik, imlec); verilmezse 28 px. İmleçli eğrinin altındaki etiket satırı (17 px) da yer tutar
export const kpiIskelet = (adlar, { sinif : ek = "", egri = null } = {}) => `<section class="kp-kpiler${ek ? ` ${ek}` : ""}" aria-label="Göstergeler yükleniyor">${adlar.map((a) => `<div class="kp-kart kp-kpi" aria-busy="true">
    <span class="kp-kpi-ad"><span class="kp-nokta kp-isk-parca"></span>${kacir(a)}</span><span class="kp-kpi-deger"><i class="kp-isk-parca kp-isk-deger"></i></span><span class="kp-kpi-alt"><i class="kp-isk-parca kp-isk-hap"></i></span>
    <i class="kp-isk-parca kp-kpi-isk-egri"${egri ? ` style="height:${(egri.yukseklik ?? 22) + (egri.imlec ? 17 : 0)}px"` : ""}></i></div>`).join("")}</section>`;
