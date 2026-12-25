// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Form: alan (etiket, denetim, yardım, hata), seçenek (onay kutusu, anahtar), form iletisi. Çıktı
//     Templates/kekik_panel/form.html.j2 makrolarıyla aynı HTML. Denetimin öznitelikleri nesneyle verilir ({ required : true,
//     min : 0 }): true yalnız adı, false ve null hiç yazmaz, değer kaçışlanır ===

import { kacir } from "./bicim.js";

const oznitelik = (ozellik) => Object.entries(ozellik)
    .map(([k, v]) => (v === true ? ` ${k}` : v === false || v == null ? "" : ` ${k}="${kacir(String(v))}"`)).join("");

// Yardım ve hata metni denetime aria-describedby ile bağlanır; hata varsa denetim aria-invalid
function aciklama(id, yardim, hata) {
    const bag = [yardim && `${id}-yardim`, hata && `${id}-hata`].filter(Boolean).join(" ");
    return {
        oz  : `${bag ? ` aria-describedby="${bag}"` : ""}${hata ? ` aria-invalid="true"` : ""}`,
        alt : `${yardim ? `<p class="kp-yardim" id="${id}-yardim">${kacir(yardim)}</p>` : ""}${hata ? `<p class="kp-alan-hata" id="${id}-hata">${kacir(hata)}</p>` : ""}`,
    };
}

// tur: input türü (text, password, number, date ...), "secim" (secenekler [[değer, metin]]) ya da "metin-alani". Parola alanı
// "Göster" düğmesiyle gelir (formBagla)
export function alan({ id, etiket, tur = "text", deger = "", ozellik = {}, yardim = "", hata = "", secenekler = [], istegeBagli = false }) {
    const a   = aciklama(id, yardim, hata);
    const oz  = `id="${id}" name="${id}" class="kp-girdi"${oznitelik(ozellik)}${a.oz}`;
    const den = tur === "secim"
        ? `<select ${oz}>${secenekler.map(([d, m]) => `<option value="${kacir(String(d))}"${String(d) === String(deger) ? " selected" : ""}>${kacir(m)}</option>`).join("")}</select>`
        : tur === "metin-alani"
            ? `<textarea ${oz}>${kacir(String(deger))}</textarea>`
            : `<input type="${tur}" ${oz} value="${kacir(String(deger))}">`;
    const ic  = tur === "password" ? `<div class="kp-girdi-grup">${den}<button type="button" class="kp-girdi-ek" data-kp-goster aria-controls="${id}">Göster</button></div>` : den;
    return `<div class="kp-alan"><label class="kp-etiket" for="${id}">${kacir(etiket)}${istegeBagli ? "<small>isteğe bağlı</small>" : ""}</label>${ic}${a.alt}</div>`;
}

// Onay kutusu ya da anahtar (anahtar: role="switch"); aciklama etiketin altında
// gizli: etiket yalnız ekran okuyucuya (tablo satırındaki anahtar: satırın adı yanında yazılı); dokunma alanı yine 44 px
export const secenek = ({ id, etiket, aciklama : not = "", secili = false, anahtar = false, gizli = false, ozellik = {} }) =>
    `<label class="kp-secenek${gizli ? " kp-secenek-yalin" : ""}" for="${id}"><input type="checkbox" id="${id}" name="${id}" class="${anahtar ? "kp-anahtar" : "kp-kutu"}"${anahtar ? ` role="switch"` : ""}${secili ? " checked" : ""}${oznitelik(ozellik)}><span${gizli ? ' class="kp-gorunmez"' : ""}>${kacir(etiket)}${not ? `<small>${kacir(not)}</small>` : ""}</span></label>`;

// Formun üstündeki ileti; sinif durum sınıfı (kp-kritik, kp-iyi, kp-uyari). Kritik ileti role="alert"
export const formIletisi = (metin, sinif = "kp-kritik") =>
    `<p class="kp-form-ileti ${sinif}" role="${sinif === "kp-kritik" ? "alert" : "status"}"><span class="kp-nokta"></span><span>${kacir(metin)}</span></p>`;

// Sunucudan dönen alan hatası: denetimin altına yazar (metin boşsa kaldırır), aria-invalid ve aria-describedby'ı günceller
export function alanHatasi(denetim, metin) {
    const id   = `${denetim.id}-hata`;
    const alan = denetim.closest(".kp-alan");
    let p = document.getElementById(id);
    const bag = (denetim.getAttribute("aria-describedby") || "").split(" ").filter((b) => b && b !== id);
    if (metin) {
        if (!p) {
            p = Object.assign(document.createElement("p"), { className : "kp-alan-hata", id });
            alan.append(p);
        }
        p.textContent = metin;
        bag.push(id);
        denetim.setAttribute("aria-invalid", "true");
    }
    else {
        p?.remove();
        denetim.removeAttribute("aria-invalid");
    }
    if (bag.length) denetim.setAttribute("aria-describedby", bag.join(" "));
    else denetim.removeAttribute("aria-describedby");
}

// Belgede bir kez: parola "Göster/Gizle"; düzeltilen alanın hatası yazınca kalkar
export function formBagla(kok = document) {
    kok.addEventListener("click", (e) => {
        const d = e.target.closest("[data-kp-goster]");
        if (!d) return;
        const g   = document.getElementById(d.getAttribute("aria-controls"));
        const acik = g.type === "password";
        g.type = acik ? "text" : "password";
        d.textContent = acik ? "Gizle" : "Göster";
    });
    kok.addEventListener("input", (e) => {
        if (e.target.matches?.(".kp-girdi[aria-invalid='true']")) alanHatasi(e.target, "");
    });
}
