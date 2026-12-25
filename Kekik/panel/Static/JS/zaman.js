// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Zaman grafiği: aynı zaman ekseninde her seri kendi şeridinde, ortak imleç. Ürün zamanBaglan'ı bir kez çağırır ===

import { kacir, sayi, once, gunBicim, saatBicim, simdiSn, olcuSayi, kisaSayi, modelKaydet } from "./bicim.js";

// Eşikli ölçüler sağlıklıyken hepsi aynı renkte çizilir: tek grafikte üst üste ayrışmaz. Her seri kendi şeridinde,
// kendi ekseniyle; renk serinin kendi durumu. İmleç değeri şerit başlığına yazar: ayrı kart yok, dokunmada parmak altında kalmaz
const [EN, BOY] = [480, 100];
export const EN_AZ = 7;  // bundan az noktada eğri okunmuyor: mini grafik ve ürünün küçük eğrisi "veri birikiyor" der
// Şerit yüksekliği şerit sayısıyla küçülür: tek seri 120, iki üç 52, dört ve üstü 40 px; çekmecede artan yükseklik eşit paylaşılır
const SERIT_BOY = (n) => (n === 1 ? 120 : n <= 3 ? 52 : 40);
const modeller = new Map();
// Eksen adımları (sn): aralığın dörtte birine en yakın yuvarlak süre
const ADIMLAR = [300, 600, 900, 1800, 3600, 7200, 10800, 21600, 43200, 86400, 172800, 604800];

// [t0, t1] içinde yerel saatin adım katları; sondan yarım adımdan yakın olan atlanır
function saatIzgarasi(t0, t1) {
    const adim = ADIMLAR.find((a) => a >= (t1 - t0) / 5) || ADIMLAR.at(-1);
    const fark = new Date(t0 * 1000).getTimezoneOffset() * 60;
    const out  = [];
    for (let t = Math.ceil((t0 - fark) / adim) * adim + fark; t1 - t >= adim / 2; t += adim) out.push(t);
    return out;
}  // figür kimliği -> çizim modeli (imleç DOM'u günceller, yeniden çizmez)
const imlecler = new Map();  // grup -> imlecin zamanı; aynı grubun grafikleri eş zamanlı gezer, yeniden çizimde imleç kalır
let sayac      = 0;

// Eksen negatif olmayan veride sıfırdan başlar (aynı figürde RAM %20'den, CPU %0'dan başlayınca seriler kıyaslanmıyordu; sayıda da
// taban değeri olduğundan büyük okutur), üstü en büyük + %10 pay, yuvarlak adıma; yüzde 0–100 içinde, adımı en az 1 puan. Eşik ölçeğe yalnız
// yakınsa girer: eşikle genişleyen eksende verinin aralığı çizim boyunun en az ESIK_ORAN'ını kaplamalı (%64,7–65,2 arasında gezen
// seride %80 eşiği çizgiyi düzleştiriyordu). Eşik etiketi çizim alanının dışında, başlık satırında; ölçek dışı eşiğin çizgisi
// yok, etiket yönü okla söyler (alanın içindeki etiket ve zemini veriyi örtüyordu)
const ESIK_ORAN = 0.4;
const esikYakin = (esik, a, b, yuzde) =>
    esik != null && Math.max(b - a, yuzde ? 1 : Math.abs(b) * 0.05 || 1) / (Math.max(b, esik) - Math.min(a, esik) || 1) >= ESIK_ORAN;
function olcek(degerler, yuzde, esik) {
    let [a, b] = [Math.min(...degerler), Math.max(...degerler)];
    if (esikYakin(esik, a, b, yuzde)) [a, b] = [Math.min(a, esik), Math.max(b, esik)];
    const pay  = Math.max((b - a) * 0.1, yuzde ? 1 : Math.abs(b) * 0.05 || 1);
    a = a >= 0 ? 0 : a - pay;
    b = yuzde ? Math.min(100, b + pay) : b + pay;
    const ham  = (b - a) / 5, us = 10 ** Math.floor(Math.log10(ham || 1));
    const adim = Math.max(([1, 2, 2.5, 5, 10].find((k) => k * us >= ham) || 10) * us, yuzde ? 1 : 0);
    return [Math.floor(a / adim) * adim, Math.ceil(b / adim) * adim];
}

