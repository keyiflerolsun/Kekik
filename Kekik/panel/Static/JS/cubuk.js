// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Çubuk grafiği: sabit kategoriler (günün saatleri, haftanın günleri) üstünde sütunlar; birden çok seri üst üste yığılır.
//     Sıralı karşılaştırma (en çok istek alan uç) grafik değil pay satırıdır (payIsareti). Eksen ve boş/iskelet hâli zaman
//     grafiğiyle aynı dilde: sol olukta üst değer ve sıfır, başlıkta özet; imleç, dokunma ya da ←/→ sütunu seçer, başlık o sütunun
//     değerini yazar ===

import { kacir, kisaSayi, modelKaydet, sayi } from "./bicim.js";
import { zamanBos } from "./zaman.js";

const modeller = new Map();
let sayac = 0;

// Eksenin üstü yuvarlak değer: 1, 2, 2,5, 5 × 10^k (en büyük çubuk alanın tepesine yapışmaz, etiket okunur)
function tavan(n) {
    if (n <= 0) return 1;
    const k = 10 ** Math.floor(Math.log10(n));
    return [1, 2, 2.5, 5, 10].find((c) => c * k >= n) * k;
}

const degerYaz = (m, v) => `${sayi(v)}${m.birim ? `\u00a0${m.birim}` : ""}`;

function secimYazisi(m, i) {
    if (i == null) return m.ozet;
    const parca = m.seriler.length === 1 ? degerYaz(m, m.seriler[0].degerler[i]) : m.seriler.map((s) => `${s.ad} ${degerYaz(m, s.degerler[i])}`).join(" · ");
    return `${m.adlar[i]} · ${parca}`;
}

// etiketler: eksendeki kısa kategori adları ("14"); adlar: başlıkta okunan uzun adları ("14.00–15.00", verilmezse etiketler);
// seriler: [{ ad, degerler, sinif }] (sinif durum ya da seri rengi, varsayılan kp-vurgu); etiket: grafiğin erişilebilir adı; birim:
// değerin birimi ("istek"), eksende değil başlıkta yazılır (olukta iki satır oluyordu); ozet: seçimsiz başlık (verilmezse toplam;
// en yoğun kategoriyi ürün kendi diliyle yazar: "en yoğun saat 19.00")
export function cubukGrafigi({ etiketler, adlar = etiketler, seriler, etiket = "", birim = "", ozet = null }) {
    const toplamlar = etiketler.map((_, i) => seriler.reduce((t, s) => t + (s.degerler[i] || 0), 0));
    const toplam    = toplamlar.reduce((a, b) => a + b, 0);
    if (!etiketler.length || !toplam) return zamanBos("Bu aralıkta kayıt yok.");
    const ust  = tavan(Math.max(...toplamlar));
    const id   = `kp-cg${++sayac}`;
    const m    = { etiketler, adlar, seriler, birim, ozet : ozet ?? `toplam ${degerYaz({ birim }, toplam)}` };
    modelKaydet(modeller, id, m);
    // Etiket aralığı: en çok sekiz etiket; darda (container) her ikinci etiket de gizlenir
    const adim = Math.ceil(etiketler.length / 8);
    const sutun = etiketler.map((_, i) => `<div class="kp-cg-sutun">${seriler.map((s) => {
        const v = s.degerler[i] || 0;
        return v ? `<i class="${s.sinif || "kp-vurgu"}" style="height:${((v / ust) * 100).toFixed(2)}%"></i>` : "";
    }).join("")}</div>`).join("");
    const x = etiketler.map((e, i) => (i % adim ? "" : `<span style="grid-column:${i + 1}">${kacir(e)}</span>`)).join("");
    const aciklama = seriler.length > 1
        ? `<div class="kp-dagilim-aciklama" aria-hidden="true">${seriler.map((s) => `<span><span class="kp-nokta ${s.sinif || "kp-vurgu"}"></span>${kacir(s.ad)}</span>`).join("")}</div>` : "";
    const ad = seriler.map((s) => `${s.ad} toplam ${sayi(s.degerler.reduce((a, b) => a + (b || 0), 0))}`).join(", ");
    return `<figure class="kp-cg" id="${id}" tabindex="0" role="group" style="--kp-cg-n:${etiketler.length}"
        aria-label="${kacir(etiket)}: ${kacir(ad)}. Sol ve sağ ok sütun seçer, Esc bırakır">
        <div class="kp-cg-bas"><span data-ozet>${kacir(m.ozet)}</span>${aciklama}</div>
        <div class="kp-cg-alan"><i class="kp-zg-eksen kp-zg-ust">${kisaSayi(ust)}</i><i class="kp-zg-eksen kp-zg-alt">0</i>
            <div class="kp-cg-sutunlar">${sutun}</div></div>
        <div class="kp-cg-x" aria-hidden="true">${x}</div>
        <p class="kp-zg-canli" aria-live="polite"></p></figure>`;
}

