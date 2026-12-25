// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Yerleşim: yan yana sütunların dibini eşitler. Ürün çizimden ve kart boyu her değiştiğinde önce yerlesimSifirla(kok), kendi
//     düzenlemelerinden sonra dipEsitle(kok) çağırır; kök sayfa ızgarasıdır. Liste kırpılmaz, kartta boşluk açılmaz: fark önce
//     grafiklere, sonra ürünün işaretlediği satır listelerine ([data-satir-esner], satır kuralı payı --satir-ek ile alır) gider ===

// Yan yana kutuların kalan dip farkı karttaki grafiklere gider: zaman grafiğinin çizim alanı (kit .kp-zg-alan) ve satır eğrisi
// (.kp-egri, .kp-egri-bos). Kart esner ama boşluk kalmaz, fark çizgiye gider (Sunucular üç host kartı 59–111 px, Ağ NextDNS
// 42–47 px; Docker En çok tüketen 26–30 px). Grafik en çok kendi boyu kadar büyür; satırdaki eğri satırın yazı boyunu
// geçene dek satırı uzatmaz, bu yüzden dağıtım dip eşitlenene dek birkaç tur sürer
const GRAFIK = ".kp-zg:not(.kp-mini) .kp-zg-alan, .kp-egri, .kp-egri-bos";
// Kutunun grafik payı: grafiklere tavan verilir, boy farkı okunur, eski boy geri konur. Boylar toplanmaz: çok sütunlu listede yan yana
// eğriler kutuyu bir kez uzatır, toplam payı gerçeğin iki katından çok gösteriyordu (Lab Web 1920: 196 px dip farkı kapanır sanıldı)
export function grafikPayi(kutu) {
    const ogeler = [...kutu.querySelectorAll(GRAFIK)];
    if (!ogeler.length) return 0;
    const once   = kutu.getBoundingClientRect().height;
    const eski   = ogeler.map((o) => o.style.height);
    const boylar = ogeler.map((o) => o.getBoundingClientRect().height);
    ogeler.forEach((o, i) => { o.style.height = `${2 * boylar[i]}px`; });
    const pay = kutu.getBoundingClientRect().height - once;
    ogeler.forEach((o, i) => { o.style.height = eski[i]; });
    return pay;
}

// Grafiğin karşılayamadığı farkı kutunun işaretli satır listeleri ([data-satir-esner]) alır: bütün listelerin bütün satırlarına
// eşit pay, satır başına en çok 8 px (yazı ve ritim sabit; Docker 1440 işlerinde 26–45 px fark 4 px'le kapanmıyordu, Karar 1920
// Meili kaynaklar + akış 16 satırda 55 px). Grafikli kartın listesi grafik tavana dayanınca esner: önce grafik büyür, ama tavandaki
// grafikle kalan fark kapanmıyordu (Ağ 1920 NextDNS: grafikler 104 px tavanda, 27 px açık). Kutunun boyu payla ölçülür: yan yana
// listelerde dibi uzunu, çok sütunlu listede ilk sütun belirler
const SATIR_EN_COK = 8;
const tavanda      = (o) => o.dataset.tabanBoy && o.getBoundingClientRect().height >= 2 * o.dataset.tabanBoy - 0.5;
const esnerListeler = (kutu) => [...kutu.querySelectorAll("[data-satir-esner]")]
    .filter((l) => l.children.length && [...(l.closest(".kp-kart")?.querySelectorAll(GRAFIK) || [])].every(tavanda));
const satirEkle     = (listeler, ek) => listeler.forEach((l) => l.style.setProperty("--satir-ek", `${ek}px`));
// Kutunun satır payı: bütün listelere tavan verilir, boy farkı okunur, eski pay geri konur
export function satirPayi(kutu) {
    const listeler = esnerListeler(kutu);
    if (!listeler.length) return 0;
    const simdi = parseFloat(listeler[0].style.getPropertyValue("--satir-ek")) || 0;
    const once  = kutu.getBoundingClientRect().height;
    satirEkle(listeler, SATIR_EN_COK);
    const pay = kutu.getBoundingClientRect().height - once;
    satirEkle(listeler, simdi);
    return pay;
}
function satirEsnet(kutu, fark) {
    const listeler = esnerListeler(kutu);
    if (!listeler.length) return;
    const simdi = parseFloat(listeler[0].style.getPropertyValue("--satir-ek")) || 0;
    const pay   = satirPayi(kutu);
    if (pay > 0) satirEkle(listeler, Math.min(SATIR_EN_COK, simdi + fark * (SATIR_EN_COK - simdi) / pay));
}

// Önce grafik (tavanı kendi boyunun iki katı), tavana dayanınca satırlar
function grafikBuyut(kutu, fark) {
    const ogeler = [...kutu.querySelectorAll(GRAFIK)].filter((o) => !tavanda(o));
    if (!ogeler.length) return satirEsnet(kutu, fark);
    for (const o of ogeler) {
        o.dataset.ilkBoy ??= o.style.height;
        o.dataset.tabanBoy ??= o.getBoundingClientRect().height;
        const taban = +o.dataset.tabanBoy, simdi = o.getBoundingClientRect().height;
        o.style.height = `${Math.min(2 * taban, simdi + fark / ogeler.length)}px`;
    }
}

export function yerlesimSifirla(kok) {
    for (const o of kok.querySelectorAll("[data-taban-boy]")) {
        o.style.height = o.dataset.ilkBoy;
        delete o.dataset.ilkBoy;
        delete o.dataset.tabanBoy;
    }
    kok.querySelectorAll("[data-satir-esner]").forEach((l) => l.style.removeProperty("--satir-ek"));
    listeKipi(kok);
}

