# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.panel form, çubuk grafiği ve giriş kabuğu: form makroları ve JS aynı HTML'i üretir, grafik DOM'suz çizilir."""

from Kekik.panel import STATIC, TEMPLATES
from jinja2      import Environment, FileSystemLoader
from pathlib     import Path
import json, re, shutil, subprocess, unittest

FORM_VERI = {
    "alan"    : {
        "id"     : "ad", "etiket" : "Ad & soyad", "deger" : "<x>", "ozellik" : {"required" : True, "maxlength" : 40, "readonly" : False},
        "yardim" : "Görünen ad", "hata" : "Boş olamaz", "istegeBagli" : True,
    },
    "secim"   : {"id" : "tur", "etiket" : "Tür", "tur" : "secim", "deger" : 2, "secenekler" : [[1, "Bir"], [2, "İki"]]},
    "metin"   : {"id" : "not", "etiket" : "Not", "tur" : "metin-alani", "deger" : "a <b>"},
    "parola"  : {"id" : "parola", "etiket" : "Parola", "tur" : "password"},
    "secenek" : {"id" : "acik", "etiket" : "Açık", "aciklama" : "Kimliksiz erişim", "secili" : True, "anahtar" : True},
}
FORM_JS = """
const { alan, secenek, formIletisi } = await import("%s");
const v = %s;
console.log(JSON.stringify({
    alan : alan(v.alan), secim : alan(v.secim), metin : alan(v.metin), parola : alan(v.parola),
    secenek : secenek(v.secenek), kutu : secenek({ id : "k", etiket : "K" }),
    ileti   : formIletisi("Olmadı <a>"), iyi : formIletisi("Tamam", "kp-iyi"),
}));
"""
FORM_JINJA = """{% from "kekik_panel/form.html.j2" import alan, secenek, form_iletisi %}{% set a = v.alan %}
{{- {"alan" : alan(a.id, a.etiket, deger=a.deger, ozellik=a.ozellik, yardim=a.yardim, hata=a.hata,
                   istege_bagli=a.istegeBagli),
     "secim" : alan(v.secim.id, v.secim.etiket, tur="secim", deger=v.secim.deger, secenekler=v.secim.secenekler),
     "metin" : alan(v.metin.id, v.metin.etiket, tur="metin-alani", deger=v.metin.deger),
     "parola" : alan(v.parola.id, v.parola.etiket, tur="password"),
     "secenek" : secenek(v.secenek.id, v.secenek.etiket, v.secenek.aciklama, true, true), "kutu" : secenek("k", "K"),
     "ileti" : form_iletisi("Olmadı <a>"), "iyi" : form_iletisi("Tamam", "kp-iyi")}|tojson }}"""

CUBUK = """
const { cubukGrafigi, cubukIskelet } = await import("%s");
globalThis.document = { getElementById : () => null };
const saat = Array.from({ length : 24 }, (_, i) => String(i).padStart(2, "0"));
console.log(JSON.stringify({
    bos    : cubukGrafigi({ etiketler : saat, seriler : [{ ad : "İstek", degerler : saat.map(() => 0) }] }),
    tek    : cubukGrafigi({
        etiketler : saat, seriler : [{ ad : "İstek", degerler : saat.map((_, i) => (i === 14 ? 1234 : i)) }], etiket : "Saatlik <istek>", birim : "istek",
    }),
    yigin  : cubukGrafigi({
        etiketler : ["Pzt", "Sal"], ozet : "iki gün",
        seriler   : [{ ad : "İnsan", degerler : [3, 1], sinif : "kp-seri" }, { ad : "Bot", degerler : [1, 0], sinif : "kp-gri" }],
    }),
    iskelet: cubukIskelet(),
    sinir  : cubukGrafigi({
        etiketler : saat, seriler : [{ ad : "İstek", degerler : saat.map((_, i) => i) }],
        sinir : 300, sondan : true, sinirAdi : "günlük <sınır>"
    }),
    asan   : cubukGrafigi({ etiketler : ["a", "b"], seriler : [{ ad : "x", degerler : [240, 7] }], sinir : 60 }),
    dipte  : cubukGrafigi({ etiketler : ["a", "b"], seriler : [{ ad : "x", degerler : [240, 7] }], sinir : 20 }),
}));
"""