// Kardeş grafiklerin ortak ekseni (yan yana node'lar, PBS depoları): aynı adlı serinin bütün grafiklerdeki değerleri ve her
// grafiğin kendi verisine yakın eşiği tek eksende. Dönen { ad: [alt, üst] } her grafiğin serisine olcek olarak verilir; her
// grafik kendi verisine oturunca %5 CPU ile %50 CPU aynı yükseklikte çiziliyor, kardeşler kıyaslanamıyordu
export function ortakOlcek(grafikler) {
    const kume = new Map();
    for (const s of grafikler.flat()) {
        const d = s.nokta.map((n) => n[1]).concat((s.onc || []).map((n) => n[1]));
        if (!d.length) continue;
        const k = kume.get(s.ad) || { d : [], yuzde : s.yuzde };
        k.d.push(...d);
        if (esikYakin(s.esik, Math.min(...d), Math.max(...d), s.yuzde)) k.d.push(s.esik);
        kume.set(s.ad, k);
    }
    return Object.fromEntries([...kume].map(([ad, k]) => [ad, olcek(k.d, k.yuzde, null)]));
}

const yaz    = (s, d) => (s.yuzde ? `%${Math.round(d)}` : `${olcuSayi(d)}${s.birim ? ` ${s.birim}` : ""}`);
// Eksende yalnız sayı: birim başlıktaki değerde yazılı, 50 px olukta "MB/sn" ikinci satıra iniyordu
const eksen  = (s, d) => (s.yuzde ? `%${Math.round(d)}` : kisaSayi(d));
// Eşik etiketi şerit boyunun bu oranından yakınsa uç etiketiyle çakışır: uç etiketi (11 px) ve çizgisine ortalı eşik etiketinin
// yarısı, 1 px arayla 40 px'lik şeritte 17,5 px (0,3'te "12,5" ile "8" 390 px'te üst üste biniyordu)
const ESIK_CAKISMA = 0.44;
// Tepe şimdiki değere eşitse yazı yok: başlık aynı değeri zaten yazar
const tepeYazi = (s, tepe) => (yaz(s, tepe) === yaz(s, s.nokta.at(-1)[1]) ? "" : `en yüksek ${yaz(s, tepe)}`);
const zamanY = (uzun, t) => (uzun ? gunBicim : saatBicim).format(new Date(t * 1000));
const yakin  = (liste, t) => liste.reduce((e, n) => (Math.abs(n[0] - t) < Math.abs(e[0] - t) ? n : e));

function farkMetni(m, s, d, t) {
    if (!m.karsi || !s.onc.length) return "";
    // Fark gösterilen basamakta: yüzde tam puan, öteki iki ondalık (yük 0,8 → 1,2 tam sayıda "aynı" çıkıyordu)
    const o = yakin(s.onc, t)[1], f = s.yuzde ? Math.round(d - o) : +(d - o).toFixed(2), [ad, ile] = m.karsi;
    if (!f) return `${ile} aynı`;
    // Birim değerin yanında yazılı; farkta tekrar edince ("−11,99 MB/sn · dün 12,32 MB/sn") telefonda şerit üç satıra çıkıyordu
    if (s.yuzde) return `${f > 0 ? "+" : "−"}${sayi(Math.abs(f))} puan · ${ad} ${yaz(s, o)}`;
    return `${f > 0 ? "+" : "−"}${olcuSayi(Math.abs(f))} · ${ad} ${olcuSayi(o)}`;
}

// Kaynağın sustuğu aralık köprülenmez: iki ölçüm arası serinin kendi adımının 2,5 katını geçerse çizgi kopar
// Seri boşlukta (ortalama adımın 2,5 katı) parçalara bölünür: ölçüm olmayan aralık çizilmez. Küçük eğri de bunu kullanır
export function parcalar(nokta) {
    const adim = nokta.length > 1 ? (nokta.at(-1)[0] - nokta[0][0]) / (nokta.length - 1) : 0;
    return nokta.reduce((p, n, i) => (!i || n[0] - nokta[i - 1][0] > adim * 2.5 ? p.push([n]) : p.at(-1).push(n), p), []);
}
// Tek noktalı parça sıfır boylu çizgidir: yuvarlak uçla nokta olarak görünür (boşluktan sonraki "şimdi" ölçümü kaybolmaz)
const parcaYolu = (p, x, y) => p.map(([t, v], i) => `${i ? "L" : "M"}${x(t).toFixed(1)},${y(v).toFixed(1)}`).join("") + (p.length === 1 ? "h0" : "");
const yol = (nokta, x, y) => parcalar(nokta).map((p) => parcaYolu(p, x, y)).join("");
// Dolgu her parçanın altında ayrı kapanır: tek yol boşluğu köprüleyip çizginin bittiği yerden öteye uzanıyordu
const dolgu = (nokta, x, y, boy) => parcalar(nokta).filter((p) => p.length > 1)
    .map((p) => `${parcaYolu(p, x, y)}L${x(p.at(-1)[0]).toFixed(1)},${boy}L${x(p[0][0]).toFixed(1)},${boy}Z`).join("");

