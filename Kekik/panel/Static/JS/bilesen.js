// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Bileşen: kart, satır listesi, tablo, iskelet. Çıktı Templates/kekik_panel/bilesen.html.j2 makrolarıyla aynı HTML ===
// Metin alanları (baslik, ad, bos) kaçışlanır; HTML alanları (sag, govde, hücre) çağıranındır ve olduğu gibi girer.

import { kacir } from "./bicim.js";

const sinifli = (taban, ek) => (ek ? `${taban} ${ek}` : taban);

export const kart = ({ baslik, sag = "", govde = "", sinif = "" }) =>
    `<section class="${sinifli("kp-kart", sinif)}"><div class="kp-kart-bas"><h2>${kacir(baslik)}</h2>${sag ? `<span class="kp-sag">${sag}</span>` : ""}</div>${govde}</section>`;

// ogeler: [{ ad, sag, sinif }]; sinif değer hücresinin durumu (kp-uyari ...)
export const satirlar = (ogeler) =>
    `<ul class="kp-satirlar">${ogeler.map((o) => `<li class="kp-satir"><span class="kp-satir-ad">${kacir(o.ad)}</span><span class="${sinifli("kp-satir-sag", o.sinif)}">${o.sag ?? ""}</span></li>`).join("")}</ul>`;

// sutunlar: [{ ad, sayi }]; satirlarVeri: hücre HTML dizileri; sayi sütunu sağa hizalı
export function tablo({ sutunlar, satirlar : satirVeri, bos = "Kayıt yok" }) {
    const sayiMi = (i) => (sutunlar[i].sayi ? ` class="kp-sayi"` : "");
    const bas    = sutunlar.map((s, i) => `<th scope="col"${sayiMi(i)}>${kacir(s.ad)}</th>`).join("");
    const govde  = satirVeri.length
        ? satirVeri.map((r) => `<tr>${r.map((h, i) => `<td${sayiMi(i)}>${h}</td>`).join("")}</tr>`).join("")
        : `<tr class="kp-tablo-bos"><td colspan="${sutunlar.length}">${kacir(bos)}</td></tr>`;
    return `<div class="kp-tablo-kap"><table class="kp-tablo"><thead><tr>${bas}</tr></thead><tbody>${govde}</tbody></table></div>`;
}

// İskelet satırı genişlikleri: satırlar aynı boyda görünmesin
const ISK_EN = [58, 74, 46, 68, 52, 64, 44, 72];
export const iskeletSatirlar = (n = 5) =>
    `<div class="kp-isk-satirlar" aria-busy="true" aria-label="Yükleniyor">${Array.from({ length : n }, (_, i) => `<div class="kp-isk-satir"><i class="kp-isk-parca"></i><b class="kp-isk-parca" style="--kp-en:${ISK_EN[i % ISK_EN.length]}%"></b><em class="kp-isk-parca"></em></div>`).join("")}</div>`;
export const iskeletKart = (baslik, sinif = "", n = 4) =>
    `<section class="${sinifli("kp-kart", sinif)}" aria-busy="true"><div class="kp-kart-bas"><h2>${kacir(baslik)}</h2><span class="kp-sag">yükleniyor</span></div>${iskeletSatirlar(n)}</section>`;
