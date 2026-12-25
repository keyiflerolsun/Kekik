# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.panel gösterge bileşenleri: gösterge şeridi, sorun kartı ve palet araması DOM'suz çizilir."""

from Kekik.panel import STATIC
import json, re, shutil, subprocess, unittest


GOSTERGE = """
import { kpiIzgara, kpiKart } from "%s";
import { sorunKarti } from "%s";
import { ara } from "%s";
const simdi = Date.now() / 1000;
const satir = (mesaj, seviye = "uyari", ek = {}) => ({ seviye, mesaj, alt : "", basladi : simdi - 7200, alanlar : [], ...ek });
console.log(JSON.stringify({
    kpi_bos  : kpiIzgara([]),
    kpi_alt  : kpiKart({ ad : "A<", deger : "1", alt : null }),
    kpi_bilgi: kpiKart({ ad : "Kur", deger : "1", seviye : null }),
    bos      : sorunKarti([]),
    olculuyor: sorunKarti([], { bos : { tur : "olculuyor", ipucu : "neden" } }),
    tek      : sorunKarti([satir("a")]),
    ortak    : sorunKarti([satir("a"), satir("b"), satir("c"), satir("d", "kritik")], { secili : "uyari" }),
    yas      : sorunKarti([satir("a", "uyari", { alt : "güncelleme" }), satir("b")]),
    sinirli  : sorunKarti([satir("sus", "uyari", { susturuldu : true }), satir("u1"), satir("u2"), satir("k", "kritik")], { enCok : 2 }),
    sinirsiz : sorunKarti([satir("a"), satir("b")], { enCok : 2 }),
    sus      : sorunKarti([satir("a", "uyari", { susturuldu : true })]),
    ara      : ara([{ ad : "web-node2", samanlik : "web-node2 ct" }, { ad : "node2", samanlik : "node2 host" }], "NODE2").ogeler.map((o) => o.ad),
    aksan    : ara([{ ad : "Çağrı", samanlik : "cagri" }], "çağ").ogeler.length,
}));
"""


@unittest.skipUnless(shutil.which("node"), "node yok")
class Gosterge(unittest.TestCase):
    def test_kpi_sorun_palet(self):
        "Şerit boşken çıkmaz; süzgeç yalnız ikiden çok grupta, ortak yaş başlıkta bir kez; palet adın başını öne alır."
        script = GOSTERGE % tuple((STATIC / f"JS/{ad}.js").as_uri() for ad in ("kpi", "sorun", "palet"))
        g      = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True, timeout=30).stdout)
        self.assertEqual(g["kpi_bos"], "")
        self.assertNotIn("kp-kpi-alt", g["kpi_alt"])
        self.assertIn("A&lt;", g["kpi_alt"])
        self.assertIn('class="kp-kart kp-kpi"', g["kpi_bilgi"])
        self.assertNotIn("kp-nokta", g["kpi_bilgi"])
        self.assertIn('kp-sorun-yok kp-iyi"><span class="kp-nokta"></span>açık sorun yok', g["bos"])
        self.assertIn(' kp-sorun-bos"><div', g["bos"])
        self.assertIn('aria-busy="true"', g["olculuyor"])
        self.assertIn('title="neden">ölçülüyor', g["olculuyor"])
        self.assertNotIn("kp-suzgec", g["tek"])
        self.assertIn('<span class="kp-sag">1 uyarı</span>', g["tek"])
        # Üç uyarı süzgeçte: hepsi aynı yaşta, yaş başlıkta bir kez, satırlar boş; kritik satır süzülür
        self.assertIn('data-suzgec="uyari" aria-pressed="true">Uyarı 3', g["ortak"])
        self.assertIn('<span class="kp-sag">hepsi 2\u00a0sa\u00a0önce</span>', g["ortak"])
        self.assertNotIn("kp-sorun-zaman", g["ortak"])
        # Yaş mesajın altında kategoriyle birlikte; kategori yoksa yalnız yaş
        self.assertRegex(g["yas"], r'<div class="kp-sorun-alt">güncelleme · <span class="kp-sorun-zaman" title="Açıldı [^"]+">2\u00a0sa\u00a0önce</span></div>')
        self.assertRegex(g["yas"], r'<div class="kp-sorun-alt"><span class="kp-sorun-zaman"')
        # Sınırlı kart: kritik önce, kalan "tümü" düğmesinde; sınırı aşmayan listede düğme yok
        self.assertEqual(re.findall(r'kp-sorun-mesaj">([^<]+)', g["sinirli"]), ["k", "u1"])
        self.assertIn("data-sorun-tumu>tümü · 4</button>", g["sinirli"])
        self.assertNotIn("data-sorun-tumu", g["sinirsiz"])
        self.assertIn("kp-gri kp-susturuldu", g["sus"])
        self.assertIn(" kp-sorun-bos", g["sus"])
        self.assertEqual(g["ara"], ["node2", "web-node2"])
        self.assertEqual(g["aksan"], 1)


if __name__ == "__main__":
    unittest.main()
