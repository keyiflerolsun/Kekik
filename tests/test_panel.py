# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.panel: kit `kekik-panel/...` adıyla derlenir (JS, CSS, yazı tipi), Jinja makroları ve JS aynı HTML'i üretir, kitin bütün
sınıf ve değişkenleri `kp-` önekli, kitte mutlak adres yok."""

from Kekik.panel      import STATIC, TEMPLATES
from jinja2           import Environment, FileSystemLoader
from pathlib          import Path
from tempfile         import TemporaryDirectory
from tests.test_paket import build
import json, re, shutil, subprocess, unittest

ORNEK = {
    "Ornek/Static/JS/sayfa.js"   : 'import { kart } from "kekik-panel/JS/bilesen.js"; document.body.innerHTML = kart({ baslik : "A" });',
    "Ornek/Static/CSS/sayfa.css" : '@import "kekik-panel/CSS/panel.css"; .ozel { color: var(--kp-vurgu) }',
}


@unittest.skipUnless(shutil.which("esbuild"), "esbuild yok")
class Derleme(unittest.TestCase):
    def test_takma_ad(self):
        with TemporaryDirectory() as folder:
            for name, text in ORNEK.items():
                path = Path(folder, "Public", name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, "utf-8")

            result = build(folder)
            self.assertEqual(result.returncode, 0, result.stderr)
            static = Path(folder, "Public/Ornek/Static")
            css    = (static / "CSS/sayfa.bundle.min.css").read_text("utf-8")
            self.assertIn(".kp-kart{", css)
            self.assertIn(".ozel{", css)
            fonts = sorted(path.name for path in (static / "CSS").glob("*.woff2"))
            self.assertEqual(sorted(re.sub(r"-[A-Z0-9]{8}", "", name) for name in fonts), ["jakarta-latin-ext.woff2", "jakarta-latin.woff2"])
            for name in fonts:
                self.assertIn(f'url("./{name}")', css)

            self.assertIn("kp-kart", (static / "JS/paket/sayfa.min.js").read_text("utf-8"))


ORNEK_VERI = {
    "kart"     : {"baslik" : "Başlık <b>", "sag" : "3/4 çalışıyor", "sinif" : "ek"},
    "satirlar" : [{"ad" : "bir & iki", "sag" : "12 MB", "sinif" : "kp-uyari"}, {"ad" : "üç", "sag" : "—"}],
    "tablo"    : {
        "sutunlar" : [{"ad" : "Ad"}, {"ad" : "Sayı", "sayi" : True}, {"ad" : "Eylem", "eylem" : True}],
        "satirlar" : [["a", "1", "x"], ["b", "2", ""]],
    },
}
JS = """
import { kart, satirlar, tablo, iskeletKart, iskeletSatirlar } from "%s";
const v = %s;
console.log(JSON.stringify({
    kart     : kart(v.kart),
    satirlar : satirlar(v.satirlar),
    esner    : satirlar(v.satirlar, { esner : true }),
    tablo    : tablo(v.tablo),
    bos      : tablo({ sutunlar : v.tablo.sutunlar, satirlar : [], bos : "Yok" }),
    iskelet  : iskeletKart("Yük", "", 3),
    satirIsk : iskeletSatirlar(9),
}));
"""
JINJA = """{% from "kekik_panel/bilesen.html.j2" import kart, satirlar, tablo, iskelet_kart, iskelet_satirlar %}
{{- {"kart" : kart(v.kart.baslik, v.kart.sag, v.kart.sinif), "satirlar" : satirlar(v.satirlar), "tablo" : tablo(v.tablo.sutunlar, v.tablo.satirlar),
     "esner" : satirlar(v.satirlar, true),
     "bos" : tablo(v.tablo.sutunlar, [], "Yok"), "iskelet" : iskelet_kart("Yük", "", 3), "satirIsk" : iskelet_satirlar(9)}|tojson }}"""


@unittest.skipUnless(shutil.which("node"), "node yok")
class Esdegerlik(unittest.TestCase):
    def test_makro_ve_js_ayni_html(self):
        script = JS % ((STATIC / "JS/bilesen.js").as_uri(), json.dumps(ORNEK_VERI))
        js     = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True, timeout=30).stdout)
        env    = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True)
        jinja  = json.loads(env.from_string(JINJA).render(v=ORNEK_VERI))
        self.assertEqual(jinja, js)
        self.assertIn("Başlık &lt;b&gt;", js["kart"])
        self.assertIn("bir &amp; iki", js["satirlar"])
        self.assertIn("data-satir-esner", js["esner"])
        self.assertNotIn("data-satir-esner", js["satirlar"])


ZAMAN = """
import { zamanGrafigi, zamanIskelet, EN_AZ } from "%s";
import { kisaSayi, olcuSayi, bayt, boyut, bolunmez, sure } from "%s";
const nokta = (n) => Array.from({ length : n }, (_, i) => [1e9 + i * 60, i]);
// Büyük grafik ilk imleci mikro görevde DOM'a yerleştirir: DOM'suz koşuda bulunamaz, atlanır
globalThis.document = { getElementById : () => null };
console.log(JSON.stringify({
    bos      : zamanGrafigi([]),
    birikiyor: zamanGrafigi([{ ad : "A", nokta : nokta(EN_AZ - 1), birim : "MB/sn" }]),
    tek      : zamanGrafigi([{ ad : "A", nokta : nokta(1) }]),
    miniaz   : zamanGrafigi([{ ad : "A", nokta : nokta(EN_AZ - 1) }], { mini : true }),
    mini     : zamanGrafigi([{ ad : "A", nokta : nokta(EN_AZ), sinif : "kp-iyi" }, { ad : "B", nokta : nokta(EN_AZ) }], { mini : true, etiket : "<x>" }),
    ozet     : zamanGrafigi([{ ad : "A", nokta : nokta(EN_AZ), yuzde : true }], { mini : true, ozet : true }),
    // Sekiz ölçüm, sonra boşluk ve tek "şimdi" ölçümü
    bosluk   : zamanGrafigi([{ ad : "A", nokta : [...nokta(8), [1e9 + 8 * 60 + 3600, 4]] }], { mini : true }),
    sapan    : [nokta(8), [...nokta(8), [1e9 + 8 * 60, 2]]].map((n) => zamanGrafigi([{ ad : "A", nokta : n, sinif : "kp-uyari" }], {})),
    iskelet  : zamanIskelet(["A", "B"]),
    bolunmez : [bolunmez("MCP 5xx 1 / 274 çağrı (24 sa)"), bolunmez("3 ay önce, 12 ayna"), sure(90),
        bolunmez("exited (4 yeniden başlatma)"), bolunmez("sürüm (uzun bir açıklama kırılabilsin diye)")],
    sayi     : [
        kisaSayi(1500), kisaSayi(2_340_000), olcuSayi(51.149), olcuSayi(684.4), bayt(3 * 2 ** 30), boyut([140.5 * 2 ** 30, 217 * 2 ** 30]),
        bayt(1008 * 2 ** 20), bayt(999 * 2 ** 20),
    ],
}));
"""


@unittest.skipUnless(shutil.which("node"), "node yok")
class Zaman(unittest.TestCase):
    def test_hal_ve_mini(self):
        "Boş, birikiyor ve mini kip DOM'suz çizilir; mini ilk seriyi alır, etiket kaçar."
        script = ZAMAN % ((STATIC / "JS/zaman.js").as_uri(), (STATIC / "JS/bicim.js").as_uri())
        z      = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True, timeout=30).stdout)
        self.assertEqual(z["bos"], '<div class="kp-zg-bos">Bu aralıkta ölçüm yok.</div>')
        # Az ölçümde büyük grafik eldekini çizer ve dolacağını yazar; birim başlıktaki değerde, eksende yalnız sayı. Mini eğri az noktada çizilmez
        self.assertIn("kp-zg-cizgi", z["birikiyor"])
        self.assertIn("Grafik yeni ölçümlerle dolar.", z["birikiyor"])
        self.assertIn("MB/sn</strong>", z["birikiyor"])
        self.assertNotRegex(z["birikiyor"], r'kp-zg-eksen[^>]*>[^<]*(<small|MB/sn)')
        self.assertIn("İlk ölçüm alındı", z["tek"])
        self.assertEqual(z["miniaz"], '<div class="kp-zg-bos kp-mini">Veri birikiyor</div>')
        self.assertIn('<figure class="kp-zg kp-mini" role="img" aria-label="&lt;x&gt;: A 6"', z["mini"])
        self.assertEqual(z["mini"].count("kp-zg-serit"), 1)
        self.assertNotIn("kp-zg-ozet", z["mini"])
        # Tepe şimdiki değere eşitse "en yüksek" yazılmaz
        self.assertIn('<small class="kp-zg-ozet">şimdi %6</small>', z["ozet"])
        # Sapan büyük grafikte de aynı kural; tepe geçmişteyse yazılır
        self.assertIn('<small class="kp-zg-tepe-yazi"></small>', z["sapan"][0])
        self.assertRegex(z["sapan"][1], r'<small class="kp-zg-tepe-yazi">en yüksek \d+</small>')
        # Boşluktan sonraki tek ölçüm nokta olarak çizilir; dolgu yalnız çok noktalı parçanın altında kapanır, boşluğu köprülemez
        cizgi = re.search(r'class="kp-zg-cizgi" d="([^"]+)"', z["bosluk"])[1]
        dolgu = re.search(r'class="kp-zg-dolgu" d="([^"]+)"', z["bosluk"])[1]
        self.assertEqual((cizgi.count("M"), cizgi.endswith("h0")), (2, True))
        self.assertEqual((dolgu.count("M"), dolgu.count("Z")), (1, 1))
        self.assertIn("kp-zg kp-iskelet", z["iskelet"])
        self.assertEqual(z["iskelet"].count("kp-zg-serit"), 2)
        # Şerit başına iki yer tutucu (değer ve çizim alanı): etiket taklidi yok
        self.assertEqual(z["iskelet"].count("kp-isk-parca"), 4)
        # Birim sayıya bölünmez boşlukla bağlı: dar hücrede tek başına alt satıra düşmez
        # Sayı birimine, oran ve kodlu sayı bitişik; birim sözcüğün başıysa ("ayna") bağlanmaz
        n = "\u00a0"
        self.assertEqual(
            z["bolunmez"],
            [
                f"MCP{n}5xx{n}1{n}/{n}274{n}çağrı (24{n}sa)",
                f"3{n}ay önce, 12 ayna",
                f"1{n}dk",
                f"exited (4{n}yeniden{n}başlatma)",
                "sürüm (uzun bir açıklama kırılabilsin diye)"
            ]
        )
        self.assertEqual(z["sayi"], ["1,5 bin", "2,3 mn", "51,15", "684", "3,0\u00a0GB", "140,5\u00a0/\u00a0217,0\u00a0GB", "1,0\u00a0GB", "999\u00a0MB"])


    def test_dagilim_ve_pay(self):
        "Dağılım şeridi sıfır parçayı çizmez, durumsuz parça nötr; pay satırı en büyüğe oranlı, en büyük 0 ise nitelik yok."
        script = f"""
