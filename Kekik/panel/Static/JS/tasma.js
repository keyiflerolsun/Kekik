// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Kayan kutunun kaydırılabilen kenarı solar: yatayda kp-sol-tasma / kp-sag-tasma (kabuk.css .kp-yatay-solma, sekme şeridi,
// günlüğün kutu çizimli satırları), dikeyde kp-ust-tasma / kp-alt-tasma (.kp-dikey-solma, komut paleti listesi). Kenar ipucusuz
// kesilince içeriğin sürdüğü okunmuyordu (390'da günlük kutusu "kull" diye, paletin son öğesi dip şeridinde yarım bitiyordu).
// Kaydırmada ve pencere boyunda yeniden okunur; ürün içerik değişince yeniden çağırır ===

const tasmaOku = (kutu) => {
    kutu.classList.toggle("kp-sol-tasma", kutu.scrollLeft > 0.5);
    kutu.classList.toggle("kp-sag-tasma", kutu.scrollLeft + kutu.clientWidth < kutu.scrollWidth - 1);
    kutu.classList.toggle("kp-ust-tasma", kutu.scrollTop > 0.5);
    kutu.classList.toggle("kp-alt-tasma", kutu.scrollTop + kutu.clientHeight < kutu.scrollHeight - 1);
};
// Klavyeyle gelinen öğe bütünüyle görünür: tarayıcı bir ucu görünen öğeyi odaklarken kutuyu kaydırmıyor, 390'da süzgeç çipinin 40-50 px'i
// dışarıda kalıyordu. Yalnız klavye odağında (:focus-visible): basarken kayan şerit dokunulan öğeyi parmağın altından çekerdi
const odagiGoster = ({ target }) => { if (target.matches(":focus-visible")) target.scrollIntoView({ block : "nearest", inline : "nearest" }); };
// Pencere boyu dinleyicisi ilk izlenen kutuyla kurulur: modül içe aktarılınca yan etki yok (palet araması DOM'suz da yüklenir)
let boyIzleniyor = false;

export function tasmaIzle(kutu) {
    if (!boyIzleniyor) {
        boyIzleniyor = true;
        addEventListener("resize", () => document.querySelectorAll("[data-kp-tasma]").forEach(tasmaOku), { passive : true });
    }
    if (!kutu.dataset.kpTasma) {
        kutu.dataset.kpTasma = "1";
        kutu.addEventListener("scroll", () => tasmaOku(kutu), { passive : true });
        kutu.addEventListener("focusin", odagiGoster);
    }
    tasmaOku(kutu);
}
