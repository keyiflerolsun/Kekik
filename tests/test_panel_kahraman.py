# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.panel kahraman ailesi: durum halkası, kahraman kartı, bölüm satırları ve eğri DOM'suz çizilir."""

from Kekik.panel import STATIC
import json, re, shutil, subprocess, unittest


KAHRAMAN = """
const { durumHalkasi } = await import("%s");
const { kahraman, bolumSatirlari } = await import("%s");
const { egri } = await import("%s");
globalThis.document = { getElementById : () => null };
const seri = (n, f = (i) => i) => Array.from({ length : n }, (_, i) => [1767225600 + i * 3600, f(i)]);
const bolum = (ad, seviye, ek = {}) => ({ ad, seviye, deger : "1", ...ek });
console.log(JSON.stringify({
    halka    : durumHalkasi([{ sayi : 1, seviye : "kritik" }, { sayi : 0, seviye : "gri" }, { sayi : 4, seviye : "uyari" }, { sayi : 2, seviye : "iyi" }],
                            { ust : "2/7", alt : "temiz" }),
    tam      : durumHalkasi([{ sayi : 3, seviye : "iyi" }], { ust : "%%100", etiket : "Hepsi <iyi>" }),
    bos      : durumHalkasi([{ sayi : 0, seviye : "iyi" }], { ust : "—", alt : "ölçülüyor" }),
    tek      : bolumSatirlari([bolum("A", "iyi"), bolum("B", "uyari", { neden : "B<x>", olcu : "gün" }), bolum("C", "kritik", { href : "#c" })]),
    cift     : bolumSatirlari([bolum("A", "iyi"), bolum("B", "iyi", { nitelik : 'data-v="b"' })]),
    hic      : bolumSatirlari([]),
    kah      : kahraman({ halka : "<i>h</i>", baslik : "Başlık", cumle : "Cümle", lejant : [{ seviye : "kritik", metin : "1 kritik" }],
                          bilgi : [["Proxmox", "3/3"]], sagBaslik : "Bölümler", satirlar : [bolum("A", "iyi")] }),
    olcum    : kahraman({ halka : "<i>h</i>", baslik : "B", cumle : "İlk tur", sagBaslik : "Bölümler", olculuyor : true,
                          satirlar : [bolum("A", "kritik", { neden : "n", href : "#a" }), bolum("B", "iyi")] }),
    yalin    : kahraman({ baslik : "B" }),
    egri     : egri(seri(10), { imlec : true, birim : "ms" }),
    sabit    : egri(seri(10, () => 5), { imlec : true }),
    esik     : egri(seri(10), { seviye : "kritik", esik : 20 }),
    biriken  : egri(seri(3), { imlec : true }),
    hucre    : egri(seri(3)),
    yok      : egri([]),
}));
"""


def coz(betik):
    return json.loads(subprocess.run(["node", "--input-type=module", "-e", betik], capture_output=True, text=True, check=True, timeout=30).stdout)