@unittest.skipUnless(shutil.which("node"), "node yok")
class Form(unittest.TestCase):
    def test_makro_ve_js_ayni_html(self):
        "Form makroları ve JS aynı HTML'i üretir; yardım ve hata denetime bağlı, hata aria-invalid, false öznitelik yazılmaz."
        script = FORM_JS % ((STATIC / "JS/form.js").as_uri(), json.dumps(FORM_VERI))
        js     = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True, timeout=30).stdout)
        jinja  = json.loads(Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True).from_string(FORM_JINJA).render(v=FORM_VERI))
        self.assertEqual(jinja, js)
        self.assertIn('class="kp-girdi" required maxlength="40" aria-describedby="ad-yardim ad-hata" aria-invalid="true" value="&lt;x&gt;">', js["alan"])
        self.assertNotIn("readonly", js["alan"])
        self.assertIn('<option value="2" selected>İki</option>', js["secim"])
        self.assertIn('data-kp-goster aria-controls="parola">Göster</button>', js["parola"])
        self.assertIn('class="kp-anahtar" role="switch" checked>', js["secenek"])
        self.assertIn('role="alert"', js["ileti"])
        self.assertIn('role="status"', js["iyi"])


@unittest.skipUnless(shutil.which("node"), "node yok")
class Cubuk(unittest.TestCase):
    def test_haller(self):
        "Hepsi sıfırsa boş hâl; eksen üstü yuvarlak değer; en çok sekiz x etiketi; yığılmış seri açıklamalı; etiket kaçar."
        script = CUBUK % (STATIC / "JS/cubuk.js").as_uri()
        c      = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True, timeout=30).stdout)
        self.assertEqual(c["bos"], '<div class="kp-zg-bos">Bu aralıkta kayıt yok.</div>')
        self.assertIn('aria-label="Saatlik &lt;istek&gt;: İstek toplam', c["tek"])
        self.assertIn("toplam 1.496\xa0istek</span>", c["tek"])
        self.assertIn('<i class="kp-zg-eksen kp-zg-ust">1,5 bin</i>', c["tek"])
        self.assertEqual(re.findall(r"<span(?: class=\"kp-cg-ara\")?>(\d+)</span>", c["tek"]), [f"{i:02}" for i in range(0, 24, 3)])
        self.assertIn('y="17.73%" width="100%" height="82.27%"', c["tek"])
        # Küçük değer en az 2 px (alanın %1,43'ü); seçilen sütunun yazısı sütunda
        self.assertIn('data-yazi="01 · 1\xa0istek"><rect class="kp-seri" y="98.57%" width="100%" height="1.43%"/>', c["tek"])
        self.assertIn('data-yazi="Pzt · İnsan 3 · Bot 1"', c["yigin"])
        self.assertEqual(c["yigin"].count('class="kp-cg-sutun"'), 2)
        self.assertIn('<span data-ozet="iki gün">iki gün</span>', c["yigin"])
        self.assertIn('<span class="kp-nokta kp-gri"></span>Bot', c["yigin"])
        # Sıfır parça çizilmez
        self.assertEqual(c["yigin"].count('<rect class="kp-gri"'), 1)
        self.assertIn("kp-cg kp-iskelet", c["iskelet"])

    def test_sinir(self):
        "Eksen sınırda biter (yuvarlanmaz), aşılınca en yüksek sütunda; sınırın kendi çizgisi ve sayısı; son sütun hep etiketli."
        script = CUBUK % (STATIC / "JS/cubuk.js").as_uri()
        c      = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True, timeout=30).stdout)
        # Eksenin üstündeki sınır da aynı çizgiyi ve sayıyı alır; soluk üst çizgi ve aynı sayının ikincisi yazılmaz, adı açıklamadadır
        self.assertIn('<div class="kp-cg-alan kp-sinirda">', c["sinir"])
        self.assertIn('<line x2="100%" y1="0.00%" y2="0.00%"/><text x="-6" y="0.00%" dy="0.35em">300</text>', c["sinir"])
        self.assertNotIn("kp-zg-ust", c["sinir"])
        self.assertIn('<span><span class="kp-cg-sinir-im"></span>günlük &lt;sınır&gt;</span>', c["sinir"])
        self.assertIn("günlük &lt;sınır&gt; 300. Sol ve sağ ok", c["sinir"])
        self.assertNotIn("kp-sinirda", c["asan"])
        self.assertEqual(re.findall(r"<span(?: class=\"kp-cg-(?:ara|son)\")?>(\d+)</span>", c["sinir"]), [f"{i:02}" for i in range(2, 24, 3)])
        self.assertIn('<span class="kp-cg-son">23</span>', c["sinir"])
        self.assertIn('<i class="kp-zg-eksen kp-zg-ust">240</i>', c["asan"])
        self.assertIn('<line x2="100%" y1="75.00%" y2="75.00%"/><text x="-6" y="75.00%" dy="0.35em">60</text>', c["asan"])
        # Sınırın sayısı eksenin sıfırına değecekse sıfır yazılmaz
        self.assertNotIn("kp-zg-alt", c["dipte"])


