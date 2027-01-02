# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.panel satır içi stil ve betik kapalı sayfada: ölçüler CSSOM'dan, ilk tema ürünün verdiği depodan."""

from Kekik.panel import STATIC, TEMPLATES
from jinja2      import Environment, FileSystemLoader
import json, re, shutil, subprocess, unittest

STIL = """
globalThis.matchMedia = () => ({ matches : true, addEventListener() {} });
globalThis.document   = { documentElement : { dataset : {} }, querySelector : () => null, getElementById : () => dugme };
const dinleyen = {}, dugme = { ad : {}, addEventListener() {}, setAttribute(ad, deger) { this.ad[ad] = deger; } };
globalThis.addEventListener = (olay, islev) => { dinleyen[olay] = islev; };
const { htmlYaz } = await import("%s");
const { temaIlk, temaBaglan } = await import("%s");
// Tarayıcının yerine geçen kap: işaretli etiketleri öğe olarak verir
const kap = {
    set innerHTML(html) {
        this.html    = html;
        this.ogeler  = [...html.matchAll(/ data-kp-stil="([^"]*)"/g)].map((m) => ({ style : {}, dataset : { kpStil : m[1] } }));
    },
    querySelectorAll() { return this.ogeler; },
};
htmlYaz(kap, %s);
const tema = (secim) => { temaIlk({ oku : () => secim }); return document.documentElement.dataset.tema; };
let secim = "koyu";
temaIlk({ oku : () => secim });
temaBaglan(null, { oku : () => secim });
secim = "acik";
dinleyen.storage();
const sekme = [document.documentElement.dataset.tema, dugme.ad["aria-pressed"], dugme.ad["aria-label"]];
secim = "koyu";
dinleyen.pageshow({ persisted : false });
const taze = document.documentElement.dataset.tema;
dinleyen.pageshow({ persisted : true });
const donen = [taze, document.documentElement.dataset.tema];
console.log(JSON.stringify({
    sekme, donen,
    html  : kap.html,
    stil  : kap.ogeler.map((o) => o.style.cssText),
    kalan : kap.ogeler.flatMap((o) => Object.keys(o.dataset)),
    tema  : [tema("koyu"), tema(null)],
}));
"""

PALET = """
const oge = () => ({
    dataset : {}, classList : { toggle() {} }, scrollLeft : 0, scrollTop : 0, value : "",
    addEventListener() {}, setAttribute() {}, showModal() {}, focus() {}, querySelectorAll : () => [], set innerHTML(html) { this.html = html; },
});
const ogeler = Object.fromEntries(["palet", "palet-ac", "palet-girdi", "palet-liste", "palet-onizleme"].map((ad) => [ad, oge()]));
globalThis.document = { getElementById : (ad) => ogeler[ad] ?? null, querySelectorAll : () => [] };
globalThis.addEventListener = () => {};
const { paletKur, paletAc } = await import("%s");
const { suzgec, suzgecCubugu } = await import("%s");
const satirlar = [{ kimlik : "a", ad : "Genel", alt : "", sag : "" }, { kimlik : "b", ad : "Disk", alt : "node1", sag : "" }];
const bloklar = [{ baslik : "Sayfalar", grup : "s", ogeler : satirlar }];
paletKur({ hazir : () => true, ipucu : "", onizle : () => "", sec() {}, bloklar : () => ({ terimler : [], bloklar }) });
paletAc();
console.log(JSON.stringify({
    palet : ogeler["palet-liste"].html,
    cubuk : suzgecCubugu({ cipler : "", arama : '<input id="ara">', panel : "", id : "p" }),
    cipler : [false, true].map((tek) => suzgec({ ad : "x", etiket : "X", secenekler : [["a", "A"]], secili : "a", tek })),
}));
"""

