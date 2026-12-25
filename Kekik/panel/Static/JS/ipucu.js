// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Bilgi kartı: imleç öğede durunca ya da klavye odağında açılır, öğenin altına (sığmazsa üstüne) yerleşir ===
// Hangi öğenin kart açtığı ve kartın içeriği ürünündür; burada zamanlama, yerleşim, odak ve erişilebilirlik var.

import { ayracli } from "./bicim.js";
import { htmlYaz } from "./stil.js";

const BEKLE  = 250;  // geçerken açılmasın: imleç öğede bu kadar durursa
const fareli = matchMedia("(hover: hover) and (pointer: fine)");

let ayar = null, zamanlayici = 0, sahip = null, fareyle = false, sonX = null, sonY = null;
let klavyeAktif = false, programatikOdak = false, susturulanlar = [];

// Tarayıcının kendi title balonu kartın üstüne binmesin: kart açıkken öğenin ve içindekilerin title'ı saklanır
function titleSustur(oge) {
    titleGeri();
    for (const el of [oge, ...oge.querySelectorAll("[title]")]) {
        const t = el.getAttribute("title");
        if (t == null) continue;
        el.dataset.kpTitle = t;
        el.removeAttribute("title");
        susturulanlar.push(el);
    }
}

function titleGeri() {
    for (const el of susturulanlar) {
        if (el.dataset.kpTitle != null) {
            el.setAttribute("title", el.dataset.kpTitle);
            delete el.dataset.kpTitle;
        }
    }
    susturulanlar = [];
}

// Programla yapılan odak dönüşü (çekmece kapanışı gibi) bilgi kartını açmaz
export function odakBastir(fn) {
    programatikOdak = true;
    try { fn(); }
    finally { programatikOdak = false; }
}

// Fareyle açılan kart imlecin satır bandına göre (altına, sığmazsa üstüne); odakla açılan öğenin görünür kısmına göre yerleşir
function yerlestir(kart, kutu, x, y) {
    const r        = kart.getBoundingClientRect();
    const sol      = Math.min(Math.max(8, (x ?? kutu.left + 24) - 24), Math.max(8, innerWidth - r.width - 8));
    let ustKenar   = Math.max(8, kutu.top);
    let altKenar   = Math.min(innerHeight - 36, kutu.bottom);
    if (y != null) {
        ustKenar = Math.max(kutu.top, y - 12);
        altKenar = Math.min(kutu.bottom, y + 12);
        if (ustKenar > altKenar) ustKenar = altKenar = y;
    }
    let ust = altKenar + 10;
    if (ust + r.height > innerHeight - 36) ust = ustKenar - r.height - 10;
    ust = Math.max(8, Math.min(ust, innerHeight - r.height - 36));
    kart.style.transform = `translate(${Math.round(sol)}px, ${Math.round(ust)}px)`;
}

// Kartı sahibin içeriğiyle doldurur ve yerleştirir; içerik yoksa kart kapanır
function ciz() {
    const html = ayar.icerik(sahip, { fareyle });
    if (!html) return ipucuGizle();
    htmlYaz(ayar.kart, ayracli(html));
    ayar.kart.hidden = false;
    yerlestir(ayar.kart, sahip.getBoundingClientRect(), fareyle ? sonX : null, fareyle ? sonY : null);
}

function goster(oge, x, y) {
    if (!oge.isConnected || ayar.bastir()) return;
    fareyle = x != null;
    sonX    = x ?? null;
    sonY    = y ?? null;
    sahip   = oge;
    titleSustur(oge);
    oge.setAttribute("aria-describedby", ayar.kart.id);
    ciz();
}

export function ipucuGizle() {
    clearTimeout(zamanlayici);
    zamanlayici = 0;
    titleGeri();
    if (ayar) ayar.kart.hidden = true;
    sahip?.removeAttribute("aria-describedby");
    sahip = null;
}

// Sayfa yeniden çizilince kartın öğesi değişir: ürünün bul()'u aynı öğenin yenisini verir, kart ona bağlanıp tazelenir
export function ipucuTazele() {
    if (!sahip || sahip.isConnected) return;
    const yeni = ayar.bul(sahip);
    if (!yeni) return ipucuGizle();
    sahip   = yeni;
    fareyle = !yeni.matches(":focus-visible");
    yeni.setAttribute("aria-describedby", ayar.kart.id);
    titleSustur(yeni);
    ciz();
}

// Açık kartın içeriği değişti (geç gelen veri): yeniden çizilir, konum yeni yüksekliğe göre güncellenir
export function ipucuYenile() {
    if (sahip?.isConnected) ciz();
}

/**
 * Bilgi kartını bağlar (sayfada bir kez).
 * kart:   kartın öğesi (id'li; aria-describedby onu gösterir)
 * hedef:  olaydan kart açacak öğe ya da null
 * icerik: (oge, { fareyle }) → HTML; boşsa kart açılmaz
 * bul:    (eskiOge) → yeniden çizimden sonra aynı öğe ya da null
 * bastir: () → true iken kart açılmaz (açık bir pencere gibi)
 */
export function ipucuBagla({ kart, hedef, icerik, bul = () => null, bastir = () => false }) {
    ayar = { kart, hedef, icerik, bul, bastir };
    document.addEventListener("keydown", () => { klavyeAktif = true; }, true);
    document.addEventListener("pointerdown", () => { klavyeAktif = false; }, true);
    document.addEventListener("pointerover", (e) => {
        if (e.pointerType !== "mouse" || !fareli.matches) return;
        const oge = hedef(e);
        if (oge === sahip) return;
        ipucuGizle();
        if (oge) {
            sonX = e.clientX;
            sonY = e.clientY;
            titleSustur(oge);
            zamanlayici = setTimeout(() => goster(oge, sonX, sonY), BEKLE);
        }
    });
    document.addEventListener("pointermove", (e) => {
        if (e.pointerType !== "mouse" || !zamanlayici || sahip) return;
        sonX = e.clientX;
        sonY = e.clientY;
    }, { passive : true });
    document.addEventListener("pointerleave", ipucuGizle);
    document.addEventListener("focusin", (e) => {
        if (!fareli.matches || !klavyeAktif || programatikOdak) return;
        const oge = e.target.matches?.(":focus-visible") && hedef(e);
        ipucuGizle();
        if (oge) goster(oge);
    });
    document.addEventListener("focusout", ipucuGizle);
    // Kaydırmada fareyle açılan kart kapanır (imleç artık öğede değil); odakla açılan öğeyi izler
    addEventListener("scroll", () => {
        if (!sahip) return;
        if (sahip.matches(":focus-visible")) yerlestir(ayar.kart, sahip.getBoundingClientRect());
        else ipucuGizle();
    }, { passive : true });
}
