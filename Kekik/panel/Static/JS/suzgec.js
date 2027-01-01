// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Süzgeç çipleri: tek seçimli düğme grubu. ad düğmenin data-<ad> özniteliği (ürün tıkı onunla yakalar), secenekler [[değer,
//     metin, sayı?, sınıf?]]; sayı çipin sağında, sınıf (kp-kritik, kp-uyari) yalnız sayıyı boyar; seçili hâl aria-pressed.
//     tek: çipler darda sarmaz, tek satırda kayar.
//     Süzgeç çubuğu: hızlı çipler ve arama tek satırda, ayrıntılı alanlar kapalı panelde, etkin süzgeçler kaldırılır etiketlerle ===

import { kacir, sayi as sayiYaz } from "./bicim.js";

const cipSayi = (n, sinif) => (n == null ? "" : `<span class="kp-cip-say${n && sinif ? ` ${sinif}` : ""}">${sayiYaz(n)}</span>`);

export const suzgec = ({ ad, etiket, secenekler, secili, tek = false }) =>
    `<div class="kp-suzgec${tek ? " kp-suzgec-tek" : ""}" role="group" aria-label="${kacir(etiket)}">${secenekler.map(([d, m, n, sinif]) => `<button type="button" class="kp-cip" data-${ad}="${kacir(d)}" aria-pressed="${secili === d}">${kacir(m)}${cipSayi(n, sinif)}</button>`).join("")}</div>`;

// Süzgeç çubuğu. cipler: suzgec() HTML'i; arama: arama girdisi HTML'i; panel: ayrıntılı alanlar (kapalı açılır); id panelin kimliği;
// etkin: [[anahtar, metin]] panelde seçili süzgeçler (kaldırma düğmesi data-kaldir="anahtar"), boşsa satır çizilmez. Düğmede etkin
// süzgeç sayısı yazılır. Aç/kapa ve kaldırma ürünün: suzgecCubuguBagla(kok, kaldir) bağlar
export const suzgecCubugu = ({ cipler, arama, panel, id, etkin = [], acik = false }) => `<div class="kp-suzgec-cubuk">
    <div class="kp-suzgec-ust">${cipler}<div class="kp-suzgec-ara"><label class="kp-ara">${arama}</label><button type="button" class="kp-ikincil kp-suzgec-ac" aria-expanded="${acik}" aria-controls="${id}">Süzgeçler${etkin.length ? ` <span class="kp-cip-say">${etkin.length}</span>` : ""}</button></div></div>
    <div class="kp-suzgec-panel" id="${id}"${acik ? "" : " hidden"}>${panel}</div>
    ${etkin.length ? `<div class="kp-suzgec-ozet"><span class="kp-soluk">Etkin</span>${etkin.map(([k, m]) => `<button type="button" class="kp-etkin" data-kaldir="${kacir(k)}" aria-label="${kacir(m)} süzgecini kaldır">${kacir(m)}<i aria-hidden="true">×</i></button>`).join("")}</div>` : ""}
</div>`;

// Paneli açıp kapar (düğmenin aria-expanded'ı), etkin etiketin kaldırma tıkını kaldir(anahtar)'a verir. Belgede kap başına bir kez:
// kap içi yeniden çizilse de dinleyici kapta kalır
export function suzgecCubuguBagla(kap, kaldir) {
    kap.addEventListener("click", (e) => {
        const ac = e.target.closest(".kp-suzgec-ac");
        if (ac) {
            const acik = ac.getAttribute("aria-expanded") !== "true";
            ac.setAttribute("aria-expanded", String(acik));
            document.getElementById(ac.getAttribute("aria-controls")).hidden = !acik;
            return;
        }
        const k = e.target.closest("[data-kaldir]");
        if (k) kaldir(k.dataset.kaldir);
    });
}
