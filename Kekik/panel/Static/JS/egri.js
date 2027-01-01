// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Eğri (sparkline): değer kartının, tablo hücresinin ve satırın küçük zaman serisi. Seri [[unix, değer], …]; kit veri çekmez ===

import { gunBicim, saatBicim, olcuSayi, kisaSayi, modelKaydet, bitisik } from "./bicim.js";
import { EN_AZ, parcalar } from "./zaman.js";

// Eğri rengi seviyeden: sorunsuz eğri seri rengi, sorunlu eğri durum rengi
const EGRI_RENK = { ok : "var(--kp-seri)", iyi : "var(--kp-seri)", uyari : "var(--kp-uyari)", kritik : "var(--kp-kritik)" };
const [EN, BOY]  = [80, 18];

// Parçanın yumuşak yolu (Catmull-Rom). Teğet noktalar arası süreye bölünür: seyrek ölçümün yanındaki sık ölçümde denetim noktası
// komşusunu geçer, çizgi geri kıvrılıp karttan taşardı. Tek noktalı parça sıfır boylu çizgidir, yuvarlak uçla nokta görünür
function parcaYolu(p) {
    if (p.length === 1) return `M${p[0]}h0`;
    const egim = p.map((_, i) => {
        const [a, c] = [p[i - 1] || p[i], p[i + 1] || p[i]];
        return (c[1] - a[1]) / (c[0] - a[0] || 1);
    });
    return p.slice(1).reduce((d, c, i) => {
        const b = p[i], h = (c[0] - b[0]) / 3;
        return `${d}C${[b[0] + h, b[1] + egim[i] * h, c[0] - h, c[1] - egim[i + 1] * h, ...c].map((s) => +s.toFixed(2))}`;
    }, `M${p[0]}`);
}

let sayac = 0;
// Uç değeri: binden büyük kısa ("597,2 bin"), küçüğü ölçü sayısı (ortalama istek 684,1 değil 684). Sayım serisinde (çağrı, hata)
// kova ortalaması ondalık çıkar ("en düşük 5,18" çağrı): tam sayıya yuvarlanır
const ucSayi = (d, sayim, ondalik = 1) => (Math.abs(d) >= 1e3 ? kisaSayi(d, ondalik) : olcuSayi(sayim ? Math.round(d) : d));
// Birimli değer: yüzde Türkçe yazımla önde (%48), öteki birimler bölünmez boşlukla sonda (7 °C, 12 ms)
const birimli = (metin, birim) => (birim === "%" ? `%${metin}` : birim ? bitisik(metin, birim) : metin);
// Uç etiketinde birim ayrı parça: dar kutuda etiketler alt alta inince de sığmazsa birim düşer (egriSigdir)
const ucDeger = (metin, birim) => (birim && birim !== "%" ? `${metin}<span class="kp-egri-uc-birim">\u00a0${birim}</span>` : birimli(metin, birim));
const IZLER = new Map();  // imleçli eğrinin kimliği -> { seri, p, birim, uzun }: imleç DOM'u günceller, yeniden çizmez

