// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Komut paleti: diyalog (palet.html.j2), arama eşleşmesi, liste, seçim, klavye (↑ ↓ Enter; Esc diyaloğun kendisi) ve son
//     seçilenler. Öğeler, gruplar, önizleme ve seçimin sonucu ürünün: paletKur({ bloklar, onizle, sec, hazir, ipucu }) ===

import { kacir, ayracli } from "./bicim.js";
import { iskeletSatirlar } from "./bilesen.js";
import { htmlYaz } from "./stil.js";
import { tasmaIzle } from "./tasma.js";

const SON_ANAH = "palet-son";
const SON_SAYI = 5;
const palet    = { sorgu : "", secili : null, liste : [] };
const $        = (id) => document.getElementById(id);
let ayar       = null;

// Türkçe büyük/küçük ve aksan duyarsız karşılaştırma; harf harf dönüştürülür, böylece eşleşmenin yeri asıl metinde de aynı yerdir
export const normal = (s) => [...String(s)].map((c) => c.toLocaleLowerCase("tr").normalize("NFD").replace(/\p{M}/gu, "").replace("ı", "i")[0] || c).join("");

// Sorgu: boşlukla ayrılan her terim öğenin samanlığında (ürünün normal() ile kurduğu aranan metin) geçmeli. Sıra: adın başı, adın
// içi, öbür alanlar; eşit puanda ürünün verdiği sıra
export function ara(ogeler, sorgu) {
    const terimler = normal(sorgu).split(/\s+/).filter(Boolean);
    const sonuc    = [];
    for (const o of ogeler) {
        if (!terimler.every((t) => o.samanlik.includes(t))) continue;
        const ad = normal(o.ad);
        sonuc.push({ o, puan : ad.startsWith(terimler[0] ?? "") ? 0 : terimler.every((t) => ad.includes(t)) ? 1 : 2 });
    }
    return { terimler, ogeler : sonuc.sort((a, b) => a.puan - b.puan).map((s) => s.o) };
}

// Son seçilenler: kimlik listesi, en yeni önce; ürün kimliği kendi öğesine çevirir (artık olmayan düşer)
export function sonlar() {
    try { return JSON.parse(localStorage.getItem(SON_ANAH)) || []; } catch { return []; }
}
function sonaEkle(kimlik) {
    localStorage.setItem(SON_ANAH, JSON.stringify([kimlik, ...sonlar().filter((k) => k !== kimlik)].slice(0, SON_SAYI)));
}

// Ad içindeki eşleşmeler <mark> ile; terimler sıralanmış, çakışanlar birleşir
function isaretle(metin, terimler) {
    const n = normal(metin), parcalar = [];
    for (const t of terimler) for (let i = n.indexOf(t); i >= 0 && t; i = n.indexOf(t, i + t.length)) parcalar.push([i, i + t.length]);
    parcalar.sort((a, b) => a[0] - b[0]);
    let cikti = "", son = 0;
    for (const [bas, bit] of parcalar) {
        if (bit <= son) continue;
        cikti += `${kacir(metin.slice(son, Math.max(son, bas)))}<mark>${kacir(metin.slice(Math.max(son, bas), bit))}</mark>`;
        son = bit;
    }
    return cikti + kacir(metin.slice(son));
}

// Satır kimliği grupla: aynı öğe "Son seçilenler"de ve kendi grubunda iki ayrı satırdır. Öğe: { kimlik, ad, alt, sag, nokta };
// alt yazısı olmayanda ikinci satır, durumu olmayan öğede (sayfa) nokta yok, sütunu boş kalır (ad öbür gruplarla aynı hizada)
const satir = (o, terimler, grup) => `<div class="kp-palet-satir" role="option" id="p-${grup}-${kacir(o.kimlik)}" data-kimlik="${kacir(o.kimlik)}" aria-selected="false">
    ${o.nokta ? `<span class="kp-nokta ${o.nokta}"></span>` : "<span></span>"}<span class="kp-palet-isim"><b>${isaretle(o.ad, terimler)}</b>${o.alt ? `<small>${kacir(o.alt)}</small>` : ""}</span>
    <span class="kp-palet-deger">${kacir(o.sag)}</span></div>`;