@unittest.skipUnless(shutil.which("node"), "node yok")
class Kahraman(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.k = coz(KAHRAMAN % tuple((STATIC / f"JS/{ad}.js").as_uri() for ad in ("halka", "kahraman", "egri")))

    def test_halka_dilimleri(self):
        "Sıfır dilim çizilmez; dilim uzunlukları ve aralıklar çevreyi tamamlar; hepsi sıfırsa yalnız iz; tek dilim tam halka."
        k     = self.k
        cevre = 2 * 3.141592653589793 * 42
        dilim = re.findall(
            r'class="kp-halka-dilim (kp-\w+)" cx="50" cy="50" r="42" stroke-dasharray="([\d.]+) [\d.]+" stroke-dashoffset="(-?[\d.]+)"',
            k["halka"]
        )
        self.assertEqual([d[0] for d in dilim], ["kp-kritik", "kp-uyari", "kp-iyi"])
        self.assertAlmostEqual(sum(float(d[1]) for d in dilim) + 3 * 10.5, cevre, places=1)
        self.assertEqual(float(dilim[0][2]), 0)
        self.assertAlmostEqual(-float(dilim[2][2]), cevre * 5 / 7, places=1)
        self.assertIn('role="img" aria-label="2/7 temiz"', k["halka"])
        self.assertIn("<b>2/7</b><small>temiz</small>", k["halka"])
        self.assertNotIn("kp-halka-dilim", k["bos"])
        self.assertIn('stroke-dasharray="263.89 263.89"', k["tam"])
        self.assertIn('aria-label="Hepsi &lt;iyi&gt;"', k["tam"])
        self.assertNotIn("<small>", k["tam"])

    def test_bolum_satirlari(self):
        "Tek kalan satır da tek sütun eninde (tam satır sınıfı yok); neden kaçışlı ve durum sınıflı; href bağlantı, nitelik düğme."
        k = self.k
        self.assertNotIn("kp-bolum-tam", k["tek"])
        self.assertIn('<li class="kp-bolum kp-kritik"><a class="kp-bolum-ic" href="#c">', k["tek"])
        self.assertIn('<small class="kp-bolum-neden">B&lt;x&gt;</small>', k["tek"])
        self.assertIn("<b class=\"kp-bolum-deger\">1<small>gün</small></b>", k["tek"])
        self.assertIn('<button class="kp-bolum-ic" data-v="b" type="button">', k["cift"])
        self.assertEqual(k["hic"], "")

    def test_kahraman(self):
        "Sağ yarı yoksa çıkmaz; lejant ile bilgi arasında satır kırığı; başlık h2 (sayfanın h1'i görünmez başlık)."
        k = self.k
        self.assertIn('<h2 class="kp-kahraman-baslik">Başlık</h2><p class="kp-kahraman-cumle">Cümle</p>', k["kah"])
        self.assertIn(
            '<li class="kp-lejant kp-kritik"><span class="kp-nokta"></span>1 kritik</li><li class="kp-kir" aria-hidden="true"></li><li>Proxmox <b>3/3</b></li>',
            k["kah"]
        )
        self.assertIn('<h3 class="kp-alt-baslik">Bölümler</h3><ul class="kp-bolumler" aria-label="Bölümler">', k["kah"])
        self.assertNotIn("kp-kahraman-sag", k["yalin"])
        self.assertNotIn("kp-kahraman-bilgi", k["yalin"])

    def test_kahraman_olculuyor(self):
        "Ölçülürken halka gri iz, başlık Ölçülüyor; satırlar adlarıyla yerinde, değer yerinde sönük ölçülüyor, neden ve renk yok."
        k = self.k["olcum"]
        self.assertIn('aria-busy="true"', k)
        self.assertNotIn("<i>h</i>", k)
        self.assertIn('aria-label="— ölçülüyor"', k)
        self.assertIn('<h2 class="kp-kahraman-baslik">Ölçülüyor</h2><p class="kp-kahraman-cumle">İlk tur</p>', k)
        self.assertEqual(k.count('<b class="kp-bolum-deger kp-bolum-olculuyor">ölçülüyor</b>'), 2)
        self.assertIn('<li class="kp-bolum kp-gri"><a class="kp-bolum-ic" href="#a">', k)
        self.assertNotIn("kp-bolum-neden", k)
        self.assertNotIn("kp-kritik", k)

    def test_egri(self):
        "İmleçli eğri uçları yazar, sabit seride yazmaz; eşik yalnız sorunlu seviyede; birikirken alanın ortasında sayaç."
        k = self.k
        self.assertIn('<span class="kp-egri-uc-ad">en düşük </span>0<span class="kp-egri-uc-birim">\xa0ms</span>', k["egri"])
        self.assertEqual(k["egri"].count("kp-egri-uc-isaret"), 2)
        self.assertIn('<span class="kp-egri-uclar" aria-hidden="true"></span>', k["sabit"])
        self.assertIn('class="kp-egri-esik"', k["esik"])
        self.assertIn('stroke="var(--kp-kritik)"', k["esik"])
        self.assertNotIn("kp-egri-esik", k["egri"])
        self.assertIn('style="min-height:39px" role="img" aria-label="Eğri birikiyor · 3/7 ölçüm">', k["biriken"])
        self.assertIn(">Eğri birikiyor · 3/7 ölçüm</div>", k["biriken"])
        self.assertIn('style="min-height:22px" role="img" aria-label="Eğri birikiyor · 3/7 ölçüm">Birikiyor · 3/7</div>', k["hucre"])
        self.assertIn(">Birikiyor · 0/7</div>", k["yok"])


if __name__ == "__main__":
    unittest.main()