# Kayan kutunun sahtesi: dinleyiciler olay adıyla saklanır, öğe kendisine istenen kaydırmayı yazar
TASMA = """
import { tasmaIzle } from "%s";
globalThis.addEventListener = () => {};
const dinle = {}, istenen = [];
const kutu  = { dataset : {}, classList : { toggle() {} }, addEventListener(ad, is) { (dinle[ad] ??= []).push(is); } };
const oge   = (klavye) => ({ matches : (secici) => klavye && secici === ":focus-visible", scrollIntoView : (secenek) => istenen.push(secenek) });
tasmaIzle(kutu);
tasmaIzle(kutu);
for (const klavye of [false, true]) dinle.focusin.forEach((is) => is({ target : oge(klavye) }));
console.log(JSON.stringify(istenen));
"""

# Sekme şeridinin sahtesi: sekmenin yeri metin genişliği, iç boşluk ve 2 px aralıktan hesaplanır, kayma uçlarda sınırlanır. Her genişlikte
# şeridin başında ve sonunda solan kenarın okunan bandına (6-22 px) düşen metin yazılır; `sabit`te boşluk hep 12 px kalırsa aynı ölçüm
SERIT = """
globalThis.addEventListener     = () => {};
globalThis.document             = { querySelectorAll : () => [], addEventListener() {} };
globalThis.ResizeObserver       = class { observe() {} disconnect() {} };
globalThis.requestAnimationFrame = (is) => is();
const { sekmeSeridi } = await import("%s");
const METIN = %s;
const olc = (en, etkin, sabit) => {
    let pay = 12, kayma = 0;
    const boy   = () => METIN.reduce((t, w) => t + w + 2 * pay + 2, 6);
    const serit = {
        dataset : {}, classList : { toggle() {} }, addEventListener() {}, clientWidth : en,
        style   : { setProperty : (_, deger) => { if (!sabit) pay = parseInt(deger); } },
        get scrollWidth() { return Math.max(en, boy()); },
        get scrollLeft() { return kayma; },
        set scrollLeft(yer) { kayma = Math.min(Math.max(yer, 0), this.scrollWidth - en); },
        getBoundingClientRect : () => ({ left : 0, right : en }),
        querySelector : () => serit.children[etkin],
    };
    serit.children = METIN.map((w, i) => ({
        getAttribute : () => `/${i}`,
        getBoundingClientRect() {
            const left = 4 - kayma + METIN.slice(0, i).reduce((t, o) => t + o + 2 * pay + 2, 0);
            return { left, right : left + w + 2 * pay };
        },
    }));
    sekmeSeridi(serit);
    const bant = (yer, bas, son) => {
        serit.scrollLeft = yer;
        return serit.children.map((s) => s.getBoundingClientRect())
            .reduce((t, r) => t + Math.max(0, Math.min(r.right - pay, son) - Math.max(r.left + pay, bas)), 0);
    };
    return { pay, tasar : boy() > en, enAz : Math.min(bant(0, en - 22, en - 6), bant(9999, 6, 22)) };
};
const telefon = [];
for (let en = 292; en <= 402; en++) {
    const sayfa = [...METIN.keys()].map((etkin) => olc(en, etkin, false));
    telefon.push({ pay : new Set(sayfa.map((o) => o.pay)).size, enAz : sayfa[0].enAz, sabit : olc(en, 0, true).enAz });
}
console.log(JSON.stringify({
    genis : olc(900, 0, false), dar : olc(590, 0, false), paySayisi : Math.max(...telefon.map((o) => o.pay)),
    enAz  : Math.min(...telefon.map((o) => o.enAz)), sabit : Math.min(...telefon.map((o) => o.sabit)),
}));
"""


def node(script):
    return json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True, timeout=30).stdout)