export const zamanBos = (metin, mini) => `<div class="kp-zg-bos${mini ? " kp-mini" : ""}">${metin}</div>`;

// seriler: [{ ad, nokta: [[unix, değer]], onc: [[unix, değer]] (pencere kadar ileri kaydırılmış önceki dönem), sinif, esik,
// yuzde, birim (yüzde dışı değerin eki, "MB/sn"), esikEk (eşik etiketine ek, kuralın süre koşulu gibi "10 dk"), tahmin: [unix, değer] (son ölçümden kesik çizgiyle ileri),
// olcek: [alt, üst] (kardeşlerle ortak eksen, ortakOlcek) }]. Eşik değer ona
// yaklaşınca şeritte çizgi ve etiketle durur; uzaktayken tek şeritte tepe satırında, çok şeritte yazılmaz (ürünün ölçü göstergesi
// eşiği çentikle gösterir). karsi: önceki dönemin adı ve "ile" eki (["dün", "dünle"]) verilirse onc çizilir ve imleç farkı
// yazar. grup: aynı zaman eksenini paylaşan grafikler (imleç eş zamanlı); mini: bilgi kartı ve önizleme, ilk seri başlıksız ve
// eksensiz, imleçsiz; ozet: mini grafiğin üstünde "şimdi · en yüksek" satırı (eksensiz düz çizgi tek başına değer söylemiyor;
// satır içi küçük eğride verilmez); gecikme: kaynağın olağan yayın gecikmesi (sn); son ölçüm bu süre de geçmeden bayat sayılmaz;
// dolarNotu: az ölçümde altta "dolar" notu (başlığı birikmeyi zaten söyleyen çağıran kapatır). Eşik çizgisi ve etiketi serinin
// durumuyla (sinif) renklenir: renk kuralın tetiklendiğini (süre koşulu dahil) söyler, penceredeki anlık tepe değil
// (günlük verisi birkaç gün geriden gelen kaynakta her gün bayat uyarısı çıkıyordu)
export function zamanGrafigi(seriler, { karsi = null, grup = "", etiket = "", mini = false, ozet = false, gecikme = 0, dolarNotu = true } = {}) {
    const ana = seriler[0]?.nokta || [];
    if (!ana.length) return zamanBos("Bu aralıkta ölçüm yok.", mini);
    // Büyük grafik iki ölçümden itibaren eldekini çizer (boş kutu yerine), altına dolacağını yazar; mini eğri az noktada okunmaz
    if (ana.length < (mini ? EN_AZ : 2)) return zamanBos(mini ? "Veri birikiyor" : "İlk ölçüm alındı; grafik yeni ölçümlerle dolar.", mini);
    const az = ana.length < EN_AZ;
    if (mini) seriler = seriler.slice(0, 1);
    const tahmin = seriler.length === 1 ? seriler[0].tahmin : null;
    const t0 = ana[0][0], son = ana.at(-1)[0], t1 = tahmin ? tahmin[0] : son, adim = (son - t0) / (ana.length - 1);
    const uzun = t1 - t0 > 2 * 86400;
    const x    = (t) => ((t - t0) / (t1 - t0 || 1)) * EN;
    const id   = `kp-zg${++sayac}`;
    // t1 son ölçüm, xt1 eksenin sonu (tahminde ileri tarih)
    const m    = { karsi, grup : grup || etiket, t0, t1 : son, xt1 : t1, adim, uzun, seriler : seriler.map((s) => ({ ...s, onc : karsi ? s.onc || [] : [] })) };
    const seritler = m.seriler.map((s, i) => {
        const [a, b] = s.olcek || olcek(s.nokta.map((n) => n[1]).concat(s.onc.map((n) => n[1]), tahmin ? [tahmin[1]] : []), s.yuzde, s.esik);
        const y    = (v) => BOY - ((Math.min(Math.max(v, a), b) - a) / (b - a || 1)) * BOY;
        const c    = yol(s.nokta, x, y);
        // Eşit tepelerin sonuncusu: tepe şimdiki değerse işaret de son noktada durur
        const tepe = s.nokta.reduce((e, n) => (n[1] >= e[1] ? n : e));
        const sn   = s.nokta.at(-1);
        const yz   = (t, v) => `left:${((x(t) / EN) * 100).toFixed(2)}%;top:${((y(v) / BOY) * 100).toFixed(2)}%`;
        s.y        = y;
        const esikYazi = s.esik == null ? "" : `${yaz(s, s.esik)}${s.esikEk ? ` · ${kacir(s.esikEk)}` : ""}`;
        // Eşik nötr çizilir; penceredeki bir değer eşiğe ulaşınca kırmızı (eşiğin varlığı tek başına sorun değil)
        const esikSinif = s.sinif === "kp-uyari" || s.sinif === "kp-kritik" ? ` ${s.sinif}` : "";
        const yon  = s.esik == null ? "" : s.esik > b ? " ↑" : s.esik < a ? " ↓" : "";
        const esik = s.esik == null || yon ? "" : `<line class="kp-zg-esik-cizgi${esikSinif}" x1="0" x2="${EN}" y1="${y(s.esik).toFixed(1)}" y2="${y(s.esik).toFixed(1)}"/>`;
        // Dolgu yalnız sıfır tabanlı eksende (negatif veride taban sıfır değildir)
        // Pencerede eşiğe ulaşan parça uyarı renginde yeniden çizilir (eşik çizgisinin üstü kırpılır): anlık değer eşik altındayken
        // de geçmiş aşım seride görünür, yeşil eğri "hep sağlıklı" okutmaz. Kırpma eşiğin 1 birim altından başlar, eşiğe eşit tepe
        // de boyanır
        const asim = !esik || tepe[1] < s.esik ? "" : `<clipPath id="${id}-a${i}"><rect x="0" y="-${BOY}" width="${EN}" height="${(y(s.esik) + BOY + 1).toFixed(1)}"/></clipPath>
            <path class="kp-zg-asim" clip-path="url(#${id}-a${i})" d="${c}"/>`;
        // Çizilen eşik eksende kendi değeriyle etiketlenir (süre koşulu ipucunda); başlıkta yalnız ölçeğin dışındaki eşik (↑/↓) yazılır.
        // Etiketsiz kesik çizgi üst ızgara çizgisiyle aynı okunuyordu (%95 eşik %100 çizgisine yapışık), başlıktaki "eşik %80 · 10 dk"
        // her şeritte yineleniyordu. Eşik etiketi uç etiketine çakışırsa uç etiketi kalkar
        // Tepe yalnız sapan seride: tamam hâlde her şeritte "en yüksek …" yazı kalabalığıydı, değer eksende ve ipucunda okunur
        const ust  = [esikSinif ? tepeYazi(s, tepe[1]) : "", s.esik == null || esik ? "" : `<span class="kp-zg-esik${esikSinif}">eşik ${esikYazi}${yon}</span>`].filter(Boolean).join(" · ");
        const ey   = esik ? y(s.esik) / BOY : null;
        const esikEtiket = esik ? `<i class="kp-zg-eksen kp-zg-esik-etiket${esikSinif}" style="--kp-ey:${(ey * 100).toFixed(2)}%" title="eşik ${esikYazi}">${eksen(s, s.esik)}</i>` : "";
        const onc  = s.onc.length ? `<path class="kp-zg-onceki" d="${yol(s.onc.filter((n) => n[0] >= t0 - adim && n[0] <= son + adim), x, y)}"/>` : "";
        const ileri = tahmin ? `<line class="kp-zg-tahmin" x1="${x(sn[0]).toFixed(1)}" y1="${y(sn[1]).toFixed(1)}" x2="${EN}" y2="${y(tahmin[1]).toFixed(1)}"/>` : "";
        const svg  = `<svg viewBox="0 0 ${EN} ${BOY}" preserveAspectRatio="none" aria-hidden="true">${mini ? "" : `<line class="kp-zg-izgara" x1="0" x2="${EN}" y1="0.5" y2="0.5"/><line class="kp-zg-izgara" x1="0" x2="${EN}" y1="${BOY - 0.5}" y2="${BOY - 0.5}"/>`}
            ${esik}${onc}${a === 0 ? `<path class="kp-zg-dolgu" d="${dolgu(s.nokta, x, y, BOY)}"/>` : ""}<path class="kp-zg-cizgi" d="${c}"/>${asim}${ileri}</svg>`;
        // Başlık değeri ilk HTML'de son ölçümle yazılır (imleç sonra ciz ile): boş başlıklı ilk çizim kartı 8 px kısa tutuyor, panelin
        // sığdırması o boyla ölçüp bir kare sonra düzeltiyordu (her akış güncellemesinde titreme)
        if (mini) return `<div class="kp-zg-serit ${s.sinif || "kp-seri"}"><div class="kp-zg-alan">${svg}<span class="kp-zg-uc" style="${yz(...sn)}"></span></div></div>`;
        return `<div class="kp-zg-serit ${s.sinif || "kp-seri"}" data-i="${i}">
            <div class="kp-zg-bas"><span>${kacir(s.ad)}</span><strong data-deger>${yaz(s, sn[1])}</strong><small data-fark>${farkMetni(m, s, sn[1], sn[0])}</small>
                <small class="kp-zg-tepe-yazi">${ust}</small></div>
            <div class="kp-zg-alan">
                ${svg}
                <span class="kp-zg-tepe${asim ? " kp-asim" : ""}" style="${yz(...tepe)}" title="en yüksek ${yaz(s, tepe[1])} · ${zamanY(uzun, tepe[0])}"></span>
                <i class="kp-zg-eksen kp-zg-ust"${ey != null && ey < ESIK_CAKISMA ? " hidden" : ""}>${eksen(s, b)}</i><i class="kp-zg-eksen kp-zg-alt"${ey != null && ey > 1 - ESIK_CAKISMA ? " hidden" : ""}>${eksen(s, a)}</i>${esikEtiket}
                <i class="kp-zg-imlec" hidden></i><span class="kp-zg-nokta" hidden></span></div>
        </div>`;
    }).join("");
    const ad = seriler.map((s) => `${s.ad} ${yaz(s, s.nokta.at(-1)[1])}`).join(", ");
    if (mini) {
        const s = m.seriler[0], tepe = Math.max(...s.nokta.map((n) => n[1]));
        const son  = yaz(s, s.nokta.at(-1)[1]);
        const yazi = ozet ? `<small class="kp-zg-ozet">${[`şimdi ${son}`, tepeYazi(s, tepe)].filter(Boolean).join(" · ")}</small>` : "";
        return `<figure class="kp-zg kp-mini" role="img" aria-label="${kacir(etiket)}: ${kacir(ad)}">${yazi}${seritler}</figure>`;
    }
    modelKaydet(modeller, id, m);
    const bayat = !tahmin && simdiSn() - son > Math.max(adim * 3, 300) + gecikme;
    // Eksen etiketleri yerel saatin yuvarlak katlarında (dörde yakın aralık): yan yana kartlar aynı pencerede aynı saatleri yazar.
    // Serinin ilk noktasından sayılsa her kart kendi saatini yazardı. Sona yarım aralıktan yakın etiket "şimdi"yle çakışmasın
    // diye atlanır. Tahminde eksen ölçümün ötesine uzar: etiketler çeyreklerde kalır
    const xZaman = tahmin ? [0, 0.25, 0.5, 0.75].map((k) => t0 + k * (t1 - t0)) : saatIzgarasi(t0, t1);
    const xEt   = xZaman.map((t) => `<span style="left:${((x(t) / EN) * 100).toFixed(2)}%">${zamanY(uzun, t)}</span>`).join("")
        + `<span class="kp-son">${tahmin || bayat || gecikme ? zamanY(uzun, t1) : "şimdi"}</span>`;
    // İlk çizimde grubun etkin imleci de yerleşir: panel her akış güncellemesinde yeniden çizer, imleç parmağın altından kaçmaz
    queueMicrotask(() => { const f = document.getElementById(id); if (f) ciz(f, imlecler.get(m.grup) ?? null); });
    return `<figure class="kp-zg${bayat ? " kp-bayat" : ""}" id="${id}" tabindex="0" role="group" data-grup="${kacir(m.grup)}" style="--kp-zg-boy:${SERIT_BOY(seriler.length)}px"
        aria-label="${kacir(etiket)}: ${kacir(ad)}. Sol ve sağ ok imleci gezdirir, Esc bırakır">
        ${seritler}<div class="kp-zg-x">${xEt}<b class="kp-zg-cip" hidden></b></div>${tahmin ? "" : `<p class="kp-zg-yas">son ölçüm ${once(son)}</p>`}${az && dolarNotu ? `<p class="kp-zg-not">Grafik yeni ölçümlerle dolar.</p>` : ""}
        <p class="kp-zg-canli" aria-live="polite"></p></figure>`;
}

