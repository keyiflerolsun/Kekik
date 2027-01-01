// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Çubuk grafiği: sabit kategoriler (günün saatleri, haftanın günleri) üstünde sütunlar; birden çok seri üst üste yığılır.
//     Sıralı karşılaştırma (en çok istek alan uç) grafik değil pay satırıdır (payIsareti). Eksen ve boş/iskelet hâli zaman
//     grafiğiyle aynı dilde: sol olukta üst değer ve sıfır, başlıkta özet; imleç, dokunma ya da ←/→ sütunu seçer, başlık o sütunun
//     değerini yazar ===

import { kacir, kisaSayi, sayi } from "./bicim.js";
import { zamanBos } from "./zaman.js";

// Eksenin üstü yuvarlak değer: 1, 1,5, 2, 2,5, 5 × 10^k (en büyük çubuk alanın tepesine yapışmaz, etiket okunur). 1,5 olmadan 12'lik
// dizi 20'lik eksenin yarısında kalırdı
function tavan(n) {
    if (n <= 0) return 1;
    const k = 10 ** Math.floor(Math.log10(n));
    return [1, 1.5, 2, 2.5, 5, 10].find((c) => c * k >= n) * k;
}

// Değeri olan parça en az 2 px görünür: alanın (140 px) yüzdesi. Yığında parçanın üstünden 1 px komşusuyla arasına gider
const EN_AZ_PAY = 1.43, EN_AZ_YIGIN = 2.15;

// etiketler: eksendeki kısa kategori adları ("14"); adlar: başlıkta okunan uzun adları ("14.00–15.00", verilmezse etiketler);
// seriler: [{ ad, degerler, sinif }] (sinif durum ya da seri rengi, varsayılan kp-seri); etiket: grafiğin erişilebilir adı; birim:
// değerin birimi ("istek"), eksende değil başlıkta yazılır (olukta iki satır olurdu); ozet: seçimsiz başlık (verilmezse toplam;
// en yoğun kategoriyi ürün kendi diliyle yazar: "en yoğun saat 19.00"); sinir: aşılmaması gereken değer (günlük kota): eksen yuvarlanmaz,
// sınırda ya da onu aşan en yüksek sütunda biter, sınır her iki hâlde aynı kesikli çizgi ve sayısıyla durur; sinirAdi: çizginin
// açıklamadaki adı ("günlük sınır"); sondan: etiketler son sütundan geriye
// sayılır, son sütun ("Bugün") hep etiketlidir; kayitsiz: baştan kaç sütunun kaydı yok: değerleri okunmaz, alanları taralı durur ve
// okununca 0 yerine kayitsizYazi yazar (sıfır ile kaydı olmayan gün ayrılır)
export function cubukGrafigi({
    etiketler, adlar = etiketler, seriler: tumu, etiket = "", birim = "", ozet = null, sinir = null, sinirAdi = "", sondan = false,
    kayitsiz = 0, kayitsizYazi = "kayıt yok",
}) {
    const seriler   = kayitsiz ? tumu.map((s) => ({ ...s, degerler : s.degerler.map((v, i) => (i < kayitsiz ? 0 : v)) })) : tumu;
    const toplamlar = etiketler.map((_, i) => seriler.reduce((t, s) => t + (s.degerler[i] || 0), 0));
    const toplam    = toplamlar.reduce((a, b) => a + b, 0);
    if (!etiketler.length || !toplam) return zamanBos("Bu aralıkta kayıt yok.");
    const tepe = Math.max(...toplamlar);
    const ust  = sinir ? Math.max(sinir, tepe) : tavan(tepe);
    const yaz  = (v) => `${sayi(v)}${birim ? `\u00a0${birim}` : ""}`;
    const bas  = kacir(ozet ?? `toplam ${yaz(toplam)}`);
    // Etiket aralığı: en çok sekiz etiket; dörtten çoksa darda (container) her ikincisi de gizlenir
    const adim = Math.ceil(etiketler.length / 8);
    const enAz = seriler.length > 1 ? EN_AZ_YIGIN : EN_AZ_PAY;
    // Sütun SVG'dir, boyu öznitelikle verilir: satır içi stil kapalı ve betiksiz sayfada da çizilir. Seçilince başlığa geçecek yazı
    // sütunun kendisindedir (data-yazi)
    const sutun = etiketler.map((_, i) => {
        let dip = 100;
        const parca = seriler.map((s) => {
            const v = s.degerler[i] || 0;
            if (!v) return "";
            const pay = Math.max(enAz, (v / ust) * 100);
            dip -= pay;
            return `<rect class="${s.sinif || "kp-seri"}" y="${dip.toFixed(2)}%" width="100%" height="${pay.toFixed(2)}%"/>`;
        }).join("");
        const yazi = i < kayitsiz ? kayitsizYazi : seriler.length === 1 ? yaz(seriler[0].degerler[i] || 0) : seriler.map((s) => `${s.ad} ${yaz(s.degerler[i] || 0)}`).join(" · ");
        return `<svg class="kp-cg-sutun" data-yazi="${kacir(adlar[i])} · ${kacir(yazi)}">${parca}</svg>`;
    }).join("");
    const x = etiketler.map((e, i) => {
        const sira = sondan ? etiketler.length - 1 - i : i;
        const sinif = sondan && !sira ? "kp-cg-son" : etiketler.length > 4 && (sira / adim) % 2 ? "kp-cg-ara" : "";
        return sira % adim ? "<span></span>" : `<span${sinif ? ` class="${sinif}"` : ""}>${kacir(e)}</span>`;
    }).join("");
    // Sınır kendi çizgisi ve sayısıyla durur; eksenin üstündeyse üst çizginin yerine geçer (kp-sinirda). Uçtaki eksen sayısına değecekse
    // o sayı yazılmaz
    const pay   = sinir ? (sinir / ust) * 100 : null;
    const eksen = (sinif, v, bos) => (bos ? "" : `<i class="kp-zg-eksen ${sinif}">${v}</i>`);
    const cizgi = pay == null ? "" : `<svg class="kp-cg-sinir" aria-hidden="true"><line x2="100%" y1="${(100 - pay).toFixed(2)}%" y2="${(100 - pay).toFixed(2)}%"/>`
        + `<text x="-6" y="${(100 - pay).toFixed(2)}%" dy="0.35em">${kisaSayi(sinir)}</text></svg>`;
    const adlari = [
        ...(seriler.length > 1 ? seriler.map((s) => `<span><span class="kp-nokta ${s.sinif || "kp-seri"}"></span>${kacir(s.ad)}</span>`) : []),
        ...(sinir && sinirAdi ? [`<span><span class="kp-cg-sinir-im"></span>${kacir(sinirAdi)}</span>`] : []),
    ].join("");
    const aciklama = adlari && `<div class="kp-dagilim-aciklama" aria-hidden="true">${adlari}</div>`;
    const siniri   = sinir && sinirAdi ? `, ${sinirAdi} ${sayi(sinir)}` : "";
    const bosluk   = kayitsiz ? `, ${adlar[0]}${kayitsiz > 1 ? `–${adlar[kayitsiz - 1]}` : ""} ${kayitsizYazi}` : "";
    // Genişlik öznitelikle verilir (satır içi stil kapalı sayfa); yazı sığmayınca CSS'te alt satıra iner ve kırpılır
    const tarali   = kayitsiz ? `<svg class="kp-cg-kayitsiz" aria-hidden="true"><foreignObject width="${((kayitsiz / etiketler.length) * 100).toFixed(2)}%" height="100%">`
        + `<div><span>${kacir(kayitsizYazi)}</span></div></foreignObject></svg>` : "";
    const ad = seriler.map((s) => `${s.ad} toplam ${sayi(s.degerler.reduce((a, b) => a + (b || 0), 0))}`).join(", ");
    return [
        `<figure class="kp-cg" tabindex="0" role="group" aria-label="${kacir(etiket)}: ${kacir(ad + siniri + bosluk)}. Sol ve sağ ok sütun seçer, Esc bırakır">`,
        `<div class="kp-cg-bas"><span data-ozet="${bas}">${bas}</span>${aciklama}</div>`,
        `<div class="kp-cg-alan${sinir === ust ? " kp-sinirda" : ""}">${eksen("kp-zg-ust", kisaSayi(ust), pay > 85)}${eksen("kp-zg-alt", 0, pay != null && pay < 15)}`,
        `${tarali}<div class="kp-cg-sutunlar" aria-hidden="true">${sutun}</div>${cizgi}</div>`,
        `<div class="kp-cg-x" aria-hidden="true">${x}</div><p class="kp-zg-canli" aria-live="polite"></p></figure>`,
    ].join("");
}

