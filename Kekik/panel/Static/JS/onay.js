// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Pencere: yerel <dialog> (sayfanın gerisi etkisiz, Tab pencerede döner). İki biçimi var: onay sorusu (geri alınamaz ya da etkisi
//     büyük eylemden önce tek soru; Esc, perde ve Vazgeç hayır döner) ve içerik penceresi (kısa form, bir kez gösterilen bilgi).
//     Kapanınca odak açan denetime geri gelir; onay açık içerik penceresinin üstünde de açılır ===

import { kacir } from "./bicim.js";
import { cekmeceDugmesi, kimlikSatiri, surukleKapat } from "./cekmece.js";
import { odakBastir } from "./ipucu.js";
import { TELEFON } from "./kirilim.js";

let onay = null, coz = null, donus = null;

// Kapatma yolları: Esc ve perde. Perdede sayılması için basış da orada başlar: girdide seçilen yazı perdede bırakılınca pencere
// kapanıp yazılanı siliyordu. Pencerenin iç kabı onu doldurur, hedefi pencerenin kendisi olan basış yalnız perdeye düşer
function kapatmaYollari(pencere, kapat) {
    let perdede = false;
    pencere.addEventListener("pointerdown", (e) => { perdede = e.target === pencere; });
    pencere.addEventListener("click", (e) => { if (perdede && e.target === pencere) kapat(); });
    pencere.addEventListener("cancel", (e) => {
        if (e.target !== pencere) return;
        e.preventDefault();
        kapat();
    });
    // Esc pencerede kalır: altta açık çekmecenin kapatma dinleyicisine geçmez
    pencere.addEventListener("keydown", (e) => { if (e.key === "Escape") e.stopPropagation(); });
}

function onayKur() {
    onay = document.createElement("dialog");
    onay.className = "kp-onay";
    onay.setAttribute("aria-labelledby", "kp-onay-baslik");
    onay.setAttribute("aria-describedby", "kp-onay-metin");
    onay.innerHTML = `<div class="kp-onay-ic"><h2 id="kp-onay-baslik"></h2><p id="kp-onay-metin"></p>
        <div class="kp-eylemler"><button type="button" class="kp-ikincil" data-kp-onay="0"></button><button type="button" class="kp-birincil" data-kp-onay="1"></button></div></div>`;
    onay.addEventListener("click", (e) => {
        const d = e.target.closest("[data-kp-onay]");
        if (d) bitir(d.dataset.kpOnay === "1");
    });
    kapatmaYollari(onay, () => bitir(false));
    document.body.append(onay);
}

function bitir(sonuc) {
    if (!coz) return;
    const c = coz;
    coz = null;
    onay.close();
    if (donus?.isConnected) odakBastir(() => donus.focus({ preventScroll : true }));
    c(sonuc);
}

// Promise<boolean>. yikici: birincil kırmızı ve ilk odak Vazgeç'te (Enter yanlışlıkla silmez); değilse ilk odak eylemde
export function onayIste({ baslik, metin = "", eylem = "Onayla", vazgec = "Vazgeç", yikici = false }) {
    if (!onay) onayKur();
    bitir(false);
    donus = document.activeElement;
    const [hayir, evet] = onay.querySelectorAll("[data-kp-onay]");
    onay.querySelector("h2").textContent = baslik;
    onay.querySelector("p").textContent  = metin;
    onay.querySelector("p").hidden       = !metin;
    hayir.textContent = vazgec;
    evet.textContent  = eylem;
    evet.classList.toggle("kp-yikici", yikici);
    onay.showModal();
    (yikici ? hayir : evet).focus();
    return new Promise((r) => { coz = r; });
}

let pencere = null, pencereDonus = null, kapatan = null;

// Telefonda klavye açılınca pencere görünür alana sığar: yerleşim klavyeyle küçülmez, alttaki eylemler klavyenin arkasında kalıyordu.
// Yakınlaştırma da görünür alanı küçültür, o sayılmaz
function gorunurAlan() {
    const { scale, height, offsetTop } = visualViewport;
    const klavye = scale < 1.01 && document.documentElement.clientHeight - height > 100;
    pencere.style.setProperty("--kp-p-ust", klavye ? `${offsetTop}px` : "");
    pencere.style.setProperty("--kp-p-boy", klavye ? `${height}px` : "");
    if (klavye && pencere.contains(document.activeElement)) document.activeElement.scrollIntoView({ block : "nearest" });
}