// Figürün imleç hâli: t null ise son değer (imleçsiz), değilse o zamana en yakın nokta
function ciz(fig, t) {
    const m = modeller.get(fig.id);
    if (!m) return;
    const n0    = t != null && t >= m.t0 - m.adim && t <= m.t1 + m.adim ? yakin(m.seriler[0].nokta, t) : null;
    const yuzde = n0 ? ((n0[0] - m.t0) / (m.xt1 - m.t0 || 1)) * 100 : null;
    const canli = [];
    fig.querySelectorAll(".kp-zg-serit").forEach((el) => {
        const s = m.seriler[+el.dataset.i];
        const n = n0 ? yakin(s.nokta, n0[0]) : s.nokta.at(-1);
        el.querySelector("[data-deger]").textContent = yaz(s, n[1]);
        el.querySelector("[data-fark]").textContent  = farkMetni(m, s, n[1], n[0]);
        const [cizgi, nokta] = [el.querySelector(".kp-zg-imlec"), el.querySelector(".kp-zg-nokta")];
        cizgi.hidden = nokta.hidden = !n0;
        if (n0) {
            cizgi.style.left = nokta.style.left = `${yuzde.toFixed(2)}%`;
            nokta.style.top  = `${((s.y(n[1]) / BOY) * 100).toFixed(2)}%`;
        }
        canli.push(`${s.ad} ${yaz(s, n[1])}`);
    });
    const cip = fig.querySelector(".kp-zg-cip");
    cip.hidden = !n0;
    fig.classList.toggle("kp-imlecli", !!n0);
    if (n0) {
        cip.textContent = `${m.uzun ? `${gunBicim.format(new Date(n0[0] * 1000))} ` : ""}${saatBicim.format(new Date(n0[0] * 1000))}`;
        cip.style.left  = `clamp(${cip.offsetWidth / 2}px, ${yuzde.toFixed(2)}%, calc(100% - ${cip.offsetWidth / 2}px))`;
        fig.querySelector(".kp-zg-canli").textContent = `${cip.textContent}: ${canli.join(", ")}`;
    }
    // Çipin, son etiketin ya da görünen bir önceki etiketin altında kalan eksen etiketi gizlenir: çakışma gerçek kutularla, 6 px
    // payla. Son etiket tarih olunca ("14 Ara") yarım aralık eşiği dar grafikte yetmiyor, önceki etiketle bitişiyordu; 320'de
    // komşu gün etiketleri ("13 Ara" "14 Ara") birbirine biniyordu
    const c   = n0 && cip.getBoundingClientRect();
    const son = fig.querySelector(".kp-zg-x .kp-son")?.getBoundingClientRect();
    const ust = (r, k) => k && r.right + 6 > k.left && r.left - 6 < k.right;
    let onceki = null;
    fig.querySelectorAll(".kp-zg-x span:not(.kp-son)").forEach((sp) => {
        const r     = sp.getBoundingClientRect();
        const gizli = ust(r, c) || ust(r, son) || ust(r, onceki);
        sp.style.visibility = gizli ? "hidden" : "";
        if (!gizli && r.width) onceki = r;
    });
    fig.querySelector(".kp-zg-x .kp-son")?.style.setProperty("visibility", c && ust(son, c) ? "hidden" : "");
}

