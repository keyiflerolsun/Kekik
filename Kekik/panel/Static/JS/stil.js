// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Çizim: HTML kaba yazılır, bileşenlerin hesaplanan ölçüleri (sütun boyu, pay, konum) CSSOM ile verilir ===

// style özniteliği `style-src 'self'` olan sayfada hiç uygulanmaz (sütunlar 2 px kalıyordu), CSSOM ataması her sayfada geçerlidir.
// Öznitelik HTML'den ayrılıp aynı görevde geri verildiği için arada ölçüsüz kare çizilmez ve hemen ardından ölçüm yapılabilir.
// Metindeki tırnak `kacir` ile kaçırılmıştır: eşleşme yalnız gerçek öznitelikte olur
export const htmlYaz = (kap, html) => {
    kap.innerHTML = html.replaceAll(' style="', ' data-kp-stil="');
    kap.querySelectorAll("[data-kp-stil]").forEach((el) => {
        el.style.cssText = el.dataset.kpStil;
        delete el.dataset.kpStil;
    });
};
