// Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.
// === Arama, sıralama, sayfalama, CSV ve baskı. Satırlar sayfada hazırdır: betiksiz açılışta tablo bütün kayıtlarıyla görünür ===
(() => {
    const PAGE     = 100;
    const $        = (id) => document.getElementById(id);
    const body     = document.querySelector(".kp-tablo tbody");
    const heads    = [...document.querySelectorAll(".kp-tablo th")];
    const names    = heads.map((head) => head.textContent);
    const numeric  = heads.map((head) => head.classList.contains("kp-sayi"));
    const collator = new Intl.Collator("tr", { numeric : true, sensitivity : "base" });
    const count    = new Intl.NumberFormat("tr");
    // İşaret ve büyük/küçük harf ayırmaz: "isik" yazan "Işık"ı bulur
    const fold     = (text) => text.toLocaleLowerCase("tr").replaceAll("ı", "i").normalize("NFD").replace(/\p{M}/gu, "");
    const number   = (text) => Number(text.replaceAll(".", "").replace(",", "."));
    const rows     = [...body.rows].map((node) => {
        const cells = [...node.cells].map((cell) => cell.textContent.replaceAll("\u00a0", " ")).map((text) => text === "—" ? "" : text);
        return { node, cells, key : fold(cells.join(" ")) };
    });
    let found = rows, page = 0, sort = null;

    const draw = () => {
        const pages = Math.max(1, Math.ceil(found.length / PAGE));
        page = Math.min(page, pages - 1);
        body.replaceChildren(...found.slice(page * PAGE, (page + 1) * PAGE).map((row) => row.node));
        $("sayi").textContent = found.length === rows.length ? `${count.format(rows.length)} kayıt` : `${count.format(rows.length)} kayıttan ${count.format(found.length)}`;
        $("bos").hidden       = found.length > 0;
        document.querySelector(".kp-tablo-kap").hidden = !found.length;
        document.querySelector(".kp-sayfalama").hidden = pages < 2;
        $("sayfa").textContent = `${count.format(page + 1)} / ${count.format(pages)}`;
        $("onceki").disabled   = !page;
        $("sonraki").disabled  = page === pages - 1;
    };

    const update = () => {
        const words = fold($("ara").value).split(/\s+/).filter(Boolean);
        found = rows.filter((row) => words.every((word) => row.key.includes(word)));
        if (sort) {
            const { column, down } = sort;
            const order = numeric[column]
                ? (a, b) => number(a.cells[column]) - number(b.cells[column])
                : (a, b) => collator.compare(a.cells[column], b.cells[column]);
            // Boş değer iki yönde de sonda kalır
            found.sort((a, b) => !a.cells[column] - !b.cells[column] || (down ? -1 : 1) * order(a, b));
        }
        page = 0;
        draw();
    };

    const sortBy = (column, down) => {
        sort = { column, down };
        heads.forEach((head, index) => index === column ? head.setAttribute("aria-sort", down ? "descending" : "ascending") : head.removeAttribute("aria-sort"));
        $("sirala").value = `${column}:${down}`;
        update();
    };

    heads.forEach((head, column) => {
        const button = Object.assign(document.createElement("button"), { type : "button", className : "lh-sutun", textContent : names[column] });
        // Sayı sütunu ilk tıkta büyükten küçüğe: listede aranan en yüksek değerdir
        button.addEventListener("click", () => sortBy(column, sort?.column === column ? !sort.down : numeric[column]));
        head.replaceChildren(button);
    });
    $("sirala").append(new Option("Sırala", "", true, true), ...names.flatMap((name, column) =>
        (numeric[column] ? [["çoktan aza", true], ["azdan çoğa", false]] : [["A-Z", false], ["Z-A", true]]).map(([label, down]) => new Option(`${name}, ${label}`, `${column}:${down}`))));
    $("sirala").options[0].disabled = true;
    $("sirala").addEventListener("change", (event) => { const [column, down] = event.target.value.split(":"); sortBy(Number(column), down === "true"); });

    const turn = (step) => { page += step; draw(); document.querySelector(".kp-kart").scrollIntoView({ block : "start" }); };
    $("ara").addEventListener("input", update);
    $("onceki").addEventListener("click", () => turn(-1));
    $("sonraki").addEventListener("click", () => turn(1));

    // Baskıya aramadaki bütün kayıtlar girer, ekrandaki sayfa değil
    addEventListener("beforeprint", () => body.replaceChildren(...found.map((row) => row.node)));
    addEventListener("afterprint", draw);
    $("yazdir").addEventListener("click", () => print());

    // Hücredeki metin tablo programında formül olarak çalışmaz
    const quote = (text) => `"${(/^([=+\-\t\r]|@.*\()/.test(text) ? `'${text}` : text).replaceAll('"', '""')}"`;
    $("csv").addEventListener("click", () => {
        const lines = [names.map(quote), ...found.map((row) => row.cells.map((text, column) => numeric[column] ? text.replaceAll(".", "") : quote(text)))];
        // BOM ve noktalı virgül: Türkçe Excel harfleri ve sütunları kendiliğinden tanır
        const link = Object.assign(document.createElement("a"), { href : URL.createObjectURL(new Blob(["\ufeff" + lines.map((line) => line.join(";")).join("\r\n")], { type : "text/csv" })), download : `${document.title.replace(/[\\/:*?"<>|]/g, "")}.csv` });
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    });

    document.querySelectorAll(".kp-ust-eylem, .kp-ara, .lh-sirala").forEach((node) => { node.hidden = false; });
    draw();
})();