function listeCiz() {
    const kutu = $("palet-liste");
    // Liste dip şeridinin altına kayıyorsa alt kenar solar (kp-dikey-solma): son öğe şeritte yarım kesik okunuyordu
    const yaz  = (html) => { htmlYaz(kutu, html); tasmaIzle(kutu); };
    palet.liste = [];
    if (!ayar.hazir()) {
        yaz(`<div class="kp-palet-bos" role="status">${iskeletSatirlar(4)}</div>`);
        palet.secili = null;
        return onizlemeCiz();
    }
    const { terimler, bloklar } = ayar.bloklar(palet.sorgu);
    const dolu = bloklar.filter((b) => b.ogeler.length);
    if (!dolu.length) {
        yaz(`<div class="kp-palet-bos" role="status"><b>“${kacir(palet.sorgu.trim())}” için sonuç yok</b><span>${kacir(ayar.ipucu)}</span></div>`);
        palet.secili = null;
        return onizlemeCiz();
    }
    yaz(ayracli(dolu.map(({ baslik, grup, ogeler }) => `<div class="kp-palet-grup" role="group" aria-label="${kacir(baslik)}"><h3 class="kp-alt-baslik" aria-hidden="true">${kacir(baslik)}</h3>
        ${ogeler.map((o) => { palet.liste.push(`p-${grup}-${o.kimlik}`); return satir(o, terimler, grup); }).join("")}</div>`).join("")));
    if (!palet.liste.includes(palet.secili)) palet.secili = palet.liste[0];
    sec(palet.secili);
}

// Seçili satır: aria-activedescendant girdide, görünür alanda tutulur; önizleme seçili öğenin
function sec(id) {
    palet.secili = id;
    document.querySelectorAll("#palet-liste [aria-selected=true]").forEach((s) => s.setAttribute("aria-selected", "false"));
    const s = id && document.getElementById(id);
    s?.setAttribute("aria-selected", "true");
    s?.scrollIntoView({ block : "nearest" });
    $("palet-girdi").setAttribute("aria-activedescendant", s ? id : "");
    onizlemeCiz();
}

// Önizleme: ürünün içeriği bilgi kartı kutusunda. Seçim yoksa (sonuç yok, yükleniyor) sütun çizilmez, liste tam genişlik
function onizlemeCiz() {
    const s    = palet.secili && document.getElementById(palet.secili);
    const html = s ? ayar.onizle(s.dataset.kimlik) : "";
    htmlYaz($("palet-onizleme"), html ? ayracli(`<div class="kp-ipucu">${html}</div>`) : "");
    $("palet-onizleme").hidden = !html;
}

function secimiAc(kimlik) {
    sonaEkle(kimlik);
    $("palet").close();
    ayar.sec(kimlik);
}

export function paletAc() {
    const d = $("palet");
    if (d.open) return $("palet-girdi").select();
    palet.sorgu = $("palet-girdi").value = "";
    palet.secili = null;
    d.showModal();
    listeCiz();
    $("palet-girdi").focus();
}

// Veri gelince açık palet yerinde tazelenir (sorgu ve seçim korunur); önizlemenin verisi (seri) gelince yalnız önizleme
export function paletTazele() {
    if ($("palet").open) listeCiz();
}
export function paletOnizlemeTazele() {
    if ($("palet").open) onizlemeCiz();
}

// bloklar(sorgu) → { terimler, bloklar: [{ baslik, grup, ogeler }] } (ara() ile); onizle(kimlik) → HTML ya da ""; sec(kimlik):
// Enter ya da tık; hazir() → veri geldi mi (gelmediyse iskelet); ipucu: sonuçsuz aramada ne yazılacağı
export function paletKur(yeni) {
    ayar = yeni;
    const d = $("palet"), girdi = $("palet-girdi");
    $("palet-ac").addEventListener("click", paletAc);
    girdi.addEventListener("input", () => { palet.sorgu = girdi.value; palet.secili = null; listeCiz(); });
    girdi.addEventListener("keydown", (e) => {
        const i = palet.liste.indexOf(palet.secili);
        if (e.key === "ArrowDown" || e.key === "ArrowUp") {
            e.preventDefault();
            if (palet.liste.length) sec(palet.liste[(i + (e.key === "ArrowDown" ? 1 : -1) + palet.liste.length) % palet.liste.length]);
        } else if (e.key === "Enter" && palet.secili) {
            e.preventDefault();
            secimiAc(document.getElementById(palet.secili).dataset.kimlik);
        }
    });
    $("palet-liste").addEventListener("click", (e) => { const s = e.target.closest(".kp-palet-satir"); if (s) secimiAc(s.dataset.kimlik); });
    $("palet-liste").addEventListener("pointermove", (e) => { const s = e.target.closest(".kp-palet-satir"); if (s && s.id !== palet.secili) sec(s.id); });
    // Arka plana tık kapatır (diyaloğun kendisine düşen tık kutunun dışıdır)
    d.addEventListener("click", (e) => { if (e.target === d) d.close(); });
}
