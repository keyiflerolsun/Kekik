// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Kabuk: sekme şeridinin taşma kenarı ve etkin sekmenin görünürlüğü, kabuğun klavye kısayolları, uzun kopmanın eşiği ===

import { bitisik, sure } from "./bicim.js";
import { paletAc } from "./palet.js";
import { tasmaIzle } from "./tasma.js";

// Şerit taşınca kaydırılabilen kenar solar (tasmaIzle). Ok ve yumuşak kayma yok (kullanıcıyı yoruyordu): etkin
// sekme (aria-current) açılışta ve sayfa değişince, animasyonsuz şeridin ortasına konur. Dar ekranda etkin sekme şeridin dışında
// kalıyor, hangi sayfada olunduğu görünmüyordu. Sekmelerin boyu sonradan değişirse (yazı tipi yüklenir, ürün sayı rozeti ekler)
// kullanıcı şeride dokunmadıkça yeniden ortalanır: rozet ortalamadan sonra gelince 320-820 px'te son sekmeler şeridin dışına itiliyordu.
// Dokunduktan sonra şerit kullanıcının bıraktığı yerde kalır. serit kayan iç şerittir (.kp-sekme-akis); ürün sekmeleri her
// çizdiğinde çağırır
const ortala = (serit) => {
    const etkin = serit.querySelector('[aria-current="page"]');
    if (!etkin) return;
    const [s, e] = [serit.getBoundingClientRect(), etkin.getBoundingClientRect()];
    // Etkin sekme şeridin ortasında: kenara yaslanınca yanındaki sekme maskede yarım harfle kesik okunuyordu ("We|", "enel");
    // ortada iki yanı da görünür, kenar maskesi (kabuk.css, 28 px) etkin sekmeye değmez. Tarayıcı kaymayı uçlarda sınırlar
    serit.scrollLeft += (e.left + e.right) / 2 - (s.left + s.right) / 2;
};
// Sekmenin iç boşluğu şeride göre seçilir, etkin sekmeye bağlı değildir: sayfa değişince sekmeler oynamaz. Sığan en geniş boşluk kalır,
// şerit kaymaz. Sığmıyorsa solma yalnız üzerinde harf varsa okunur (kenar iki sekmenin arasına düşünce şerit bitmiş görünür): şeridin
// başında ve sonunda solan kenara en çok metin düşüren boşluk alınır, eşitlikte 12 px'e yakın olan
const SIGAN = [12, 11, 10, 9, 8];
const KESEN = [12, 11, 13, 10, 14, 9, 15, 8, 16];
const solan = (serit, pay) => {
    const sol     = serit.getBoundingClientRect().left - serit.scrollLeft;
    const metin   = [...serit.children].map((sekme) => sekme.getBoundingClientRect()).map((r) => [r.left - sol + pay, r.right - sol - pay]);
    const ortusen = (bas, son) => metin.reduce((toplam, [a, b]) => toplam + Math.max(0, Math.min(b, son) - Math.max(a, bas)), 0);
    const [en, kayan] = [serit.clientWidth, serit.scrollWidth - serit.clientWidth];
    return Math.min(ortusen(en - 22, en - 6), ortusen(kayan + 6, kayan + 22));
};
const boslukSec = (serit) => {
    const payVer = (pay) => serit.style.setProperty("--kp-sekme-pay", `${pay}px`);
    for (const pay of SIGAN) {
        payVer(pay);
        if (serit.scrollWidth <= serit.clientWidth) return;
    }
    let iyi = [-1, KESEN[0]];
    for (const pay of KESEN) {
        payVer(pay);
        const metin = solan(serit, pay);
        if (metin > iyi[0]) iyi = [metin, pay];
    }
    payVer(iyi[1]);
};
const yerlestir = (serit) => { boslukSec(serit); ortala(serit); };
const seritler  = new WeakMap();
export function sekmeSeridi(serit) {
    let durum = seritler.get(serit);
    if (!durum) {
        durum = { elle : false, etkin : null };
        // Boşluk sekmenin boyunu değiştirir: gözlem turunun içinde değişirse tarayıcı "ResizeObserver loop" hatası yazar
        durum.izle = new ResizeObserver(() => requestAnimationFrame(() => {
            if (!durum.elle) yerlestir(serit);
            tasmaIzle(serit);
        }));
        for (const olay of ["pointerdown", "wheel", "keydown"]) serit.addEventListener(olay, () => { durum.elle = true; }, { passive : true });
        seritler.set(serit, durum);
    }
    const ad = serit.querySelector('[aria-current="page"]')?.getAttribute("href") || "";
    if (durum.etkin !== ad) {
        durum.etkin = ad;
        durum.elle  = false;
        yerlestir(serit);
    }
    // Yeniden çizimde eski sekmeler gözlemde kalmasın: önce bütün gözlem bırakılır, yalnız güncel sekmeler izlenir
    durum.izle.disconnect();
    durum.izle.observe(serit);
    for (const sekme of serit.children) durum.izle.observe(sekme);
    tasmaIzle(serit);
}

// Kabuğun kısayolları (bütün ürünlerde aynı tuş aynı işi yapar): Ctrl/Cmd+K her yerde, / yazı alanı dışında komut paletini açar
// (sayfada palet varsa; açıkken tuşları palet işler); 1-9 sırasıyla sekmeye gider (sekmenin <kbd> işareti bu sıradır). Sekme tuşu
// yazı alanında, değiştirici tuşla (tarayıcının kısayolu kalır), çekmece ya da pencere açıkken çalışmaz. git(adres): ürünün
// gezinme yolu (tek sayfalı üründe geçmişe yazar), verilmezse sayfa yüklenir
export function kisayolBagla({ git = (adres) => location.assign(adres) } = {}) {
    document.addEventListener("keydown", (e) => {
        const palet = document.getElementById("palet");
        const yazi  = e.target.closest?.("input, textarea, select, [contenteditable]");
        if (palet && (e.ctrlKey || e.metaKey) && e.key.toLocaleLowerCase("tr") === "k") { e.preventDefault(); return paletAc(); }
        if (palet?.open) return;
        if (palet && e.key === "/" && !yazi) { e.preventDefault(); return paletAc(); }
        if (!/^[1-9]$/.test(e.key) || yazi || e.ctrlKey || e.metaKey || e.altKey) return;
        if (document.body.classList.contains("kp-cekmece-acik") || document.querySelector(":modal")) return;
        const sekme = document.querySelectorAll(".kp-sekme")[Number(e.key) - 1];
        if (sekme && sekme.getAttribute("aria-current") !== "page") git(sekme.getAttribute("href"));
    });
}

// Kopmanın tek cümlesi, çekmecenin başında: yasSn son verinin yaşı
export const kopukYazisi = (yasSn) => `Bağlantı koptu · ${bitisik("son", "veri", sure(yasSn), "önce")}`;
