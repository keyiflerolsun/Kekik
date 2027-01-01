# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.panel Jinja makroları: JS bileşenleriyle aynı HTML; satır içi stil ve betik yazmaz, sunucuda çizilen sayfa betiksiz tamdır."""

from Kekik.panel import STATIC, TEMPLATES
from jinja2      import Environment, FileSystemLoader
from markupsafe  import Markup
import json, re, shutil, subprocess, unittest

LOGO     = '<img src="data:," alt="">'
SATIRLAR = [
    {"ad" : "A & <b>", "sag" : "1", "nokta" : "kp-uyari"},
    {"ad" : "/api/v1/<x>", "sag" : "2", "kod" : True, "sinif" : "kp-kritik"},
    {"ad" : "Logolu", "sag" : "3", "bas" : LOGO, "alt" : "alt <metin>", "orta" : "<b>%4</b>"},
    {"ad" : "Noktalı", "sag" : "5", "nokta" : "kp-iyi", "alt" : "192.0.2.1", "orta" : "6 sn"},
    {"ad" : "Alt metinli", "sag" : "", "alt" : "yalnız alt"},
    {"ad" : "Paylı", "sag" : "6", "pay" : 62.25},
    {"ad" : "Taşan pay", "sag" : "7", "pay" : 140, "orta" : "x"},
    {"ad" : "Sıfır pay", "sag" : "0", "pay" : 0},
]
TABLO    = {
    "sutunlar" : [
        {"ad" : "Hata"}, {"ad" : "Kod", "alt" : True}, {"ad" : "Tür", "alt" : True, "genis" : True}, {"ad" : "Durum", "etiket" : False},
        {"ad" : "Kayıt", "sayi" : True}, {"ad" : "", "eylem" : True},
    ],
    "satirlar" : [["a · b", "—", "Kalıcı", "x", "1", ""], ["c", "404", "", "y", "2", "z"]],
}
KPI      = [
    {"ad" : "Kayıt · <b>", "deger" : "<b>1</b>", "alt" : "3 makine · 136 vekil", "seviye" : "uyari", "href" : "/ornek?a=1&b=2"},
    {"ad" : "Düğme", "deger" : "2", "ek" : "<i></i>"},
    {"ad" : "Kutu", "deger" : "3", "alt" : None, "seviye" : None, "dugme" : False},
    {"ad" : "Bilinmeyen", "deger" : "4", "seviye" : "yok"},
]
SORUN    = [
    {"seviye" : "kritik", "mesaj" : "Açılır <x>", "alt" : "bir, iki", "alanlar" : [["Ad", "<b>değer</b>"]], "son" : '<span class="kp-grup-ok"></span>'},
    {"seviye" : "uyari", "mesaj" : "Bağlantı", "href" : "/ornek#a"},
    {"seviye" : "gri", "mesaj" : "Bilgi", "son" : "02.23"},
]
CUBUK    = {
    "tek"    : {
        "etiketler" : [f"{i:02}" for i in range(24)],
        "seriler"   : [{"ad" : "İstek", "degerler" : [0, 1, 1234, *range(21)]}],
        "etiket"    : "Saat <x>",
        "birim"     : "istek"
    },
    "dakika" : {"etiketler" : [str(i) for i in range(60)], "seriler" : [{"ad" : "Kayıt", "degerler" : [i % 13 for i in range(60)]}], "ozet" : "en yüksek 12"},
    "yigin"  : {
        "etiketler" : ["Pzt", "Sal"], "adlar" : ["Pazartesi", "Salı"],
        "seriler"   : [{"ad" : "İnsan", "degerler" : [3000000, 1]}, {"ad" : "Bot", "degerler" : [1, 0], "sinif" : "kp-gri"}],
    },
    # Sınır eksenin üstünde (altta kalan günler), aşılmış, uç sayıya değecek kadar yakın ve adlı.
    "sinir"  : {
        "etiketler" : [str(i) for i in range(30)],
        "seriler"   : [{"ad" : "Belge", "degerler" : [i * 8 for i in range(30)]}],
        "sinir"     : 300,
        "sondan"    : True
    },
    "asan"   : {"etiketler" : ["a", "b"], "seriler" : [{"ad" : "x", "degerler" : [200, 7]}], "sinir" : 100},
    "alt"    : {"etiketler" : ["a", "b"], "seriler" : [{"ad" : "x", "degerler" : [240, 7]}], "sinir" : 20},
    "ust"    : {"etiketler" : ["a", "b"], "seriler" : [{"ad" : "x", "degerler" : [310, 7]}], "sinir" : 300, "sinir_adi" : "günlük sınır"},
    "adli"   : {
        "etiketler" : ["a", "b"],
        "seriler"   : [{"ad" : "x", "degerler" : [30, 7]}, {"ad" : "y", "degerler" : [1, 0], "sinif" : "kp-iyi"}],
        "sinir"     : 60,
        "sinir_adi" : "günlük sınır"
    },
    "bos"    : {"etiketler" : ["a"], "seriler" : [{"ad" : "x", "degerler" : [0]}]},
    "kayitsiz"      : {
        "etiketler" : ["26", "27", "28"], "adlar" : ["26 Ara", "27 Ara", "28 <Ara>"],
        "seriler"   : [{"ad" : "İnsan", "degerler" : [90, 0, 3]}, {"ad" : "Bot", "degerler" : [None, 0, 0], "sinif" : "kp-gri"}],
        "etiket"    : "Arama",
        "kayitsiz"  : 2
    },
    "kayitsiz_yazi" : {
        "etiketler" : ["a", "b", "c"], "seriler" : [{"ad" : "x", "degerler" : [0, 0, 7]}],
        "sinir"     : 5, "sinir_adi" : "sınır", "kayitsiz" : 1, "kayitsiz_yazi" : "sayaç <yok>"
    },
    "kayitsiz_bos"  : {"etiketler" : ["a", "b"], "seriler" : [{"ad" : "x", "degerler" : [4, 0]}], "kayitsiz" : 1},
} | {f"tavan{n}" : {"etiketler" : ["a"], "seriler" : [{"ad" : "x", "degerler" : [n]}]} for n in (1, 10, 12, 15, 16, 21, 26, 32, 51, 61, 99, 1000, 1200)}
EGILIM   = [[], [5], [3, 3, 3], [0, 1, 4, 16], [1.5, -2, 0.25], [*range(9)], [i * 37 % 81 for i in range(30)], [i * i % 64 for i in range(65)]]
DAGILIM  = [
    [{"ad" : "döndü <b>", "sayi" : 1500, "sinif" : "kp-iyi"}, {"ad" : "yok", "sayi" : 0}, {"ad" : "dönmedi", "sayi" : 100}],
    [{"ad" : "tek", "sayi" : 1}], [{"ad" : "yok", "sayi" : 0}], []
]
VERI     = {"dagilim" : DAGILIM, "egilim" : EGILIM, "satirlar" : SATIRLAR, "tablo" : TABLO, "kpi" : KPI, "sorun" : SORUN, "cubuk" : CUBUK}