function imlecKoy(fig, t) {
    const grup = fig.dataset.grup;
    if (t == null) imlecler.delete(grup);
    else imlecler.set(grup, t);
    // Aynı gruptaki bütün grafikler aynı saate gider
    document.querySelectorAll(`.kp-zg[data-grup="${CSS.escape(grup)}"]`).forEach((f) => ciz(f, t));
}

function zamanAl(fig, e) {
    const m = modeller.get(fig.id), r = fig.querySelector(".kp-zg-alan").getBoundingClientRect();
    return m.t0 + Math.min(Math.max((e.clientX - r.left) / r.width, 0), 1) * (m.xt1 - m.t0);
}

export function zamanBaglan() {
    const fig = (e) => { const f = e.target?.closest?.(".kp-zg[id]"); return f && modeller.has(f.id) ? f : null; };
    document.addEventListener("pointermove", (e) => {
        const f = fig(e);
        if (f && (e.pointerType === "mouse" || e.buttons)) imlecKoy(f, zamanAl(f, e));
    });
    // Dokunmada imleç kalıcı: grafik dışına dokununca bırakılır
    document.addEventListener("pointerdown", (e) => {
        const f = fig(e);
        if (f) return imlecKoy(f, zamanAl(f, e));
        document.querySelectorAll(".kp-zg.kp-imlecli").forEach((g) => imlecKoy(g, null));
    });
    document.addEventListener("pointerout", (e) => {
        const f = fig(e);
        if (f && e.pointerType === "mouse" && !f.contains(e.relatedTarget) && document.activeElement !== f) imlecKoy(f, null);
    });
    // Yakalama evresinde: kapsayan bileşenin ←/→ ve Esc dinleyicisinden (çekmece gezintisi ve kapanışı) önce
    document.addEventListener("keydown", (e) => {
        const f = fig(e);
        if (!f || e.ctrlKey || e.metaKey || e.altKey) return;
        const nokta = modeller.get(f.id).seriler[0].nokta, simdi = imlecler.get(f.dataset.grup);
        if (e.key === "Escape" && simdi != null) { e.preventDefault(); e.stopPropagation(); return imlecKoy(f, null); }
        if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
        e.preventDefault();
        e.stopPropagation();
        // İlk basış son ölçümde başlar, sonrakiler birer nokta kayar
        const i = simdi == null ? nokta.length - 1 : nokta.indexOf(yakin(nokta, simdi)) + (e.key === "ArrowLeft" ? -1 : 1);
        imlecKoy(f, nokta[Math.min(Math.max(i, 0), nokta.length - 1)][0]);
    }, true);
    document.addEventListener("focusout", (e) => { const f = fig(e); if (f && !f.contains(e.relatedTarget)) imlecKoy(f, null); });
    // Eksen yüzdeyle esner, etiket çakışması piksel: genişlik değişince (döndürme, pencere) gizleme yeniden ölçülür
    let kare = 0;
    addEventListener("resize", () => {
        kare ||= requestAnimationFrame(() => {
            kare = 0;
            document.querySelectorAll(".kp-zg[id]").forEach((f) => modeller.has(f.id) && ciz(f, imlecler.get(f.dataset.grup) ?? null));
        });
    });
}

