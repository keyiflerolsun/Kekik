// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Eğri (sparkline): değer kartının, tablo hücresinin ve satırın küçük zaman serisi. Seri [[unix, değer], …]; kit veri çekmez ===

import { gunBicim, saatBicim, olcuSayi, kisaSayi, modelKaydet, bitisik } from "./bicim.js";
import { EN_AZ } from "./zaman.js";

// Eğri rengi seviyeden: sorunsuz eğri seri rengi (vurgu), sorunlu eğri durum rengi
const EGRI_RENK = { ok : "var(--kp-vurgu)", iyi : "var(--kp-vurgu)", uyari : "var(--kp-uyari)", kritik : "var(--kp-kritik)" };
const [EN, BOY]  = [80, 18];

let sayac = 0;
// Uç değeri: binden büyük kısa ("597,2 bin"), küçüğü ölçü sayısı (ortalama istek 684,1 değil 684). Sayım serisinde (çağrı, hata)
// kova ortalaması ondalık çıkar ("en düşük 5,18" çağrı): tam sayıya yuvarlanır
const ucSayi = (d, sayim) => (Math.abs(d) >= 1e3 ? kisaSayi(d) : olcuSayi(sayim ? Math.round(d) : d));
// Birimli değer: yüzde Türkçe yazımla önde (%48), öteki birimler bölünmez boşlukla sonda (7 °C, 12 ms)
const birimli = (metin, birim) => (birim === "%" ? `%${metin}` : birim ? bitisik(metin, birim) : metin);
// Uç etiketinde birim ayrı parça: dar kutuda ad düştükten sonra da sığmazsa birim düşer (egriSigdir)
const ucDeger = (metin, birim) => (birim && birim !== "%" ? `${metin}<span class="kp-egri-uc-birim">\u00a0${birim}</span>` : birimli(metin, birim));
const IZLER = new Map();  // imleçli eğrinin kimliği -> { seri, p, birim, uzun }: imleç DOM'u günceller, yeniden çizmez