JS = """
globalThis.document = { getElementById : () => null };
const { dagilim, satirlar, tablo, sikIzgara, iskeletSatirlar } = await import("%(kok)s/bilesen.js");
const { kpiIzgara }    = await import("%(kok)s/kpi.js");
const { sorunKarti }   = await import("%(kok)s/sorun.js");
const { cubukGrafigi } = await import("%(kok)s/cubuk.js");
const { egilim }       = await import("%(kok)s/egri.js");
const v = %(veri)s;
console.log(JSON.stringify({
    satirlar : satirlar(v.satirlar, { sinif : "kp-uc kp-sutunlu" }),
    tablo    : tablo({ ...v.tablo, siki : true, ikili : true }),
    genis    : tablo(v.tablo),
    izgara   : sikIzgara(["<b></b>", "<i></i>"], "kp-yalin"),
    iskelet  : iskeletSatirlar(3),
    kpi      : kpiIzgara(v.kpi, { etiket : "Özet", sinif : "ek" }),
    sorun    : v.sorun.map((s) => sorunKarti([s]).match(/<li.*<\\/li>/s)[0]),
    cubuk    : Object.fromEntries(Object.entries(v.cubuk).map(([k, o]) => [k, cubukGrafigi({ ...o, sinirAdi : o.sinir_adi, kayitsizYazi : o.kayitsiz_yazi })])),
    dagilim  : v.dagilim.map(dagilim),
    egilim   : v.egilim.map((d) => egilim(d, { sinif : d.length > 9 ? "kp-kritik" : "" })),
}));
"""
JINJA = """
{%- from "kekik_panel/bilesen.html.j2" import dagilim, satirlar, tablo, sik_izgara, iskelet_satirlar -%}
{%- from "kekik_panel/gosterge.html.j2" import kpi_izgara -%}
{%- from "kekik_panel/sorun.html.j2" import sorun_satiri -%}
{%- from "kekik_panel/cubuk.html.j2" import cubuk_grafigi -%}
{%- from "kekik_panel/egri.html.j2" import egilim -%}
{%- set c = namespace(cubuk={}, sorun=[], egilim=[], dagilim=[]) -%}
{%- for d in v.dagilim %}{% set c.dagilim = c.dagilim + [dagilim(d)] %}{% endfor -%}
{%- for d in v.egilim %}{% set c.egilim = c.egilim + [egilim(d, "kp-kritik" if d | length > 9 else "")] %}{% endfor -%}
{%- for k, o in v.cubuk.items() %}{% set c.cubuk = dict(c.cubuk, **{k : cubuk_grafigi(**o)}) %}{% endfor -%}
{%- for s in v.sorun %}{% set c.sorun = c.sorun + [sorun_satiri(s)] %}{% endfor -%}
{{ {"satirlar" : satirlar(v.satirlar, sinif="kp-uc kp-sutunlu"), "tablo" : tablo(v.tablo.sutunlar, v.tablo.satirlar, siki=true, ikili=true),
    "genis" : tablo(v.tablo.sutunlar, v.tablo.satirlar), "izgara" : sik_izgara(["<b></b>" | safe, "<i></i>" | safe], "kp-yalin"),
    "iskelet" : iskelet_satirlar(3), "kpi" : kpi_izgara(v.kpi, "Özet", "ek"), "sorun" : c.sorun, "cubuk" : c.cubuk,
    "egilim" : c.egilim, "dagilim" : c.dagilim} | tojson }}"""

