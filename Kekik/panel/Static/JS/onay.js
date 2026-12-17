// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Onay penceresi: geri alınamaz ya da etkisi büyük eylemden önce tek soru. Yerel <dialog> (sayfanın gerisi etkisiz, Tab
//     pencerede döner); Esc, perde ve Vazgeç hayır döner, odak açan denetime geri gelir ===

import { odakBastir } from "./ipucu.js";

let pencere = null, coz = null, donus = null;

function kur() {
    pencere = document.createElement("dialog");
    pencere.className = "kp-onay";
    pencere.setAttribute("aria-labelledby", "kp-onay-baslik");
    pencere.setAttribute("aria-describedby", "kp-onay-metin");
    pencere.innerHTML = `<div class="kp-onay-ic"><h2 id="kp-onay-baslik"></h2><p id="kp-onay-metin"></p>
        <div class="kp-eylemler"><button type="button" class="kp-ikincil" data-kp-onay="0"></button><button type="button" class="kp-birincil" data-kp-onay="1"></button></div></div>`;
    // İç kap pencereyi doldurur: hedefi pencerenin kendisi olan tık yalnız perdeye düşer
    pencere.addEventListener("click", (e) => {
        const d = e.target.closest("[data-kp-onay]");
        if (d) bitir(d.dataset.kpOnay === "1");
        else if (e.target === pencere) bitir(false);
    });
    pencere.addEventListener("cancel", (e) => { e.preventDefault(); bitir(false); });
    // Esc pencerede kalır: altta açık çekmecenin kapatma dinleyicisine geçmez
    pencere.addEventListener("keydown", (e) => { if (e.key === "Escape") e.stopPropagation(); });
    document.body.append(pencere);
}

function bitir(sonuc) {
    if (!coz) return;
    const c = coz;
    coz = null;
    pencere.close();
    if (donus?.isConnected) odakBastir(() => donus.focus({ preventScroll : true }));
    c(sonuc);
}

// Promise<boolean>. yikici: birincil kırmızı ve ilk odak Vazgeç'te (Enter yanlışlıkla silmez); değilse ilk odak eylemde
export function onayIste({ baslik, metin = "", eylem = "Onayla", vazgec = "Vazgeç", yikici = false }) {
    if (!pencere) kur();
    bitir(false);
    donus = document.activeElement;
    const [hayir, evet] = pencere.querySelectorAll("[data-kp-onay]");
    pencere.querySelector("h2").textContent = baslik;
    pencere.querySelector("p").textContent  = metin;
    pencere.querySelector("p").hidden       = !metin;
    hayir.textContent = vazgec;
    evet.textContent  = eylem;
    evet.classList.toggle("kp-yikici", yikici);
    pencere.showModal();
    (yikici ? hayir : evet).focus();
    return new Promise((r) => { coz = r; });
}
