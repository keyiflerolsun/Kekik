// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Süzgeç çipleri: tek seçimli düğme grubu. ad düğmenin data-<ad> özniteliği (ürün tıkı onunla yakalar), secenekler [[değer,
//     metin]]; seçili hâl aria-pressed ===

import { kacir } from "./bicim.js";

export const suzgec = ({ ad, etiket, secenekler, secili }) =>
    `<div class="kp-suzgec" role="group" aria-label="${kacir(etiket)}">${secenekler.map(([d, m]) => `<button class="kp-cip" data-${ad}="${kacir(d)}" aria-pressed="${secili === d}">${kacir(m)}</button>`).join("")}</div>`;
