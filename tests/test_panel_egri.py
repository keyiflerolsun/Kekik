# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from Kekik.panel import STATIC
import json, re, shutil, subprocess, unittest


@unittest.skipUnless(shutil.which("node"), "node yok")
class Egri(unittest.TestCase):
    def yollar(self, seri: list) -> tuple[str, str]:
        script = f'import {{ egri }} from "{(STATIC / "JS/egri.js").as_uri()}"; console.log(egri({json.dumps(seri)}))'
        html   = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True, timeout=30).stdout

        return re.search(r'kp-egri-cizgi" d="([^"]*)"', html)[1], re.search(r'kp-egri-alan" d="([^"]*)"', html)[1]

    def test_bosluk_koprulenmez(self):
        "Kaynağın sustuğu aralıkta çizgi ve dolgu kopar; boşluktan sonraki tek ölçüm nokta olarak kalır."
        cizgi, dolgu = self.yollar([[i, i % 3] for i in range(20)] + [[80, 2]])
        self.assertEqual(cizgi.count("M"), 2)
        self.assertTrue(cizgi.endswith("h0"))
        self.assertEqual(dolgu.count("Z"), 1)

    def test_duzensiz_aralikta_geri_kivrilmaz(self):
        "Seyrek ölçümün yanındaki sık ölçümde yolun x'i hep ileri gider, eğri kutusundan taşmaz."
        cizgi, _ = self.yollar([[t, d] for d, t in enumerate([0, 10, 20, 30, 40, 50, 70, 70.2, 70.4])])
        x = [float(s) for s in re.findall(r"(-?[\d.]+),-?[\d.]+", cizgi)]
        self.assertEqual(x, sorted(x))
        self.assertLessEqual(x[-1], 80)

    def test_ayni_kisalan_uclar_ondalikla_ayrisir(self):
        "Kısaltılınca aynı görünen uç değerler ayrışana dek ondalık alır; gerçekten sabit seride uç etiketi yoktur."
        def uclar(*degerler) -> list:
            seri   = json.dumps([[i, d] for i, d in enumerate(degerler)])
            script = f'''import {{ egri }} from "{(STATIC / "JS/egri.js").as_uri()}";
globalThis.document = {{ getElementById : () => null }};
console.log(egri({seri}, {{ imlec : true }}));'''
            html   = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True, timeout=30).stdout

            return re.findall(r"en (?:düşük|yüksek) ([\d.,]+(?: \w+)?)", re.sub(r"<[^>]+>|\xa0", " ", html).replace("  ", " "))

        self.assertEqual(uclar(11_767_366, *[11_790_000] * 6, 11_815_978), ["11,77 mn", "11,82 mn"])
        self.assertEqual(uclar(*[5_000] * 8), [])

    def _sigdir(self, *uclar):
        """Her uç (kutu eni, kartın satırı); dönen değer egriSigdir'den sonraki sınıflar. İki satıra inen kart, gerçekte olduğu gibi,
        altındaki satırların üst hizasını 14 px kaydırır."""
        script = f'''import {{ egriSigdir }} from "{(STATIC / "JS/egri.js").as_uri()}";
const boylar = {{ "" : 200, "kp-uc-donemsiz" : 140, "kp-uc-alt" : 110, "kp-uc-donemsiz kp-uc-alt" : 90, "kp-uc-donemsiz kp-uc-alt kp-uc-sayi" : 60 }};
const uclar  = {json.dumps(uclar)}.map(([en, satir]) => ({{ en, satir, s : new Set(["kp-uc-sayi"]) }}));
egriSigdir({{ querySelectorAll : () => uclar.map((u, i) => ({{
    clientWidth : u.en,
    get scrollWidth() {{ return boylar[[...u.s].join(" ")]; }},
    getBoundingClientRect : () => ({{ top : 100 * u.satir + 14 * uclar.filter((o, k) => o.s.has("kp-uc-alt") && (o.satir < u.satir || k < i)).length }}),
    classList : {{ add : (a) => u.s.add(a), remove : (...a) => a.forEach((x) => u.s.delete(x)) }},
}})) }});
console.log(JSON.stringify(uclar.map((u) => [...u.s])));'''
        cikti  = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True, timeout=30).stdout

        return json.loads(cikti)

    def test_uc_etiketi_sirayla_kisalir(self):
        "Tek kartlı satırda sığmayan uç etiketinde önce dönem düşer, sonra etiketler alt alta iner, en son birim düşer."
        sira = ["kp-uc-donemsiz", "kp-uc-alt", "kp-uc-sayi"]
        self.assertEqual(self._sigdir((210, 0), (150, 1), (100, 2), (70, 3)), [sira[:n] for n in range(4)])

    def test_uc_etiketi_komsuyla_iner(self):
        "Aynı satırdaki kartlardan biri iki satıra inince komşusu da iner; dönem ve birim her kartta kendi sığmasına göre düşer."
        alt = ["kp-uc-donemsiz", "kp-uc-alt"]
        self.assertEqual(self._sigdir((100, 0), (210, 0)), [alt, ["kp-uc-alt"]])
        self.assertEqual(self._sigdir((210, 0), (70, 0)), [["kp-uc-alt"], [*alt, "kp-uc-sayi"]])
        # Hepsi sığan satır, üstündeki satır uzasa da değişmez
        self.assertEqual(self._sigdir((100, 0), (210, 0), (210, 1), (150, 1)), [alt, ["kp-uc-alt"], [], ["kp-uc-donemsiz"]])
