// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Kabuk: sekme şeridinin taşma kenarı ve etkin sekmenin görünürlüğü ===

// Şerit taşınca taşan kenar solar (kp-sol-tasma, kp-sag-tasma); etkin sekme şeridin görünen kısmına kaydırılır. Ürün sekmeleri her
// çizdiğinde çağırır
export function sekmeSeridi(serit) {
    const tasma = () => {
        serit.classList.toggle("kp-sol-tasma", serit.scrollLeft > 0);
        serit.classList.toggle("kp-sag-tasma", serit.scrollLeft + serit.clientWidth < serit.scrollWidth - 1);
    };
    const etkin = serit.querySelector("[aria-current]");
    if (etkin) serit.scrollLeft = etkin.offsetLeft - (serit.clientWidth - etkin.offsetWidth) / 2;
    if (!serit.dataset.kpBagli) {
        serit.dataset.kpBagli = "1";
        serit.addEventListener("scroll", tasma, { passive : true });
        addEventListener("resize", tasma, { passive : true });
    }
    tasma();
}