@unittest.skipUnless(shutil.which("node"), "node yok")
class Stil(unittest.TestCase):
    def test_satir_ici_stil_yazilmaz(self):
        "htmlYaz style özniteliği yazmaz, değerleri CSSOM'a verir; metindeki tırnak öznitelik sayılmaz. temaIlk seçim yokken sistemi izler."
        html   = '<i style="--pay:25.0%"></i><b title="a style=&quot;x&quot;">c</b><i class="k" style="left:3%;top:4%"></i>'
        script = STIL % ((STATIC / "JS/stil.js").as_uri(), (STATIC / "JS/tema.js").as_uri(), json.dumps(html))
        z      = node(script)
        self.assertNotIn(' style="', z["html"])
        self.assertIn('title="a style=&quot;x&quot;"', z["html"])
        self.assertEqual((z["stil"], z["kalan"], z["tema"]), (["--pay:25.0%", "left:3%;top:4%"], [], ["koyu", "acik"]))
        self.assertEqual(z["donen"], ["acik", "koyu"], "önbellekten dönen sayfa tercihi yeniden okur")
        self.assertEqual(z["sekme"], ["acik", "true", "Koyu tema"], "başka sekmede değişen seçim düğmeye de yansır")

    def test_gizli_oge_bilesenin_gorunumunu_ezer(self):
        "`hidden` tek kuralda, bileşenin display'inden güçlü; bileşen kendi kuralını yazmaz."
        stiller = {yol.name : yol.read_text("utf-8") for yol in (STATIC / "CSS").glob("*.css")}
        self.assertIn(":where(.kp-kok) [hidden] { display: none !important; }", stiller["temel.css"])
        self.assertEqual([ad for ad, css in stiller.items() if "[hidden] { display" in css], ["temel.css"])

    def test_form_ogesi_govdenin_sozcuk_araligini_alir(self):
        "Tarayıcı düğme ve alanlarda aralığı sıfırlar; temel kural dördüne de gövdeninkini verir."
        temel = (STATIC / "CSS/temel.css").read_text("utf-8")
        self.assertIn("word-spacing: 0.08em;", temel)
        self.assertIn(":where(.kp-kok) :is(button, input, select, textarea) { word-spacing: inherit; }", temel)

    def test_font_kisaltmasi_rakam_bicimini_geri_yazar(self):
        "`font:` kısaltması eşit genişlikli rakamı sıfırlar; orantılı rakamdan sonraki x çarpı çizilir (\"5xx\" yerine \"5×x\")."
        eksik = [
            f"{yol.name}: {kural.strip()[:60]}"
            for yol in sorted((STATIC / "CSS").glob("*.css"))
            if ".min." not in yol.name
            for kural in yol.read_text("utf-8").split("}")
            if re.search(r"[ {;]font: [^;]*var\(--kp-yazi\)", kural) and "font-variant-numeric: tabular-nums" not in kural
        ]
        self.assertEqual(eksik, [])

    def test_kayan_kutu_yalniz_klavye_odagini_gorunume_kaydirir(self):
        "Fare ya da dokunuşla odaklanan öğede kutu kaymaz; yeniden çağrılan izleme ikinci dinleyici eklemez."
        self.assertEqual(node(TASMA % (STATIC / "JS/tasma.js").as_uri()), [{"block" : "nearest", "inline" : "nearest"}])

    def test_serit_ic_boslugu_sigani_ya_da_harfi_solani_secer(self):
        "Sığan şeritte en geniş boşluk kalır; taşan şeritte solan kenar sekmelerin arasındaki boşluğa düşmez."
        z = node(SERIT % ((STATIC / "JS/kabuk.js").as_uri(), [32, 82, 64, 33, 48, 98, 12, 36]))
        self.assertEqual((z["genis"]["pay"], z["genis"]["tasar"]), (12, False))
        self.assertEqual((z["dar"]["pay"], z["dar"]["tasar"]), (10, False))
        self.assertEqual(z["paySayisi"], 1, "boşluk etkin sekmeye bağlı değil")
        self.assertEqual(z["sabit"], 0)
        self.assertGreaterEqual(z["enAz"], 1, z)

    def test_alt_yazisiz_palet_satiri_ve_arama_kabi(self):
        "Alt yazısı olmayan öğe boş ikinci satır yazmaz; süzgeç çubuğunun araması dokunma katmanını taşıyan etiketin içindedir."
        z = node(PALET % tuple((STATIC / f"JS/{ad}.js").as_uri() for ad in ("palet", "suzgec")))
        self.assertEqual((z["palet"].count("kp-palet-satir"), re.findall(r"<small>.*?</small>", z["palet"])), (2, ["<small>node1</small>"]))
        self.assertIn('<label class="kp-ara"><input id="ara"></label>', z["cubuk"])