// Ölçek serinin en küçüğü–en büyüğü, x zamandan. Eşik çizgisi yalnız seviye sorunluyken ölçeğe girer (uzak eşik ölçeği ezip eğilimi
// düzleştirir). Noktalar Catmull-Rom ile yumuşatılır; son ölçüm SVG dışında konumlanır, yoksa esnetilen kutuda daire basıklaşır.
// imlec (değer kartı): altta en düşük ve en yüksek değer; imleç gezerken o satır noktanın saatini ve değerini yazar. donem:
// noktanın penceresi ("günlük"), uç etiketinin başında; değeri başka pencereden olan kartta eğrinin en düşüğü değerle çelişiyor
// gibi okunuyordu
export function egri(seri, { seviye = "ok", esik = null, yukseklik = 22, imlec = false, birim = "", donem = "", sayim = false } = {}) {
    const n = seri?.length || 0;
    // Birikirken boş eğri alanının ortasında tek satır sönük sayaç: dipteki kesik çizgi ve not alanı boş gösteriyordu, darda
    // "eğri birikiyor" düşünce yalnız "3/7 ölçüm" kalıp anlamı kayboluyordu; metin düşmez, sarılır. İmleçli eğri (değer kartı) dolu
    // hâlin boyunu uç etiketleriyle birlikte tutar (14 + 3 px), tablo hücresi kısa biçimde yazar. Hiç ölçülmemiş seri de aynı
    // kutuyu çizer: boş hücre satırlar arasında yeni Docker'ı ölçülenlerden ayrı bir dil gibi gösteriyordu
    if (n < EN_AZ) {
        const sayac = `${n}/${EN_AZ}`;
        return `<div class="kp-egri-bos" style="min-height:${imlec ? yukseklik + 17 : yukseklik}px" role="img" aria-label="Eğri birikiyor · ${sayac} ölçüm">${
            imlec ? `Eğri birikiyor · ${sayac} ölçüm` : `Birikiyor · ${sayac}`}</div>`;
    }
    const esikVar  = esik != null && seviye !== "ok" && seviye !== "iyi";
    const degerler = seri.map((n) => n[1]).concat(esikVar ? [esik] : []);
    const [alt, ust] = [Math.min(...degerler), Math.max(...degerler)];
    const [t0, t1]   = [seri[0][0], seri.at(-1)[0]];
    const x = (t) => +(((t - t0) / (t1 - t0 || 1)) * EN).toFixed(2);
    const y = (d) => +(BOY - 2 - (ust > alt ? ((d - alt) * (BOY - 4)) / (ust - alt) : 0)).toFixed(2);
    const p = seri.map(([t, d]) => [x(t), y(d)]);
    let d   = `M${p[0]}`;
    for (let i = 0; i < p.length - 1; i++) {
        const [a, b, c, e] = [p[i - 1] || p[i], p[i], p[i + 1], p[i + 2] || p[i + 1]];
        d += `C${b[0] + (c[0] - a[0]) / 6},${b[1] + (c[1] - a[1]) / 6} ${c[0] - (e[0] - b[0]) / 6},${c[1] - (e[1] - b[1]) / 6} ${c}`;
    }
    // Sağlıklı eğri, eşikli de eşiksiz de, seri renginde; sorunlu eğri durum renginde. Eşikli sağlıklı eğri yeşil çizilince kardeş
    // grafiklerle iki dil oluşuyordu
    const r  = EGRI_RENK[seviye] || EGRI_RENK.ok;
    const id = `kp-egri${++sayac}`;
    const ey = esikVar ? `<line class="kp-egri-esik" x1="0" x2="${EN}" y1="${y(esik)}" y2="${y(esik)}"/>` : "";
    const [sx, sy] = p.at(-1);
    const deg  = seri.map((n) => n[1]);
    // En düşük ve en yüksek eğride kendi noktasında halkayla işaretlenir; etiketleri her kartta aynı sırada: solda en düşük, sağda en
    // yüksek. Sabit seride uç etiketi yok: değer kartın kendisinde yazılı
    const [enAz, enCok] = [Math.min(...deg), Math.max(...deg)];
    const sabit = ucSayi(enAz, sayim) === ucSayi(enCok, sayim);
    const uclar = imlec && !sabit ? [[deg.indexOf(enAz), "en düşük"], [deg.indexOf(enCok), "en yüksek"]]
        .map(([i, ad]) => ({ ad, d : deg[i], x : +((p[i][0] / EN) * 100).toFixed(2), y : +((p[i][1] / BOY) * 100).toFixed(2) })) : [];
    const isaret = uclar.map((u) => `<i class="kp-egri-uc-isaret" style="left:${u.x}%;top:${u.y}%;border-color:${r}"></i>`).join("");
    const alti   = imlec ? `<span class="kp-egri-uclar" aria-hidden="true">${uclar.map((u) => `<span><span class="kp-egri-uc-ad">${donem ? `${donem} ` : ""}${
        u.ad} </span>${ucDeger(ucSayi(u.d, sayim), birim)}</span>`).join("")}</span>` : "";
    if (imlec) modelKaydet(IZLER, `${id}-iz`, { seri, p, birim, uzun : t1 - t0 > 2 * 86400 });
    return `${imlec ? `<div class="kp-egri-imlecli" id="${id}-iz">` : ""}<div class="kp-egri" style="height:${yukseklik}px" aria-hidden="true">
        <svg viewBox="0 0 ${EN} ${BOY}" preserveAspectRatio="none">
            <defs><linearGradient id="${id}" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="${r}" stop-opacity=".18"/>` +
        `<stop offset="1" stop-color="${r}" stop-opacity="0"/></linearGradient></defs>
            ${ey}<path class="kp-egri-alan" d="${d}L${sx},${BOY}L${p[0][0]},${BOY}Z" fill="url(#${id})"/><path class="kp-egri-cizgi" d="${d}" stroke="${r}"/>
        </svg>
        ${isaret}<span class="kp-egri-uc" style="left:${((sx / EN) * 100).toFixed(2)}%;top:${((sy / BOY) * 100).toFixed(2)}%;background:${r}"></span>
        ${imlec ? `<i class="kp-egri-imlec" hidden></i><span class="kp-egri-nokta" hidden style="background:${r}"></span>` : ""}
    </div>${alti}${imlec ? "</div>" : ""}`;
}