// Satır listelerinin kipi ölçüyle seçilir; kabı değişen (başka sütuna akan) kart için ürün yeniden çağırır
export function listeKipi(kok) {
    sutunKipi(kok);
    payKipi(kok);
}

// Ad ile değer arası (değersiz satırda satırın sağı) BOSLUK px'i geçen liste yan yana sütunlara bölünür (liste.css [data-sutun]).
// 2–3 satırlık liste tek satıra iner, uzun liste boşluğu kapatan en az sütuna bölünür; sütunda da boşluk kalıyorsa ya da içerik yarıya
// sığmıyorsa değer adın altına geçer (rakam bloğu, [data-sutun="alt"]). Tek satırlık ve araya ölçü (pay çubuğu, eğri, ürünün
// [data-olcu] çubuğu) giren liste ile sütunu CSS'te sabit liste (kp-sutunlu) bölünmez. İçerik ölçülür, CSS bilemez
const BOSLUK = 240;
const OLCULU = `[data-pay], .kp-egilim, ${GRAFIK}`;
function icerik(hucre) {
    const r = document.createRange();
    r.selectNodeContents(hucre);
    return r.getBoundingClientRect();
}
// [sütun sayısı, kip]; bölünmeyen listede null
function sutunSec(liste) {
    const satirlar = [...liste.children].filter((s) => s.matches(".kp-satir") && s.offsetHeight);
    if (satirlar.length < 2 || satirlar.length < liste.children.length || liste.matches("[data-olcu], .kp-sutunlu") || liste.querySelector(OLCULU)) return null;
    const en       = liste.clientWidth;
    const ara      = parseFloat(getComputedStyle(liste).getPropertyValue("--kp-sutun-ara"));
    // Değer hücresi yok ya da boşsa satırın sağı
    const degerSol = (s) => {
        const r = s.children[1] && icerik(s.children[1]);
        return r?.width ? r.left : s.getBoundingClientRect().right;
    };
    const aralar   = satirlar.map((s) => degerSol(s) - icerik(s.children[0]).right);
    const acik     = Math.max(...aralar), dolu = en - Math.min(...aralar);
    const sutunEni = (k) => (en - (k - 1) * ara) / k;
    const sigar    = (k) => sutunEni(k) >= dolu + 10;
    const kalan    = (k) => acik - en + sutunEni(k);
    if (acik <= BOSLUK) return null;
    // Son sütunu dolmayan sayı elenir: 5 satır dört sütunda üçünü doldurur, liste kartın sağına varmaz
    const n = satirlar.length;
    const adaylar = satirlar.map((_, i) => i + 1).filter((k) => k === 1 || (sigar(k) && Math.ceil(n / Math.ceil(n / k)) === k));
    const k = (n > 3 && adaylar.find((a) => kalan(a) <= BOSLUK)) || adaylar.at(-1);
    return [k, kalan(k) > BOSLUK ? "alt" : ""];
}
function sutunKipi(kok) {
    const listeler = [...kok.querySelectorAll(".kp-satirlar")];
    listeler.forEach((l) => delete l.dataset.sutun);
    const secimler = listeler.map(sutunSec);
    listeler.forEach((l, i) => {
        if (!secimler[i]) return;
        const [k, kip] = secimler[i];
        l.dataset.sutun = kip;
        l.style.setProperty("--kp-sutun", k);
        l.style.setProperty("--kp-sira", Math.ceil(l.children.length / k));
    });
}

// Pay listesinde (liste.css [data-pay]) çubuk sütunu en dar boyuna indiği hâlde bir ad iki satıra iniyorsa çubuk satırın altına iner.
// Karar kart başına: listelerinden biri alta inerse hepsi iner (yan yana iki kardeş liste ayrı kipte kalmaz). Adın sığması en uzun
// adın boyundan gelir, CSS ölçemez: ad hücresi değer hücresinden uzunsa ad kırılmıştır
function payKipi(kok) {
    const listeler = [...kok.querySelectorAll(".kp-satirlar:has(> [data-pay])")];
    listeler.forEach((l) => delete l.dataset.payAlt);
    const kirik = (l) => [...l.children].some((s) => s.matches("[data-pay]")
        && s.firstElementChild.offsetHeight > s.lastElementChild.offsetHeight * 1.5);
    const kaplar = new Set(listeler.filter(kirik).map((l) => l.closest(".kp-kart") || l));
    for (const l of listeler) if (kaplar.has(l.closest(".kp-kart") || l)) l.dataset.payAlt = "";
}

// Kökün aynı üst kenardaki dar çocukları (sütun çifti, eş kartlar) en uzununun dibine uzar. Sütun wrapper'ı ızgara satırına
// uzar: dibi son kartının altıdır (Lab kare.py ölçüsüyle aynı)
export function dipEsitle(kok) {
    if (!kok) return;
    const en = kok.getBoundingClientRect().width, gruplar = new Map();
    for (const el of kok.children) {
        const r = el.getBoundingClientRect();
        if (!r.height || r.width >= en * 0.85) continue;
        const ust = Math.round(r.top);
        gruplar.set(ust, [...(gruplar.get(ust) || []), el]);
    }
    const dip = (el) => (!el.classList.contains("kp-kart") && el.lastElementChild ? el.lastElementChild : el).getBoundingClientRect().bottom;
    for (const kutular of gruplar.values()) {
        if (kutular.length < 2) continue;
        for (let tur = 0; tur < 6; tur++) {
            const hedef = Math.max(...kutular.map(dip));
            const eksik = kutular.filter((el) => hedef - dip(el) >= 1);
            if (!eksik.length) break;
            for (const el of eksik) grafikBuyut(el, hedef - dip(el));
        }
    }
}