class Tema(unittest.TestCase):
    css = {yol.name : re.sub(r"/\*.*?\*/", "", yol.read_text("utf-8"), flags=re.S) for yol in (STATIC / "CSS").glob("*.css")}

    def test_satir_payi_ve_bos_halin_payi(self):
        "Odaklanan her satırda halkanın dışı metinden 10 px uzakta: yan pay, halkanın açıklığı ve 2 px çizgi. Boş hâl paragrafın payını taşımaz."
        def pay(dosya, secici):
            govde = " ".join(g for s, g in re.findall(r"([^{}]+)\{([^{}]*)\}", self.css[dosya]) if secici in [p.strip() for p in s.split(",")])
            disa  = int(re.search(r"margin-inline: -(\d+)px", govde)[1])
            ice   = re.search(r"padding-inline: (\d+)px|padding: 10px (\d+)px|padding: (\d+)px;", govde)
            self.assertEqual(disa, int(next(filter(None, ice.groups()))), f"{secici}: metin kartın hizasında kalır")

            return disa

        self.assertIn(":focus-visible { outline: 2px solid var(--kp-odak); outline-offset: 2px;", self.css["temel.css"])
        self.assertIn(":is(.kp-sorun summary, a.kp-sorun-satir):focus-visible { outline-offset: -2px; }", self.css["sorun.css"])
        self.assertEqual([pay("liste.css", s) + 2 + 2 for s in (".kp-grup-satir > summary", ".kp-satir-bag")], [10, 10])
        self.assertEqual([pay("sorun.css", s) - 2 + 2 for s in (".kp-sorun summary", ".kp-sorun-satir")], [10, 10])
        self.assertIn(".kp-bos { margin: 0;", self.css["kart.css"])

    def test_renk_sayfanin_duzenini_izler(self):
        "Rengin iki teması tek satırda; kök color-scheme yazmaz (sayfanın meta'sı betiksiz sayfada temayı seçer), seçimi data-tema yapar."
        bloklar = dict(re.findall(r"([^{}]+?)\s*\{([^{}]*)\}", self.css["tokens.css"].strip()))
        self.assertEqual(
            {ad.strip() : govde.strip() for ad, govde in bloklar.items() if "data-tema" in ad},
            {'[data-tema="koyu"]' : "color-scheme: dark;", '[data-tema="acik"]' : "color-scheme: light;"}
        )
        self.assertEqual(re.findall(r"color-scheme|data-tema", "".join(css for ad, css in self.css.items() if ad != "tokens.css")), [])
        adlar = re.findall(r"(--kp-[\w-]+)\s*:", self.css["tokens.css"])
        self.assertEqual(len(adlar), len(set(adlar)), "iki kez tanımlanan token bir temada bayat kalır")
        ham   = [satir for satir in re.findall(r"--kp-[\w-]+\s*:[^;]+", self.css["tokens.css"]) if re.search(r"#[0-9a-fA-F]{3}|hsl", satir)]
        self.assertTrue(ham and all("light-dark(" in satir for satir in ham), ham)

    def test_pencere_formdaki_hatanin_rengini_ezmez(self):
        "Pencerenin paragraf kuralı sıfır özgüllükte bağlanır: `.kp-alan-hata` ve `.kp-yardim` pencerede de kendi renginde."
        self.assertIn(":where(.kp-onay) p {", self.css["onay.css"])
        self.assertNotRegex(self.css["onay.css"], r"(?m)^\.kp-onay p\b")

    def test_kucuk_pencere_telefonda_ortada(self):
        "Alttan açılma ve tutamak yalnız büyük boylardadır; her boyun kuralı vardır ve onay.js onu adıyla seçer."
        masaustu, telefon = self.css["onay.css"].rsplit("@media (width < 43.8125em)", 1)
        for boy, en in (("orta", 600), ("genis", 960)):
            self.assertIn(f".kp-pencere-{boy} {{ width: min({en}px", masaustu)

        alttan = [ad for ad, govde in re.findall(r"([^{}]+)\{([^{}]*)\}", telefon) if "margin-bottom: 0" in govde or "kp-pencere-cik" in govde]
        self.assertEqual(len(alttan), 2)
        self.assertTrue(all("kp-pencere-orta" in ad and "kp-pencere-kucuk" not in ad for ad in alttan), alttan)
        self.assertIn(".kp-pencere-kucuk .kp-c-tutamak { display: none; }", telefon)

    def test_tek_satir_suzgec(self):
        "`tek` sınıf ekler; dört çiplik ızgara kuralı tek satırlık şeride uygulanmaz."
        genel, tek = node(PALET % tuple((STATIC / f"JS/{ad}.js").as_uri() for ad in ("palet", "suzgec")))["cipler"]
        self.assertIn('<div class="kp-suzgec" role="group"', genel)
        self.assertEqual(tek, genel.replace('"kp-suzgec"', '"kp-suzgec kp-suzgec-tek"'))
        css = (STATIC / "CSS/suzgec.css").read_text()
        self.assertIn(".kp-suzgec:not(.kp-suzgec-tek):has(> :nth-child(4):last-child) { display: grid;", css)

    def test_saran_cip_sirasi_katman_boyunca_acilir(self):
        "Dokunmatikte alt alta sıraların aralığı 44 px'ten çipin boyu düşülerek bulunur: katmanlar üst üste binmez."
        css = (STATIC / "CSS/suzgec.css").read_text()
        for secici, ek in ((".kp-suzgec", 8), (".kp-suzgec-ozet", 6)):
            with self.subTest(secici):
                self.assertRegex(css, rf"pointer: coarse\) \{{\n    {re.escape(secici)} \{{[^}}]*row-gap: calc\(44px - 1lh - {ek}px\)")

    def test_dokunma_katmani(self):
        "Görünür boyu 44 px'ten kısa denetim dokunmatikte katman taşır; katman listede komşu satırın arkasındadır."
        for dosya, secici in (
            ("form.css", ".kp-ara"),
            ("form.css", ".kp-girdi-ek"),
            ("liste.css", ".kp-sorun summary"),
            ("liste.css", ".kp-grup-satir > summary")
        ):
            dokunmatik = self.css[dosya].split("@media (pointer: coarse)", 1)[1]
            katman     = next(govde for ad, govde in re.findall(r"([^{}]+)\{([^{}]*)\}", dokunmatik) if secici in ad and "::after" in ad)
            self.assertIn("44px", katman, secici)

        self.assertIn("z-index: -1", self.css["liste.css"].split("@media (pointer: coarse)", 1)[1])

    def test_palet_esc_metni_silmez(self):
        "Arama türündeki girdide ilk Esc metni siler, palet ikincide kapanır; girdi düz metindir."
        makro = Environment(loader=FileSystemLoader(TEMPLATES)).get_template("kekik_panel/palet.html.j2").module.palet("Sayfa ara", "Sayfa")
        self.assertRegex(str(makro), r'<input id="palet-girdi" type="text"')

    def test_palet_aramasi_etiketinde(self):
        "Arama satırının tamamı girdinin etiketidir; adı satırdaki kısayoldan değil paletin adından gelir."
        makro = Environment(loader=FileSystemLoader(TEMPLATES)).get_template("kekik_panel/palet.html.j2").module.palet("Sayfa ara", "Sayfa")
        self.assertRegex(str(makro), r'(?s)<label class="kp-palet-ara">.*aria-label="Sayfa ara" placeholder="Sayfa".*</label>')
