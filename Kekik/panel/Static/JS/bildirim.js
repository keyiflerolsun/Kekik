// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Bildirim: eylemin sonucu köşede kısa satır (kaydedildi, silindi, olmadı). Kendiliğinden kapanır; imleç ya da odak üstündeyken
//     bekler; en çok üç satır, yenisi eskisini iter. Kritik bildirim ekran okuyucuya hemen okunur (role="alert") ===

import { kacir } from "./bicim.js";

const EN_COK = 3;
let kap = null;

function kapKur() {
    kap = document.createElement("section");
    kap.className = "kp-bildirimler";
    kap.setAttribute("aria-label", "Bildirimler");
    kap.setAttribute("aria-live", "polite");
    document.body.append(kap);
}

function kaldir(el) {
    if (!el.isConnected || el.classList.contains("kp-gidiyor")) return;
    el.classList.add("kp-gidiyor");
    // Hareket azaltılmışsa geçiş olayı gelmez: süre dolunca kaldırılır
    setTimeout(() => el.remove(), 180);
}

// sinif: kp-iyi, kp-uyari, kp-kritik, kp-gri; sure ms (kritik 8 sn, öbürleri 4 sn). Kapatan işlevi döner
export function bildir(metin, { sinif = "kp-iyi", sure = sinif === "kp-kritik" ? 8000 : 4000 } = {}) {
    if (!kap) kapKur();
    const el = document.createElement("div");
    el.className = `kp-bildirim ${sinif}`;
    if (sinif === "kp-kritik") el.setAttribute("role", "alert");
    el.innerHTML = `<span class="kp-nokta"></span><span class="kp-bildirim-metin">${kacir(metin)}</span><button type="button" class="kp-bildirim-kapat" aria-label="Bildirimi kapat">×</button>`;
    // İmleç ve odak ayrı ayrı bekletir: ikisi de çekilmeden süre işlemez
    let kalan = sure, bas = 0, zaman = 0, bekleten = 0;
    const basla = () => {
        if (bekleten > 0 && --bekleten > 0) return;
        bas   = performance.now();
        zaman = setTimeout(() => kaldir(el), kalan);
    };
    const dur = () => {
        if (bekleten++) return;
        clearTimeout(zaman);
        kalan -= performance.now() - bas;
    };
    el.addEventListener("mouseenter", dur);
    el.addEventListener("mouseleave", basla);
    el.addEventListener("focusin", dur);
    el.addEventListener("focusout", (e) => { if (!el.contains(e.relatedTarget)) basla(); });
    el.querySelector("button").addEventListener("click", () => kaldir(el));
    // Bölge ilk kez kurulduysa satır bir kare sonra girer: canlı bölgeye eklenen ilk içerik de okunur
    requestAnimationFrame(() => {
        kap.append(el);
        const fazla = [...kap.children].filter((c) => !c.classList.contains("kp-gidiyor")).slice(0, -EN_COK);
        fazla.forEach(kaldir);
        basla();
    });
    return () => kaldir(el);
}