function pencereKur() {
    pencere = document.createElement("dialog");
    pencere.setAttribute("aria-labelledby", "kp-pencere-baslik");
    pencere.innerHTML = '<div class="kp-p-ic"></div>';
    pencere.addEventListener("click", (e) => { if (e.target.closest("[data-kp-kapat]")) kapatan(); });
    kapatmaYollari(pencere, () => kapatan());
    // Telefonda alttan açılan büyük pencere çekmece gibi baştan aşağı sürüklenerek de kapanır
    surukleKapat(pencere, {
        sart  : () => TELEFON.matches && !pencere.classList.contains("kp-pencere-kucuk"),
        kapat : () => kapatan(),
        ortu  : (pay) => pencere.style.setProperty("--kp-p-ortu", pay),
    });
    document.body.append(pencere);
}

export function pencereKapat() {
    if (!pencereDonus) return;
    const donus  = pencereDonus;
    pencereDonus = null;
    for (const olay of ["resize", "scroll"]) visualViewport.removeEventListener(olay, gorunurAlan);
    odakBastir(() => {
        pencere.close();
        // Bir kez gösterilen bilgi kapanan pencerenin içinde kalmaz
        pencere.querySelector(".kp-p-ic").replaceChildren();
        donus()?.focus({ preventScroll : true });
    });
}

// Baş: konum satırı (iz) varsa üstte, düğmeler onun sağında; yoksa düğmeler ad satırının sağında. Kopukluk çipi boş gelir, ürün akış
// koptuğunda doldurur
function pencereBasi({ iz, gez, durum, baslik, alt }) {
    const ad       = kimlikSatiri({ id : "kp-pencere", durum, baslik });
    const simge    = '<i class="fa-solid fa-xmark" aria-hidden="true"></i>';
    const kapat    = cekmeceDugmesi({ etiket : "Kapat", ic : simge, ozellik : 'data-kp-kapat data-odak="kapat"' });
    const dugmeler = `<div class="kp-c-gez">${gez}${kapat}</div>`;
    return `<header class="kp-p-bas"><span class="kp-c-tutamak" aria-hidden="true"></span>${
        iz ? `<nav class="kp-c-iz" aria-label="Konum">${iz}</nav>${dugmeler}${ad}` : ad + dugmeler}${
        alt ? `<p class="kp-p-alt">${kacir(alt)}</p>` : ""}<div class="kp-c-kopuk" role="status"></div></header>`;
}

// boy pencerenin enidir ve içerikten ölçülmez: "kucuk" 480 (tek ayar, bir kez gösterilen bilgi, kısa künye), "orta" 600 (form), "genis"
// 960 (iki sütun). Küçük pencere telefonda da ortadadır, ötekiler alttan açılır. govde ve eylem HTML; eylem dipte sabittir, gönderen
// düğme formu `form` özniteliğiyle söyler. iz ve gez cekmeceBasi'ndeki gibi (HTML; kapat düğmesini pencere ekler), kisayol dibin solunda.
// kapat: ürünün kapatma yolu (adres, geçmiş), sonunda pencereKapat'ı çağırır; verilmezse pencere kendisi kapanır. donus: kapanınca
// odaklanacak öğeyi bulan işlev, verilmezse açan öğe. Açık pencerede yeniden çağrılırsa içerik değişir: odak aynı denetimde
// (data-odak) kalır, dönüşü ilk açandadır; üstte başka pencere (palet, onay) varsa odağı almaz
export function pencereAc({
    boy = "kucuk", iz = "", gez = "", baslik, alt = "", durum = null, govde, eylem = "", kisayol = "", kapat = pencereKapat, donus : bul = null,
}) {
    if (!pencere) pencereKur();
    const odak        = document.activeElement?.closest?.(".kp-pencere [data-odak]")?.dataset.odak;
    kapatan           = kapat;
    pencere.className = `kp-onay kp-pencere kp-pencere-${boy}`;
    pencere.querySelector(".kp-p-ic").innerHTML = `${pencereBasi({ iz, gez, durum, baslik, alt })}<div class="kp-p-govde">${govde}</div>${
        eylem || kisayol ? `<footer class="kp-p-dip kp-eylemler">${kisayol ? `<span class="kp-p-kisayol">${kisayol}</span>` : ""}${eylem}</footer>` : ""}`;
    if (!pencereDonus) {
        const acan   = document.activeElement;
        pencereDonus = bul ?? (() => (acan?.isConnected ? acan : null));
        pencere.showModal();
        for (const olay of ["resize", "scroll"]) visualViewport.addEventListener(olay, gorunurAlan);
        gorunurAlan();
    }
    // Odak başlıkta: ekran okuyucu başlığı okur, telefonda klavye kendiliğinden açılmaz, Tab ilk denetime geçer
    if (document.activeElement?.closest?.("dialog[open]:not(.kp-pencere)")) return;
    const ayni = odak && pencere.querySelector(`[data-odak="${CSS.escape(odak)}"]:not(:disabled)`);
    (ayni || pencere.querySelector("h2")).focus({ preventScroll : true });
}