class Giris(unittest.TestCase):
    def test_kabuk(self):
        "Kart başlığı sayfanın h1'i; içerik caller(); logo kabuktaki gibi."
        env  = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True)
        sablon = '{% from "kekik_panel/giris.html.j2" import giris_kabugu %}{% call giris_kabugu("/s", "Giriş", "Ürün", alt="not") %}<form></form>{% endcall %}'
        html   = env.from_string(sablon).render()
        self.assertIn('<img src="/s/Images/dal.svg"', html)
        self.assertIn('<h1 id="kp-giris-baslik">Giriş</h1><form></form></section>', html)
        self.assertIn('<p class="kp-giris-alt">not</p>', html)


@unittest.skipUnless(shutil.which("node"), "node yok")
class AdresKirilimi(unittest.TestCase):
    def test_adres_nokta_ve_boluden_kirilir(self):
        """Adres şemalı da şemasız da bölüden ve alan adının noktasından sonra kırılır; şema, baştaki bölü ve dosya uzantısı ayrılmaz.
        Adres olmayan metin değişmez, işaretler kaçırılır."""
        betik = """import { adresKir } from "./Kekik/panel/Static/JS/bicim.js";
console.log(JSON.stringify([
    "https://www.ornek.com/a.xml: uyarı 2", "5xx 7: /ara 5", "http://a.b/<x>",
    "ornek.com/harita/eskiler.xml: hata 1", "(/api/v1/ara 5)", "10/12/2026", "1 / 274"
].map(adresKir)));"""
        kok   = Path(__file__).resolve().parent.parent
        cikti = subprocess.run(["node", "--input-type=module", "-e", betik], capture_output=True, text=True, check=True, cwd=kok).stdout
        self.assertEqual(json.loads(cikti), [
            "https://www.<wbr>ornek.<wbr>com/<wbr>a.xml: uyarı 2",
            "5xx 7: /ara 5",
            "http://a.<wbr>b/<wbr>&lt;x&gt;",
            "ornek.<wbr>com/<wbr>harita/<wbr>eskiler.xml: hata 1",
            "(/api/<wbr>v1/<wbr>ara 5)",
            "10/12/2026",
            "1 / 274"
        ])


if __name__ == "__main__":
    unittest.main()