// Yükleniyor: grafiğin boyunda düz yüzey, başlığın yerinde kısa parça
export const cubukIskelet = () => `<figure class="kp-cg kp-iskelet" aria-busy="true" aria-label="Yükleniyor"><div class="kp-cg-bas"><i class="kp-isk-parca kp-zg-isk-deger"></i></div>
    <div class="kp-cg-alan"><i class="kp-isk-parca kp-zg-isk-alan"></i></div><div class="kp-cg-x"></div></figure>`;

const sutunlar = (fig) => fig.querySelectorAll(".kp-cg-sutun");

function sec(fig, i) {
    const ozet = fig.querySelector("[data-ozet]");
    fig.dataset.secili = i ?? "";
    sutunlar(fig).forEach((s, j) => s.classList.toggle("kp-secili", j === i));
    fig.classList.toggle("kp-imlecli", i != null);
    ozet.textContent = i == null ? ozet.dataset.ozet : sutunlar(fig)[i].dataset.yazi;
    if (i != null) fig.querySelector(".kp-zg-canli").textContent = ozet.textContent;
}

const sutunAl = (fig, e) => {
    const r = fig.querySelector(".kp-cg-sutunlar").getBoundingClientRect(), n = sutunlar(fig).length;
    return Math.min(Math.max(Math.floor(((e.clientX - r.left) / r.width) * n), 0), n - 1);
};

// Belgede bir kez: imleç ve dokunma sütun seçer (dokunmada seçim kalır, dışarı dokununca bırakılır), ←/→ gezer, Esc bırakır
export function cubukBaglan() {
    const fig    = (e) => e.target?.closest?.(".kp-cg:not(.kp-iskelet)");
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
        const n = sutunlar(f).length, simdi = f.dataset.secili === "" || f.dataset.secili == null ? null : +f.dataset.secili;
        if (e.key === "Escape" && simdi != null) { e.preventDefault(); e.stopPropagation(); return sec(f, null); }
        if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
        e.preventDefault();
        e.stopPropagation();
        const i = simdi == null ? (e.key === "ArrowLeft" ? n - 1 : 0) : simdi + (e.key === "ArrowLeft" ? -1 : 1);
        sec(f, Math.min(Math.max(i, 0), n - 1));
    }, true);
    document.addEventListener("focusout", (e) => { const f = fig(e); if (f && !f.contains(e.relatedTarget)) sec(f, null); });
}