// Yükleniyor: grafiğin boyunda düz yüzey, başlığın yerinde kısa parça
export const cubukIskelet = () => `<figure class="kp-cg kp-iskelet" aria-busy="true" aria-label="Yükleniyor"><div class="kp-cg-bas"><i class="kp-isk-parca kp-zg-isk-deger"></i></div>
    <div class="kp-cg-alan"><i class="kp-isk-parca kp-zg-isk-alan"></i></div><div class="kp-cg-x"></div></figure>`;

function sec(fig, i) {
    const m = modeller.get(fig.id);
    if (!m) return;
    fig.dataset.secili = i ?? "";
    fig.querySelectorAll(".kp-cg-sutun").forEach((s, j) => s.classList.toggle("kp-secili", j === i));
    fig.classList.toggle("kp-imlecli", i != null);
    const yazi = secimYazisi(m, i);
    fig.querySelector("[data-ozet]").textContent = yazi;
    if (i != null) fig.querySelector(".kp-zg-canli").textContent = yazi;
}

const sutunAl = (fig, e) => {
    const r = fig.querySelector(".kp-cg-sutunlar").getBoundingClientRect(), n = modeller.get(fig.id).etiketler.length;
    return Math.min(Math.max(Math.floor(((e.clientX - r.left) / r.width) * n), 0), n - 1);
};

// Belgede bir kez: imleç ve dokunma sütun seçer (dokunmada seçim kalır, dışarı dokununca bırakılır), ←/→ gezer, Esc bırakır
export function cubukBaglan() {
    const fig = (e) => { const f = e.target?.closest?.(".kp-cg[id]"); return f && modeller.has(f.id) ? f : null; };
    const alanda = (e) => e.target?.closest?.(".kp-cg-alan");
    document.addEventListener("pointermove", (e) => {
        const f = fig(e);
        if (f && e.pointerType === "mouse" && alanda(e)) sec(f, sutunAl(f, e));
    });
    document.addEventListener("pointerdown", (e) => {
        const f = fig(e);
        if (f && alanda(e)) return sec(f, sutunAl(f, e));
        document.querySelectorAll(".kp-cg.kp-imlecli").forEach((g) => g !== f && sec(g, null));
    });
    document.addEventListener("pointerout", (e) => {
        const f = fig(e);
        if (f && e.pointerType === "mouse" && !f.contains(e.relatedTarget) && document.activeElement !== f) sec(f, null);
    });
    document.addEventListener("keydown", (e) => {
        const f = fig(e);
        if (!f || e.ctrlKey || e.metaKey || e.altKey) return;
        const n = modeller.get(f.id).etiketler.length, simdi = f.dataset.secili === "" || f.dataset.secili == null ? null : +f.dataset.secili;
        if (e.key === "Escape" && simdi != null) { e.preventDefault(); e.stopPropagation(); return sec(f, null); }
        if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
        e.preventDefault();
        e.stopPropagation();
        const i = simdi == null ? (e.key === "ArrowLeft" ? n - 1 : 0) : simdi + (e.key === "ArrowLeft" ? -1 : 1);
        sec(f, Math.min(Math.max(i, 0), n - 1));
    }, true);
    document.addEventListener("focusout", (e) => { const f = fig(e); if (f && !f.contains(e.relatedTarget)) sec(f, null); });
}
