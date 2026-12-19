// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Yerleşim: yan yana sütunların dibini eşitler. Ürün çizimden ve kart boyu her değiştiğinde önce yerlesimSifirla(kok), kendi
//     düzenlemelerinden sonra dipEsitle(kok) çağırır; kök sayfa ızgarasıdır. Liste kırpılmaz, kartta boşluk açılmaz: fark önce
//     grafiklere, sonra ürünün işaretlediği satır listelerine ([data-satir-esner], satır kuralı payı --satir-ek ile alır) gider ===

// Yan yana kutuların kalan dip farkı karttaki grafiklere gider: zaman grafiğinin çizim alanı (kit .kp-zg-alan) ve satır eğrisi
// (.kp-egri, .kp-egri-bos). Kart esner ama boşluk kalmaz, fark çizgiye gider (Sunucular üç host kartı 59–111 px, Ağ NextDNS
// 42–47 px; Docker En çok tüketen 26–30 px). Grafik en çok kendi boyu kadar büyür; satırdaki eğri satırın yazı boyunu
// geçene dek satırı uzatmaz, bu yüzden dağıtım dip eşitlenene dek birkaç tur sürer
const GRAFIK = ".kp-zg:not(.kp-mini) .kp-zg-alan, .kp-egri, .kp-egri-bos";
export const grafikPayi = (kutu) => [...kutu.querySelectorAll(GRAFIK)].reduce((t, a) => t + a.getBoundingClientRect().height, 0);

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
    payKipi(kok);
}

// Ad ve değerden oluşan pay listesinde (liste.css [data-pay]) çubuk adın yanında 16 px'e kısaldığı hâlde bir ad iki satıra
// iniyorsa çubuk satırın altına iner. Karar satır başına değil kart başına: kartın listelerinden biri alta inerse hepsi iner (Ağ
// NextDNS'te yan yana iki kardeş liste ayrı kipteydi). Adın sığması en uzun adın boyundan gelir, CSS ölçemez: ad hücresi değer
// hücresinden uzunsa ad kırılmıştır
function payKipi(kok) {
    const listeler = [...kok.querySelectorAll(".kp-satirlar:has(> [data-pay])")];
    listeler.forEach((l) => delete l.dataset.payAlt);
    const kirik = (l) => [...l.children].some((s) => s.matches("[data-pay]") && s.children.length === 2
        && s.firstElementChild.offsetHeight > s.lastElementChild.offsetHeight * 1.5);
    const kaplar = new Set(listeler.filter(kirik).map((l) => l.closest(".kp-kart") || l));
    for (const l of listeler) if (kaplar.has(l.closest(".kp-kart") || l)) l.dataset.payAlt = "";
}

// Kökün aynı üst kenardaki dar çocukları (sütun çifti, eş kartlar) en uzununun dibine uzar. Sütun sarmalayıcısı ızgara satırına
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