// Yükleniyor: gerçek grafiğin kalıbı; şerit adı gerçek, değerin yerinde tek yer tutucu, çizim alanı düz yüzey ve taban çizgisi.
// Her etiket taklit edilmez (onlarca kırık parça bozuk arayüz gibi okunuyordu). Yükseklikler gerçek grafiğinkiyle aynı: boş
// "en yüksek" yeri dar kapta gerçeği gibi alt satıra iner (yoksa telefonda şerit başına 16 px kısa kalıp sayfayı kaydırıyordu)
const ip = (sinif = "") => `<i class="kp-isk-parca${sinif ? ` ${sinif}` : ""}"></i>`;
export const zamanIskelet = (adlar, mini = false) => `<figure class="kp-zg kp-iskelet${mini ? " kp-mini" : ""}" aria-busy="true" aria-label="Geçmiş yükleniyor" style="--kp-zg-boy:${SERIT_BOY(adlar.length)}px">${adlar.map((a) => `<div class="kp-zg-serit">
    ${mini ? "" : `<div class="kp-zg-bas"><span>${kacir(a)}</span><strong>${ip("kp-zg-isk-deger")}</strong><small class="kp-zg-tepe-yazi" aria-hidden="true">\u00a0</small></div>`}
    <div class="kp-zg-alan">${ip("kp-zg-isk-alan")}</div></div>`).join("")}
    ${mini ? "" : `<div class="kp-zg-x"></div>`}</figure>`;

// İskeletin en kısa görünümü: 300 ms'de belirir (CSS), belirdiyse en az 400 ms kalır. bas: yüklemenin başladığı an
// (performance.now()); dönen süre kadar beklenip veri öyle çizilir. Kısa yüklemede 0: iskelet hiç görünmemiştir
export const iskeletBekle = (bas) => {
    const gecen = performance.now() - bas;
    return gecen > 300 && gecen < 700 ? 700 - gecen : 0;
};
