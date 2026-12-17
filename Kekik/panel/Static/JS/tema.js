// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Tema düğmesi: seçim kaydedilir ve sistemin tercihini ezer; seçim yokken sistem değişince sayfa onu izler. İlk değer
// tema.html.j2 tema_betigi'nden gelir ===

const SISTEM = matchMedia("(prefers-color-scheme: light)");

const uygula = (tema, renk) => {
    document.documentElement.dataset.tema = tema;
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta && renk) meta.content = renk[tema];
    const dugme = document.getElementById("tema");
    dugme.setAttribute("aria-pressed", String(tema === "acik"));
    // Simge geçerli temayı gösterir (koyuda ay); hedef temanın güneşi koyu bantta küçük boyda dişli gibi okunuyordu. Eylem etikette
    dugme.querySelector("i").className = `fa-solid ${tema === "acik" ? "fa-sun" : "fa-moon"}`;
    dugme.setAttribute("aria-label", tema === "acik" ? "Koyu tema" : "Açık tema");
};

// renk: tarayıcı çubuğunun iki temadaki rengi ({ koyu, acik }, ürünün meta theme-color'ı); verilmezse meta değişmez
export const temaBaglan = (renk = null) => {
    uygula(document.documentElement.dataset.tema, renk);
    document.getElementById("tema").addEventListener("click", () => {
        const tema = document.documentElement.dataset.tema === "acik" ? "koyu" : "acik";
        localStorage.setItem("tema", tema);
        uygula(tema, renk);
    });
    SISTEM.addEventListener("change", (e) => localStorage.getItem("tema") || uygula(e.matches ? "acik" : "koyu", renk));
};