HTML_ALAN = {"bas", "orta", "deger", "ek", "son"}


def isaretli(veri):
    "JS'in HTML saydığı alanlar Jinja'ya Markup olarak verilir."
    if isinstance(veri, dict):
        return {
            k : Markup(v) if k in HTML_ALAN and isinstance(v, str) else [[a, Markup(d)] for a, d in v] if k == "alanlar" else isaretli(v)
            for k, v in veri.items()
        }

    return [isaretli(v) for v in veri] if isinstance(veri, list) else veri


def cizer(metin: str, **veri) -> str:
    return Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True).from_string(metin).render(**veri)


class Makro(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.jinja = json.loads(cizer(JINJA, v=isaretli(VERI)))

    @unittest.skipUnless(shutil.which("node"), "node yok")
    def test_js_ile_ayni_html(self):
        betik = JS % {"kok" : (STATIC / "JS").as_uri(), "veri" : json.dumps(VERI)}
        js    = json.loads(subprocess.run(["node", "--input-type=module", "-e", betik], capture_output=True, text=True, check=True, timeout=30).stdout)
        for ad, beklenen in js.items():
            with self.subTest(ad):
                self.assertEqual(self.jinja[ad], beklenen)

    def test_stil_ve_betik_yok(self):
        "Satır içi stil kapalı sayfada `style` hiç uygulanmaz: ölçü öznitelik ya da CSS'ten gelir."
        self.assertNotRegex(json.dumps(self.jinja), r"style=|<script")

    def test_bos_alt_hucre(self):
        "Boş ve çizgili alt hücre işaretlenir (telefonda çizilmez), dolu hücre işaretlenmez; geniş tablo da aynı işareti taşır."
        self.assertEqual(re.findall(r"data-bos>([^<]*)<", self.jinja["tablo"]), ["—", ""])

    def test_sorun_turleri(self):
        "Alanlı satır açılır, href'li satır bağlantı, ikisi de yoksa düz satır; ayrıntılı düz satır caller() ile hep açık kutu taşır."
        acilir, bag, duz = self.jinja["sorun"]
        self.assertIn("<details><summary>", acilir)
        self.assertIn('<a class="kp-sorun-satir" href="/ornek#a">', bag)
        self.assertIn('kp-gri" data-seviye="gri"><div class="kp-sorun-satir">', duz)
        kutu = cizer(
            '{% from "kekik_panel/sorun.html.j2" import sorun_satiri %}'
            '{% call sorun_satiri({"seviye" : "uyari", "mesaj" : "a"}) %}<p>x</p>{% endcall %}'
        )
        self.assertIn('</div><div class="kp-sorun-ayrinti"><p>x</p></div></li>', kutu)

    def test_sorun_sutunlari(self):
        "Tek sayıda satırın fazlası ilk sütunda; tek satırda ikinci sütun çizilmez."
        cagir = '{% from "kekik_panel/sorun.html.j2" import sorun_sutunlari %}{{ sorun_sutunlari(s) }}'
        self.assertEqual(cizer(cagir, s=[Markup("<li>1</li>"), Markup("<li>2</li>"), Markup("<li>3</li>")]).count("<li>"), 3)
        self.assertIn("<li>1</li><li>2</li></ul><ul", cizer(cagir, s=[Markup(f"<li>{i}</li>") for i in (1, 2, 3)]))
        self.assertEqual(cizer(cagir, s=[Markup("<li>1</li>")]).count("<ul"), 1)

    def test_grup_ve_bag_satiri(self):
        "Yalın adda açma oku adın önünde, alt metinli adda satırın en sağında; bağlantı satırı ok ve adres taşır."
        cagir = (
            '{% from "kekik_panel/bilesen.html.j2" import grup_satir, bag_satir %}'
            '{% call grup_satir(o, acik) %}<p>x</p>{% endcall %}{{ bag_satir(o, "/ornek#b") }}'
        )
        yalin = cizer(cagir, o={"ad" : "3 <ölçüm>", "nokta" : "kp-iyi"}, acik=True)
        self.assertIn('<details class="kp-grup-satir" open><summary class="kp-satir"><span class="kp-satir-ad"><span class="kp-nokta kp-iyi"></span>'
                      '<span class="kp-grup-ok"></span>3 &lt;ölçüm&gt;</span></summary><p>x</p></details>', yalin)
        altli = cizer(cagir, o={"ad" : "Vekiller", "alt" : "112 canlı", "nokta" : "kp-uyari", "sag" : "24 kapalı", "sinif" : "kp-uyari"}, acik=False)
        self.assertIn('</span></span><span class="kp-satir-sag kp-uyari">24 kapalı</span><span class="kp-grup-ok"></span></summary>', altli)
        self.assertIn('<a class="kp-satir kp-satir-bag" href="/ornek#b">', altli)

    def test_bag_suzgec(self):
        "Etkin çip aria-current; sayı binlik ayraçlı, sıfırda boyanmaz."
        html = cizer('{% from "kekik_panel/suzgec.html.j2" import bag_suzgec %}{{ bag_suzgec("Süzgeç", s) }}', s=[
            {"ad" : "Hepsi", "adres" : "?a", "say" : 1234, "etkin" : True}, {"ad" : "Bitiyor", "adres" : "?b=1&c", "say" : 0, "sinif" : "kp-kritik"}, {
                "ad"    : "Bölüm",
                "adres" : "#x"
            },
        ])
        self.assertIn('<a class="kp-cip" href="?a" aria-current="true">Hepsi<span class="kp-cip-say">1.234</span></a>', html)
        self.assertIn('href="?b=1&amp;c">Bitiyor<span class="kp-cip-say">0</span></a><a class="kp-cip" href="#x">Bölüm</a>', html)
        self.assertIn('<nav class="kp-suzgec" aria-label="Süzgeç">', html)

    def test_bag_suzgec_tek_satir(self):
        "`tek` kitin sınıfını ekler, ürünün sınıfı yanında kalır."
        html = cizer('{% from "kekik_panel/suzgec.html.j2" import bag_suzgec %}{{ bag_suzgec("Süzgeç", [], "urun", tek=true) }}')
        self.assertIn('<nav class="kp-suzgec kp-suzgec-tek urun" aria-label="Süzgeç">', html)

    def test_az_etiketli_eksen(self):
        "Darda her ikinci etiket gizlenir; dört ve daha az etiketin hepsi kalır."
        cagir = '{% from "kekik_panel/cubuk.html.j2" import cubuk_grafigi %}{{ cubuk_grafigi(e, [{"ad" : "Kayıt", "degerler" : e | map("length") | list}]) }}'
        for n, gizli in ((2, 0), (4, 0), (5, 2)):
            with self.subTest(n):
                self.assertEqual(cizer(cagir, e=["ab"] * n).count("kp-cg-ara"), gizli)

    def test_kayitsiz_sutun(self):
        "Kaydı olmayan sütun 0 değil yazısını okur, değeri toplama ve eksene girmez; kayıtlı sütunların toplamı 0 ise boş hâl kalır."
        cizim = self.jinja["cubuk"]
        html  = cizim["kayitsiz"]
        self.assertIn('aria-label="Arama: İnsan toplam 3, Bot toplam 0, 26 Ara–27 Ara kayıt yok. Sol', html)
        self.assertEqual(re.findall(r'data-yazi="([^"]*)"', html), ["26 Ara · kayıt yok", "27 Ara · kayıt yok", "28 &lt;Ara&gt; · İnsan 3 · Bot 0"])
        self.assertIn('<foreignObject width="66.67%" height="100%"><div><span>kayıt yok</span>', html)
        self.assertEqual(html.count("<rect"), 1)
        self.assertIn(", sınır 5, a sayaç &lt;yok&gt;. Sol", cizim["kayitsiz_yazi"])
        self.assertEqual(cizim["kayitsiz_bos"], cizim["bos"])
        self.assertNotIn("kayitsiz", cizim["tek"])

    def test_pay_ve_dagilim(self):
        "Çubuğun ve şerit parçasının eni SVG özniteliğidir; pay 100'ü geçmez, 0 olan parça çizilmez, hepsi 0 ise şerit yok."
        enler = re.findall(r'<i class="kp-pay" aria-hidden="true"><svg width="([^"]+)">', self.jinja["satirlar"])
        self.assertEqual(enler, ["62.3%", "100.0%", "0.0%"])
        serit = self.jinja["dagilim"][0]
        self.assertIn('aria-label="1.500 döndü &lt;b&gt;, 100 dönmedi">', serit)
        self.assertIn('<svg class="kp-iyi" width="93.8%"></svg><svg class="kp-dagilim-notr" width="6.3%"></svg></div>', serit)
        self.assertNotIn("yok", serit)
        self.assertEqual(self.jinja["dagilim"][2:], ["", ""])

    def test_egilim(self):
        self.assertEqual(self.jinja["egilim"][:2], ["", ""])
        self.assertIn(
            'class="kp-egilim" viewBox="0 0 48 14" preserveAspectRatio="none" aria-hidden="true"><polyline points="1.0,13.0 16.3,12.3 ',
            self.jinja["egilim"][3]
        )

    def test_sik_hucre(self):
        html = cizer(
            '{% from "kekik_panel/bilesen.html.j2" import sik_hucre %}'
            '{{ sik_hucre({"ad" : "1.2.3.4", "nokta" : "kp-iyi", "kod" : true, "sag" : "2 sa"}) }}'
        )
        self.assertEqual(
            html,
            '<div class="kp-sik-hucre"><span class="kp-nokta kp-iyi"></span><span class="kp-isim kp-kod">1.2.3.4</span><small>2 sa</small></div>'
        )


if __name__ == "__main__":
    unittest.main()
