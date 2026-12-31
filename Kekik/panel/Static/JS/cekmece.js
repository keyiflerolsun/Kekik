// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Çekmece: kaydın yan paneli. Kabuk (aç, kapat, perde, odak, telefonda sürükleme) ve başın, bölümün, dibin HTML'i ===

import { kacir } from "./bicim.js";
import { ipucuGizle, odakBastir } from "./ipucu.js";
import { DAR } from "./kirilim.js";

// Telefonda aşağı bu kadar sürüklenince kapanır (px)
const KAPAT_PX = 90;

// Baştan aşağı sürükleme: panel parmağı izler, bırakınca kapanır ya da yerine döner. sart: o an sürüklenebilir mi; ortu: örtünün
// opaklığını yazar (0–1, bırakınca ""): panelin ne kadar kapandığını arka plan da söyler
export function surukleKapat(kok, { sart, kapat, ortu }) {
    kok.addEventListener("pointerdown", (e) => {
        if (!sart() || !e.isPrimary || !e.target.closest("header") || e.target.closest("a, button")) return;
        const y0 = e.clientY;
        let fark = 0;
        const izle = (m) => {
            fark = m.clientY - y0;
            if (Math.abs(fark) < 4) return;
            kok.classList.add("kp-suruklen");
            kok.style.transform = `translateY(${Math.max(fark, 0)}px)`;
            ortu(String(1 - Math.min(Math.max(fark, 0) / kok.offsetHeight, 1)));
        };
        const birak = () => {
            removeEventListener("pointermove", izle);
            kok.classList.remove("kp-suruklen");
            kok.style.transform = "";
            ortu("");
            if (fark > KAPAT_PX) kapat();
        };
        addEventListener("pointermove", izle);
        addEventListener("pointerup", birak, { once : true });
        addEventListener("pointercancel", birak, { once : true });
    });
}

// kok: cekmece makrosunun aside'ı; kapat: ürünün kapatma yolu (adres, geçmiş). Perde, [data-kp-kapat] ve aşağı sürükleme onu
// çağırır. Açıkken Tab çekmecede döner (son denetimden ilke)
export function cekmeceKabugu(kok, { kapat }) {
    const perde  = document.getElementById(`${kok.id}-perde`);
    const acikMi = () => kok.classList.contains("kp-acik");
    perde.addEventListener("click", kapat);
    kok.addEventListener("click", (e) => {
        if (e.target.closest("[data-kp-kapat]")) kapat();
    });
    document.addEventListener("keydown", (e) => {
        // Üstte açık pencere (onay) varsa Tab onundur
        if (e.key !== "Tab" || !acikMi() || document.querySelector(":modal")) return;
        // Form denetimleri de sayılır: son öğesi girdi olan çekmecede Tab sayfaya kaçıyordu
        const odaklar = [...kok.querySelectorAll("a[href], :is(button, input:not([type='hidden']), select, textarea):not(:disabled), [tabindex='0']")];
        if (!odaklar.length) return;
        const [ilk, son] = [odaklar[0], odaklar.at(-1)];
        if (!kok.contains(document.activeElement)) { e.preventDefault(); ilk.focus(); }
        else if (e.shiftKey && document.activeElement === ilk) { e.preventDefault(); son.focus(); }
        else if (!e.shiftKey && document.activeElement === son) { e.preventDefault(); ilk.focus(); }
    });
    surukleKapat(kok, { sart : () => DAR.matches, kapat, ortu : (pay) => { perde.style.opacity = pay; } });
    return {
        acikMi,
        // Odak başlıkta: halka yok, ekran okuyucu başlığı okur, Tab ilk denetime geçer
        ac() {
            if (acikMi()) return;
            kok.classList.add("kp-acik");
            kok.removeAttribute("inert");
            perde.hidden = false;
            document.body.classList.add("kp-cekmece-acik");
            document.getElementById(`${kok.id}-baslik`)?.focus({ preventScroll : true });
        },
        // donus: kapanınca odaklanacak öğeyi bulan işlev (açan satır); halka yalnız klavyeyle gelinmişse görünür
        kapat(donus) {
            if (!acikMi()) return;
            kok.classList.remove("kp-acik");
            kok.setAttribute("inert", "");
            perde.hidden = true;
            document.body.classList.remove("kp-cekmece-acik");
            ipucuGizle();
            if (donus) odakBastir(() => donus()?.focus({ preventScroll : true }));
        },
    };
}

