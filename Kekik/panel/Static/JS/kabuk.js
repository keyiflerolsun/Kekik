// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Kabuk: sekme şeridinin taşma kenarı ve etkin sekmenin görünürlüğü, kabuğun klavye kısayolları, kopuk akış şeridi ===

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
    // ortada iki yanı da görünür, kenar maskesi (kabuk.css, 36 px) etkin sekmeye değmez. Tarayıcı kaymayı uçlarda sınırlar
    serit.scrollLeft += (e.left + e.right) / 2 - (s.left + s.right) / 2;
};
const seritler = new WeakMap();
export function sekmeSeridi(serit) {
    let durum = seritler.get(serit);
    if (!durum) {
        durum = { elle : false, etkin : null };
        durum.izle = new ResizeObserver(() => {
            if (!durum.elle) ortala(serit);
            tasmaIzle(serit);
        });
        for (const olay of ["pointerdown", "wheel", "keydown"]) serit.addEventListener(olay, () => { durum.elle = true; }, { passive : true });
        seritler.set(serit, durum);
    }
    const ad = serit.querySelector('[aria-current="page"]')?.getAttribute("href") || "";
    if (durum.etkin !== ad) {
        durum.etkin = ad;
        durum.elle  = false;
        ortala(serit);
    }
    // Yeniden çizimde eski sekmeler gözlemde kalmasın: önce bütün gözlem bırakılır, yalnız güncel sekmeler izlenir
    durum.izle.disconnect();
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

// Kopuk akış: kısa kopmada (KOPUK_SERIT_SN altı) yalnız ürünün alt çubuğu söyler; kopma uzayınca içeriğin üstünde ince gri şerit
// (renk dilinde gri: veri yok) verinin yaşını sayar ve "Şimdi bağlan" sunar. Ürün her saniye çağırır: kopukSn kopmanın süresi
// (bağlıyken null), yasSn son verinin yaşı, baglan yeniden bağlanma işlevi. Yapı bir kez kurulur, sonra yalnız yaş yazılır
// (her saniye yeniden yazılan düğme odağı ve üzerine gelme hâlini yitiriyordu)
export const KOPUK_SERIT_SN = 30;
export const kopukYazisi    = (yasSn) => `Bağlantı koptu · ${bitisik("son", "veri", sure(yasSn), "önce")}`;
export function kopukSeridi(serit, { kopukSn, yasSn, baglan }) {
    serit.hidden = kopukSn == null || kopukSn < KOPUK_SERIT_SN;
    if (serit.hidden) return;
    if (!serit.dataset.kpBagli) {
        serit.dataset.kpBagli = "1";
        serit.classList.add("kp-kopuk-serit");
        serit.innerHTML = `<span class="kp-nokta kp-gri"></span><span class="kp-kopuk-yazi"></span><button type="button" class="kp-kopuk-baglan">Şimdi bağlan</button>`;
        serit.querySelector("button").addEventListener("click", () => serit.kpBaglan?.());
    }
    serit.kpBaglan = baglan;
    serit.querySelector(".kp-kopuk-yazi").textContent = kopukYazisi(yasSn);
}
