// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Kabuk: sekme şeridinin taşma kenarı ve etkin sekmenin görünürlüğü, kopuk akış şeridi ===

import { bitisik, sure } from "./bicim.js";

// Yatay kayan kutunun kaydırılabilen kenarı solar (kp-sol-tasma, kp-sag-tasma; kabuk.css .kp-yatay-solma): sekme şeridi ve ürünün
// kayan içeriği (günlüğün kutu çizimli satırları) aynı işareti kullanır. Kenar ipucusuz kesilince içeriğin sürdüğü okunmuyordu
// (390'da günlük kutusu "kull" diye bitiyordu). Kaydırmada ve pencere boyunda yeniden okunur; ürün içerik değişince yeniden çağırır
const tasmaOku = (kutu) => {
    kutu.classList.toggle("kp-sol-tasma", kutu.scrollLeft > 0.5);
    kutu.classList.toggle("kp-sag-tasma", kutu.scrollLeft + kutu.clientWidth < kutu.scrollWidth - 1);
};
addEventListener("resize", () => document.querySelectorAll(".kp-yatay-solma, .kp-sekme-akis").forEach(tasmaOku), { passive : true });
export function tasmaIzle(kutu) {
    if (!kutu.dataset.kpTasma) {
        kutu.dataset.kpTasma = "1";
        kutu.addEventListener("scroll", () => tasmaOku(kutu), { passive : true });
    }
    tasmaOku(kutu);
}

// Şerit taşınca kaydırılabilen kenar solar (tasmaIzle). Ok ve yumuşak kayma yok (kullanıcıyı yoruyordu): etkin
// sekme (aria-current) yalnız açılışta ve sayfa değişince, animasyonsuz şeridin ortasına konur; aynı sayfanın yeniden çiziminde
// şerit kullanıcının bıraktığı yerde kalır. Dar ekranda etkin sekme şeridin dışında kalıyor, hangi sayfada olunduğu
// görünmüyordu. serit kayan iç şerittir (.kp-sekme-akis); ürün sekmeleri her çizdiğinde çağırır
export function sekmeSeridi(serit) {
    if (!serit.dataset.kpBagli) {
        serit.dataset.kpBagli = "1";
        // Yazı tipi gelmeden ölçülen şerit dardır: taşma ve etkin sekmenin yeri yazı tipi yüklenince yeniden okunur
        document.fonts?.ready.then(() => {
            serit.dataset.kpEtkin = "";
            sekmeSeridi(serit);
        });
    }
    const etkin = serit.querySelector('[aria-current="page"]');
    const ad    = etkin?.getAttribute("href") || "";
    if (etkin && serit.dataset.kpEtkin !== ad) {
        serit.dataset.kpEtkin = ad;
        const [s, e] = [serit.getBoundingClientRect(), etkin.getBoundingClientRect()];
        // Etkin sekme şeridin ortasında: kenara yaslanınca yanındaki sekme maskede yarım harfle kesik okunuyordu ("We|", "enel");
        // ortada iki yanı da görünür, kenar maskesi (kabuk.css, 36 px) etkin sekmeye değmez. Tarayıcı kaymayı uçlarda sınırlar
        serit.scrollLeft += (e.left + e.right) / 2 - (s.left + s.right) / 2;
    }
    tasmaIzle(serit);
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