// Kare düğme (gezinti, kapat); ic ürünün ikonu, ozellik ek öznitelikler
export const cekmeceDugmesi = ({ etiket, ic, ozellik = "" }) =>
    `<button type="button" class="kp-simge-dugme" aria-label="${kacir(etiket)}" title="${kacir(etiket)}" ${ozellik}>${ic}</button>`;

// Ad satırı: durum noktası, başlık ve yanında durum yazısı; pencerenin başı da bunu çizer
export const kimlikSatiri = ({ id, durum = null, baslik }) => `<div class="kp-c-kimlik">${durum ? `<span class="kp-nokta ${durum.sinif}${durum.nabiz ? " kp-nabiz" : ""}"></span>` : ""}<h2 id="${id}-baslik" tabindex="-1" data-odak="baslik">${kacir(baslik)}</h2>${durum?.yazi ? `<span class="kp-durum ${durum.sinif}">${kacir(durum.yazi)}</span>` : ""}</div>`;

// Baş: kırıntı (iz, HTML) ve sağda gezinti/kapat düğmeleri (gez, HTML); durum noktası, ad ve adın yanında durum yazısı (durum: { sinif,
// yazi, nabiz }). Yazı satır içi durum dilinde (kp-durum: iyi sessiz, uyarı ve kritik renkli): noktalı rozet baştaki noktayla aynı
// durumu ikinci kez işaretliyordu; altında tür/çalışma süresi (alt) ve eylemler (eylem, HTML: kp-birincil ya da kp-ikincil, simge + yazı). alt yoksa
// eylem ad satırının sağında, telefonda gezinti düğmelerinin yanında simge düğmesi (tek düğme kendi satırında kör boşluk
// bırakıyordu). Kopukluk çipi boş
// gelir, ürün akış koptuğunda doldurur
export const cekmeceBasi = ({ id = "cekmece", iz = "", gez = "", durum = null, baslik, alt = "", eylem = "" }) => `<header class="kp-c-bas">
    <span class="kp-c-tutamak" aria-hidden="true"></span>
    <div class="kp-c-ust">${iz ? `<nav class="kp-c-iz" aria-label="Konum">${iz}</nav>` : ""}<div class="kp-c-gez">${gez}</div></div>
    ${kimlikSatiri({ id, durum, baslik })}
    ${eylem && !alt ? `<div class="kp-c-eylem kp-c-eylem-bas">${eylem}</div>` : ""}
    ${alt ? `<div class="kp-c-alt"><span>${kacir(alt)}</span>${eylem ? `<div class="kp-c-eylem">${eylem}</div>` : ""}</div>` : ""}
    <div class="kp-c-kopuk" role="status"></div>
</header>`;

// Bölüm: başlık (düz metin), sağında seçici ya da düğme (sag, HTML), içerik (HTML). İçerik boşsa bölüm çizilmez
export const cekmeceBolum = (baslik, ic, { sag = "", sinif = "" } = {}) => (ic
    ? `<section class="kp-c-bolum${sinif ? ` ${sinif}` : ""}"><div class="kp-c-bolum-bas"><h3>${kacir(baslik)}</h3>${sag}</div>${ic}</section>` : "");

// Tanım listesi: [[ad, değer HTML]]; boş değerli satır çizilmez, hepsi boşsa liste de
export function cekmeceTanim(satirlar) {
    const dolu = satirlar.filter(([, d]) => d != null && d !== "");
    return dolu.length ? `<dl class="kp-c-tanim">${dolu.map(([a, d]) => `<dt>${kacir(a)}</dt><dd>${d}</dd>`).join("")}</dl>` : "";
}

// Ham veri bloğu: metin kaçışlanır; boşsa çizilmez
export const cekmeceKod = (metin) => (metin ? `<pre class="kp-c-kod">${kacir(metin)}</pre>` : "");

// Dip: solda durum (boş olabilir), sağda kısayollar (HTML, <kbd>); dar ekranda kısayollar gizlenir, durum boşsa dip de
export const cekmeceDibi = (sol, kisayol = "") => `<footer class="kp-c-dip"><span>${sol}</span><span>${kisayol}</span></footer>`;

// Bölüm hatası: başlık, sakin cümle ve yeniden deneme düğmesi (eylem: düğmenin öznitelikleri, ürün olayını bağlar); ayrinti (ham
// hata) yalnız title'da
export const cekmeceHata = ({ baslik, metin, eylem = "", ayrinti = "" }) =>
    `<div class="kp-c-hata" role="status"${ayrinti ? ` title="${kacir(ayrinti)}"` : ""}><strong>${kacir(baslik)}</strong><p>${kacir(metin)}</p>${eylem ? `<button type="button" class="kp-ikincil" ${eylem}>Yeniden dene</button>` : ""}</div>`;
