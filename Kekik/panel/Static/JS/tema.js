// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Tema düğmesi: seçim kaydedilir ve sistemin tercihini ezer; seçim yokken sistem, seçim başka sekmede
// değişince sayfa onu izler. İlk değer tema.html.j2 tema_betigi'nden ya da satır içi betik çalıştırmayan sayfada ürünün head
// betiğindeki temaIlk'ten gelir ===

const SISTEM = matchMedia("(prefers-color-scheme: light)");

// Tercihin durduğu yer: oku() "acik", "koyu" ya da seçim yoksa boş döner, yaz(tema) kaydeder. Tercihi sitesiyle ortak olan ürün
// kendi çiftini verir: anahtarı, değer adları ve ikinci saklama yeri (çerez) onundur
const YEREL = { oku : () => localStorage.getItem("tema"), yaz : (tema) => localStorage.setItem("tema", tema) };

const secili = (depo) => depo.oku() || (SISTEM.matches ? "acik" : "koyu");

// tema_betigi'nin dış dosya karşılığı: ürün bunu CSS'ten önce, ertelenmeyen kendi betiğinde çağırır
export const temaIlk = (depo = YEREL) => { document.documentElement.dataset.tema = secili(depo); };

const uygula = (tema, renk) => {
    document.documentElement.dataset.tema = tema;
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta && renk) meta.content = renk[tema];
    const dugme = document.getElementById("tema");
    dugme.setAttribute("aria-pressed", String(tema === "acik"));
    // Simge iki temada aynı yarım daire (tema işareti); güneş küçük boyda dişli gibi okunup ayarlarla karışıyordu. Geçerli tema
    // aria-pressed'de, eylem etikette
    dugme.setAttribute("aria-label", tema === "acik" ? "Koyu tema" : "Açık tema");
};

// renk: tarayıcı çubuğunun iki temadaki rengi ({ koyu, acik }, ürünün meta theme-color'ı); verilmezse meta değişmez
export const temaBaglan = (renk = null, depo = YEREL) => {
    uygula(document.documentElement.dataset.tema, renk);
    document.getElementById("tema").addEventListener("click", () => {
        const tema = document.documentElement.dataset.tema === "acik" ? "koyu" : "acik";
        depo.yaz(tema);
        uygula(tema, renk);
    });
    SISTEM.addEventListener("change", () => uygula(secili(depo), renk));
    // Tercih başka sekmede değişince sayfa ve düğmesi onu izler
    addEventListener("storage", () => uygula(secili(depo), renk));
    // Geri/ileri önbelleğinden dönen sayfa durduğu sürede değişen tercihin olayını almamıştır
    addEventListener("pageshow", (e) => { if (e.persisted) uygula(secili(depo), renk); });
};