// İmleç: fare gezerken ya da parmak basılıyken en yakın nokta; çıkınca uçlardaki en düşük/en yüksek döner
function egriImlec(kap, e) {
    const iz = IZLER.get(kap.id);
    if (!iz) return;
    const [cizgi, nokta, satir] = [kap.querySelector(".kp-egri-imlec"), kap.querySelector(".kp-egri-nokta"), kap.querySelector(".kp-egri-uclar")];
    if (!e) {
        cizgi.hidden = nokta.hidden = true;
        satir.classList.remove("kp-imlecli");
        return;
    }
    const r = kap.querySelector(".kp-egri").getBoundingClientRect();
    const k = Math.min(Math.max((e.clientX - r.left) / r.width, 0), 1) * EN;
    const i = iz.p.reduce((en, q, j) => (Math.abs(q[0] - k) < Math.abs(iz.p[en][0] - k) ? j : en), 0);
    const [t, d] = iz.seri[i];
    cizgi.hidden = nokta.hidden = false;
    cizgi.style.left = nokta.style.left = `${((iz.p[i][0] / EN) * 100).toFixed(2)}%`;
    nokta.style.top  = `${((iz.p[i][1] / BOY) * 100).toFixed(2)}%`;
    satir.classList.add("kp-imlecli");
    satir.dataset.imlec = `${(iz.uzun ? gunBicim : saatBicim).format(new Date(t * 1000))} · ${birimli(olcuSayi(d), iz.birim)}`;
}

// Satır içi eğilim: listedeki satırın günlük serisi eksensiz, kendi en düşük ve en yüksek değerine ölçekli küçük çizgi (48 × 14).
// Nötr renkte; sinif (kp-kritik) yalnız sapan satırda. Yan yana pay çubukları birbirine yakın satırlarda ayırt edilmiyordu
export function egilim(degerler, { sinif = "" } = {}) {
    if (degerler.length < 2) return "";
    const en    = Math.min(...degerler), boy = Math.max(...degerler) - en || 1;
    const nokta = degerler.map((d, i) => `${((i / (degerler.length - 1)) * 46 + 1).toFixed(1)},${(13 - ((d - en) / boy) * 12).toFixed(1)}`).join(" ");
    return `<svg class="kp-egilim${sinif ? ` ${sinif}` : ""}" viewBox="0 0 48 14" aria-hidden="true"><polyline points="${nokta}"/></svg>`;
}

// Belgede bir kez: imleçli eğrilerin olayları belgeye bağlanır, yeniden çizilen eğri yeniden bağlanmaz
export function egriBaglan() {
    const kap = (e) => e.target?.closest?.(".kp-egri-imlecli");
    document.addEventListener("pointermove", (e) => { const k = kap(e); if (k && (e.pointerType === "mouse" || e.buttons)) egriImlec(k, e); });
    document.addEventListener("pointerdown", (e) => { const k = kap(e); if (k) egriImlec(k, e); });
    document.addEventListener("pointerout", (e) => { const k = kap(e); if (k && !k.contains(e.relatedTarget)) egriImlec(k, null); });
}

// Uç etiketleri ("günlük en yüksek 653,1 bin") kutuya sığmazsa ad düşer, değer kalır; o da sığmazsa birim düşer (kartın değeri
// birimi yazar). Sabit eşik etiket boyunu bilmiyordu: 320'de "72,6 Mbps 72,6 Mbps" 17 px taşıyordu. Ürün çizimden ve yerleşimden
// sonra çağırır
export function egriSigdir(kok = document) {
    for (const u of kok.querySelectorAll(".kp-egri-uclar")) {
        u.classList.remove("kp-uc-kisa", "kp-uc-sayi");
        if (u.scrollWidth > u.clientWidth) u.classList.add("kp-uc-kisa");
        if (u.scrollWidth > u.clientWidth) u.classList.add("kp-uc-sayi");
    }
}
