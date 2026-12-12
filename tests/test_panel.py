# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.panel: kit `kekik-panel/...` adıyla derlenir (JS, CSS, yazı tipi), Jinja makroları ve JS aynı HTML'i üretir, kitin bütün
sınıf ve değişkenleri `kp-` önekli, kitte mutlak adres yok."""

from Kekik.panel      import STATIC, TEMPLATES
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
    "tablo"    : {"sutunlar" : [{"ad" : "Ad"}, {"ad" : "Sayı", "sayi" : True}], "satirlar" : [["a", "1"], ["b", "2"]]},
}
JS = """
import { kart, satirlar, tablo, iskeletKart, iskeletSatirlar } from "%s";
const v = %s;
console.log(JSON.stringify({
    kart     : kart(v.kart),
    satirlar : satirlar(v.satirlar),
    tablo    : tablo(v.tablo),
    bos      : tablo({ sutunlar : v.tablo.sutunlar, satirlar : [], bos : "Yok" }),
    iskelet  : iskeletKart("Yük", "", 3),
    satirIsk : iskeletSatirlar(9),
}));
"""
JINJA = """{% from "kekik_panel/bilesen.html.j2" import kart, satirlar, tablo, iskelet_kart, iskelet_satirlar %}
{{- {"kart" : kart(v.kart.baslik, v.kart.sag, v.kart.sinif), "satirlar" : satirlar(v.satirlar), "tablo" : tablo(v.tablo.sutunlar, v.tablo.satirlar),
     "bos" : tablo(v.tablo.sutunlar, [], "Yok"), "iskelet" : iskelet_kart("Yük", "", 3), "satirIsk" : iskelet_satirlar(9)}|tojson }}"""


@unittest.skipUnless(shutil.which("node"), "node yok")
class Esdegerlik(unittest.TestCase):
    def test_makro_ve_js_ayni_html(self):
        from jinja2 import Environment, FileSystemLoader
        script = JS % ((STATIC / "JS/bilesen.js").as_uri(), json.dumps(ORNEK_VERI))
        js     = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True, timeout=30).stdout)
        env    = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True)
        jinja  = json.loads(env.from_string(JINJA).render(v=ORNEK_VERI))
        self.assertEqual(jinja, js)
        self.assertIn("Başlık &lt;b&gt;", js["kart"])
        self.assertIn("bir &amp; iki", js["satirlar"])


class Kabuk(unittest.TestCase):
    def test_kabuk(self):
        "Logo ürünün verdiği statik adresten; etkin sekme aria-current; içerik ızgaraya girer."
        from jinja2 import Environment, FileSystemLoader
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

    def test_mutlak_adres_yok(self):
        "Kit adres seçmez: bağlantı ve uç ürünün parametresidir."
        for path in self.files(".css", ".js", ".j2"):
            self.assertIsNone(re.search(r"https?://|(?:href|src|action)=\"/", path.read_text("utf-8")), path.name)


if __name__ == "__main__":
    unittest.main()