import {{ dagilim }} from "{(STATIC / "JS/bilesen.js").as_uri()}";
import {{ payIsareti, payCubugu }} from "{(STATIC / "JS/bicim.js").as_uri()}";
console.log(JSON.stringify({{
    serit : dagilim([{{ ad : "geride", sayi : 26, sinif : "kp-uyari" }}, {{ ad : "güncel", sayi : 0, sinif : "kp-iyi" }}, {{ ad : "sabit", sayi : 2 }}]),
    bos   : dagilim([{{ ad : "güncel", sayi : 0 }}]),
    pay   : [payIsareti(50, 200), payIsareti(300, 200), payIsareti(1, 0)],
    cubuk : [payCubugu(50, 200), payCubugu(1, 0)],
}}));"""
        z = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True, timeout=30).stdout)
        self.assertEqual(z["bos"], "")
        self.assertNotIn("güncel", z["serit"])
        self.assertIn('aria-label="26 geride, 2 sabit"', z["serit"])
        self.assertIn('<svg class="kp-uyari" width="92.9%"></svg><svg class="kp-dagilim-notr" width="7.1%"></svg>', z["serit"])
        self.assertEqual(z["pay"], ['data-pay style="--pay:25.0%"', 'data-pay style="--pay:100.0%"', ""])
        self.assertEqual(z["cubuk"], ['<i class="kp-pay" aria-hidden="true"><svg width="25.0%"></svg></i>', '<i class="kp-pay" aria-hidden="true"></i>'])

class Kabuk(unittest.TestCase):
    def test_kabuk(self):
        "Logo ürünün verdiği statik adresten; etkin sekme aria-current; içerik ızgaraya girer."
        env   = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True)
        html  = env.from_string(
            '{% from "kekik_panel/kabuk.html.j2" import kabuk %}{% call kabuk(liste, "B", "/s") %}<p>ic</p>{% endcall %}'
        ).render(liste=[{"ad" : "A", "adres" : "/a"}, {"ad" : "B", "adres" : "/b", "say" : 2, "sinif" : "kp-uyari"}])
        self.assertIn('<img src="/s/Images/dal.svg"', html)
        self.assertIn('<a class="kp-sekme" href="/b" aria-current="page">B <span class="kp-say kp-uyari">2</span></a>', html)
        self.assertIn('<div class="kp-izgara"><p>ic</p></div>', html)
        self.assertTrue((STATIC / "Images/dal.svg").is_file() and (STATIC / "Images/kekik.svg").is_file())
        logo = env.from_string('{% from "kekik_panel/kabuk.html.j2" import kabuk %}{{ kabuk([], "", "/s", logo=logo) }}')
        self.assertIn('<img src="/urun/logo.svg"', logo.render(logo="/urun/logo.svg"))
        self.assertNotIn("<img", logo.render(logo=False))
        cerceve = env.from_string('{% from "kekik_panel/kabuk.html.j2" import kabuk %}{{ kabuk([], "", "/s", cerceve=cerceve) }}')
        self.assertIn('<div class="kp-marka kp-cercevesiz">', cerceve.render(cerceve=False))
        self.assertIn('<div class="kp-marka">', cerceve.render(cerceve=True))


# ipucu.js açılışta tarayıcının matchMedia'sını okur: DOM'suz koşuda yer tutucu
CEKMECE = """
globalThis.matchMedia = () => ({ matches : false });
const { cekmeceBasi, cekmeceBolum, cekmeceDibi, cekmeceHata } = await import("%s");
console.log(JSON.stringify({
    bas  : cekmeceBasi({ id : "c", baslik : "<a>", durum : { sinif : "kp-iyi", yazi : "açık", nabiz : true }, alt : "LXC" }),
    bos  : cekmeceBolum("Başlık", ""),
    dolu : cekmeceBolum("A & B", "<p>x</p>", { sag : "<b>s</b>" }),
    dip  : cekmeceDibi("", "<kbd>Esc</kbd>"),
    hata : cekmeceHata({ baslik : "A", metin : "b <c>", eylem : "data-x", ayrinti : "HTTP 500" }),
}));
"""


class Cekmece(unittest.TestCase):
    def test_makro(self):
        "Makro perdeyi ve boş paneli id kökünden kurar; içerik ürünündür."
        ortam = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True)
        html  = ortam.from_string('{% from "kekik_panel/cekmece.html.j2" import cekmece %}{{ cekmece("c") }}').render()
        self.assertIn('<div class="kp-perde" id="c-perde" hidden></div>', html)
        self.assertIn('aria-labelledby="c-baslik" inert>', html)
        self.assertIn('<div class="kp-cekmece-ic" id="c-icerik"></div>', html)

    @unittest.skipUnless(shutil.which("node"), "node yok")
    def test_parcalar(self):
        "Başlık kaçar ve makronun id'siyle bağlanır; boş bölüm çizilmez; kopukluk çipi boş gelir; hata bloğu ham hatayı göstermez."
        komut = ["node", "--input-type=module", "-e", CEKMECE % (STATIC / "JS/cekmece.js").as_uri()]
        c     = json.loads(subprocess.run(komut, capture_output=True, text=True, check=True, timeout=30).stdout)
        self.assertIn('<h2 id="c-baslik" tabindex="-1" data-odak="baslik">&lt;a&gt;</h2>', c["bas"])
        self.assertIn('<span class="kp-nokta kp-iyi kp-nabiz"></span>', c["bas"])
        self.assertIn('<div class="kp-c-kopuk" role="status"></div>', c["bas"])
        self.assertEqual(c["bos"], "")
        self.assertIn('<h3>A &amp; B</h3><b>s</b></div><p>x</p></section>', c["dolu"])
        self.assertIn("<span></span><span><kbd>Esc</kbd></span>", c["dip"])
        # Ham hata görünür metne girmez, title'da kalır
        self.assertIn('title="HTTP 500"><strong>A</strong><p>b &lt;c&gt;</p><button type="button" class="kp-ikincil" data-x>Yeniden dene</button>', c["hata"])


class Kurallar(unittest.TestCase):
    def files(self, *suffixes):
        return [path for root in (STATIC, TEMPLATES) for path in root.rglob("*") if path.suffix in suffixes]

    def test_kp_oneki(self):
        "Kit ürünün CSS'iyle aynı sayfada yaşar: öneksiz sınıf ya da değişken çakışır."
        for path in self.files(".css"):
            text = re.sub(r"/\*.*?\*/|url\([^)]*\)", "", path.read_text("utf-8"), flags=re.S)
            for name in re.findall(r"(?<![\w-])\.([A-Za-z_][\w-]*)", text):
                self.assertTrue(name.startswith("kp-"), f"{path.name}: .{name}")

            for name in re.findall(r"(--[\w-]+)\s*:", text):
                self.assertTrue(name.startswith("--kp-"), f"{path.name}: {name}")

            for name in re.findall(r"@keyframes\s+([\w-]+)", text):
                self.assertTrue(name.startswith("kp-"), f"{path.name}: @keyframes {name}")

    def test_js_sinif_oneki(self):
        "JS'in yazdığı sınıflar da önekli: class özniteliği, classList ve seçici. Font Awesome simge sınıfı (fa-) ürünün alt kümesinden gelir."
        for path in self.files(".js"):
            text   = re.sub(r"\$\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", " ", path.read_text("utf-8"))
            names  = [n for v in re.findall(r'class="([^"]*)"', text) for n in v.split()]
            names += re.findall(r'classList\.(?:add|remove|toggle|contains)\("([^"]+)"', text)
            names += re.findall(r'(?:querySelector(?:All)?|closest|matches)\?*\.?\("[^"]*?\.([A-Za-z_][\w-]*)', text)
            for name in names:
                self.assertTrue(name.startswith(("kp-", "fa-")), f"{path.name}: {name}")

    def test_grafik_marka_rengi_okumaz(self):
        "Grafik ve pay çubuğu seri rengini okur, iki tema da onu tanımlar: marka turuncusu koyuda uyarı sarısıyla karışıyor."
        self.assertIn("--kp-seri:         light-dark(", (STATIC / "CSS/tokens.css").read_text())
        grafik = ("CSS/zaman.css", "CSS/egri.css", "CSS/cubuk.css", "CSS/liste.css", "JS/zaman.js", "JS/egri.js", "JS/cubuk.js")
        self.assertEqual([y for y in grafik if "--kp-vurgu" in (STATIC / y).read_text()], [])

    def test_mutlak_adres_yok(self):
        "Kit adres seçmez: bağlantı ve uç ürünün parametresidir."
        for path in self.files(".css", ".js", ".j2"):
            self.assertIsNone(re.search(r"https?://|(?:href|src|action)=\"/", path.read_text("utf-8")), path.name)


if __name__ == "__main__":
    unittest.main()