// Ölçek serinin en küçüğü–en büyüğü, x zamandan. Eşik çizgisi yalnız seviye sorunluyken ölçeğe girer (uzak eşik ölçeği ezip eğilimi
// düzleştirir). Kaynağın sustuğu aralık köprülenmez (parcalar); son ölçüm SVG dışında konumlanır, yoksa esnetilen kutuda daire basıklaşır.
// imlec (değer kartı): altta en düşük ve en yüksek değer; imleç gezerken o satır noktanın saatini ve değerini yazar. donem:
// noktanın penceresi ("günlük"), uç etiketinin başında; değeri başka pencereden olan kartta eğrinin en düşüğü değerle çelişiyor
// gibi okunurdu
export function egri(seri, { seviye = "ok", esik = null, yukseklik = 22, imlec = false, birim = "", donem = "", sayim = false } = {}) {
    const n = seri?.length || 0;
    // Birikirken boş eğri alanının ortasında tek satır sönük sayaç: dipteki kesik çizgi ve not alanı boş gösterirdi, darda
    // "eğri birikiyor" düşünce yalnız "3/7 ölçüm" kalıp anlamı kaybolurdu; metin düşmez, sarılır. İmleçli eğri (değer kartı) dolu
    // hâlin boyunu uç etiketleriyle birlikte tutar (14 + 3 px), tablo hücresi kısa biçimde yazar. Hiç ölçülmemiş seri de aynı
    // kutuyu çizer: boş hücre satırlar arasında yeni kaydı ölçülenlerden ayrı bir dil gibi gösterirdi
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
    const parca = parcalar(seri).map((s) => s.map(([t, d]) => [x(t), y(d)]));
    const d     = parca.map(parcaYolu).join("");
    const dolgu = parca.filter((s) => s.length > 1).map((s) => `${parcaYolu(s)}L${s.at(-1)[0]},${BOY}L${s[0][0]},${BOY}Z`).join("");
    // Sağlıklı eğri, eşikli de eşiksiz de, seri renginde; sorunlu eğri durum renginde. Eşikli sağlıklı eğri yeşil çizilince kardeş
    // grafiklerle iki dil oluşurdu
    const r  = EGRI_RENK[seviye] || EGRI_RENK.ok;
    const id = `kp-egri${++sayac}`;
    const ey = esikVar ? `<line class="kp-egri-esik" x1="0" x2="${EN}" y1="${y(esik)}" y2="${y(esik)}"/>` : "";
    const [sx, sy] = p.at(-1);
    const deg  = seri.map((n) => n[1]);
    // En düşük ve en yüksek eğride kendi noktasında halkayla işaretlenir; etiketleri her kartta aynı sırada: solda en düşük, sağda en
    // yüksek. Sabit seride uç etiketi yok: değer kartın kendisinde yazılı
    const [enAz, enCok] = [Math.min(...deg), Math.max(...deg)];
    // Kısaltılınca aynı yazılan uçlar (ikisi de "11,8 mn") ayrışana dek ondalık alır: "11,77 mn" ve "11,82 mn"
    const ondalik = [1, 2, 3].find((o) => ucSayi(enAz, sayim, o) !== ucSayi(enCok, sayim, o));
    const sabit   = !ondalik;
    // Ayrışan uçların ölçeği ("mn") kartın değerindekiyle aynıdır: dar kutuda birim gibi düşebilir
    const ucYaz   = (d) => {
        const metin = ucSayi(d, sayim, ondalik), [sayisi, olcek] = metin.split(" ");
        return ondalik > 1 && olcek ? ucDeger(sayisi, [olcek, birim].filter(Boolean).join(" ")) : ucDeger(metin, birim);
    };
    const uclar = imlec && !sabit ? [[deg.indexOf(enAz), "en düşük"], [deg.indexOf(enCok), "en yüksek"]]
        .map(([i, ad]) => ({ ad, d : deg[i], x : +((p[i][0] / EN) * 100).toFixed(2), y : +((p[i][1] / BOY) * 100).toFixed(2) })) : [];
    const isaret = uclar.map((u) => `<i class="kp-egri-uc-isaret" style="left:${u.x}%;top:${u.y}%;border-color:${r}"></i>`).join("");
    const alti   = imlec ? `<span class="kp-egri-uclar" aria-hidden="true">${uclar.map((u) => `<span>${donem ? `<span class="kp-egri-uc-donem">${donem} </span>` : ""}${u.ad} ${
        ucYaz(u.d)}</span>`).join("")}</span>` : "";
    if (imlec) modelKaydet(IZLER, `${id}-iz`, { seri, p, birim, uzun : t1 - t0 > 2 * 86400 });
    return `${imlec ? `<div class="kp-egri-imlecli" id="${id}-iz">` : ""}<div class="kp-egri" style="height:${yukseklik}px" aria-hidden="true">
        <svg viewBox="0 0 ${EN} ${BOY}" preserveAspectRatio="none">
            <defs><linearGradient id="${id}" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="${r}" stop-opacity=".18"/>` +
        `<stop offset="1" stop-color="${r}" stop-opacity="0"/></linearGradient></defs>
            ${ey}<path class="kp-egri-alan" d="${dolgu}" fill="url(#${id})"/><path class="kp-egri-cizgi" d="${d}" stroke="${r}"/>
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

// Satır içi eğilim: listedeki satırın günlük serisi eksensiz, kendi en düşük ve en yüksek değerine ölçekli küçük çizgi (48 × 14;
// satır listesinde kalan ene uzar).
// Nötr renkte; sinif (kp-kritik) yalnız sapan satırda. Yan yana pay çubukları birbirine yakın satırlarda ayırt edilmezdi
export function egilim(degerler, { sinif = "" } = {}) {
    if (degerler.length < 2) return "";
    const en    = Math.min(...degerler), boy = Math.max(...degerler) - en || 1;
    const nokta = degerler.map((d, i) => `${((i / (degerler.length - 1)) * 46 + 1).toFixed(1)},${(13 - ((d - en) / boy) * 12).toFixed(1)}`).join(" ");
    return `<svg class="kp-egilim${sinif ? ` ${sinif}` : ""}" viewBox="0 0 48 14" preserveAspectRatio="none" aria-hidden="true"><polyline points="${nokta}"/></svg>`;
}

// Belgede bir kez: imleçli eğrilerin olayları belgeye bağlanır, yeniden çizilen eğri yeniden bağlanmaz
export function egriBaglan() {
    const kap = (e) => e.target?.closest?.(".kp-egri-imlecli");
    document.addEventListener("pointermove", (e) => { const k = kap(e); if (k && (e.pointerType === "mouse" || e.buttons)) egriImlec(k, e); });
    document.addEventListener("pointerdown", (e) => { const k = kap(e); if (k) egriImlec(k, e); });
    document.addEventListener("pointerout", (e) => { const k = kap(e); if (k && !k.contains(e.relatedTarget)) egriImlec(k, null); });
}

// Uç etiketleri ("günlük en yüksek 653,1 bin") kutuya sığmazsa sırayla dönem düşer, etiketler alt alta iner, birim düşer (kartın değeri
// birimi yazar). Ad hiç düşmez: adsız "68,6 bin … 644,9 bin" başlangıç ve bitiş gibi okunurdu. Sabit eşik etiket boyunu bilmezdi:
// dar ekranda iki uzun etiket taşar. İki satır kartı 14 px uzatır; aynı hizadaki komşu da iki satıra iner, yoksa eğrisi 14 px
// aşağıda kalırdı. Hiza sınıflar eklenmeden okunur: uzayan kart altındakileri kaydırır. Ürün çizimden ve yerleşimden sonra çağırır
export function egriSigdir(kok = document) {
    const uclar = [...kok.querySelectorAll(".kp-egri-uclar")];
    const tasan = (u) => u.scrollWidth > u.clientWidth;
    for (const u of uclar) u.classList.remove("kp-uc-donemsiz", "kp-uc-alt", "kp-uc-sayi");
    for (const satir of Map.groupBy(uclar, (u) => Math.round(u.getBoundingClientRect().top)).values()) {
        for (const u of satir) if (tasan(u)) u.classList.add("kp-uc-donemsiz");
        if (satir.some(tasan)) for (const u of satir) u.classList.add("kp-uc-alt");
        for (const u of satir) if (tasan(u)) u.classList.add("kp-uc-sayi");
    }
}
