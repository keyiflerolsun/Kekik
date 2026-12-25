# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Alt durum çubuğu (alt.html.j2, alt.js): bölmeler, sunucunun yazdığı saat, bağlantının hâlleri, uzun kopma eşiği ve yalnız değişenin
yazılması. Sahte yalnız tarayıcı sınırında: belge ve saat."""

from datetime    import datetime, timezone
from Kekik.panel import STATIC, TEMPLATES, sunucu_ani
from jinja2      import Environment, FileSystemLoader
from markupsafe  import Markup
import json, os, shutil, subprocess, unittest

SAHNE = """
globalThis.matchMedia = () => ({ matches : false, addEventListener() {} });
let simdi = Date.UTC(2026, 11, 25, 8, 30, 5), yazim = 0;
const acilis = simdi, SAYFA_ANI = %s;
Date.now = () => simdi;
// Sayfa açılalı 3 sn, yanıt geleli 2 sn
Object.defineProperty(globalThis, "performance", { value : {
    now : () => simdi - acilis + 3000, getEntriesByType : () => [{ responseStart : 1000 }] } });
// Öğe: yazılan her özellik sayılır
const oge = (ic = {}) => {
    const deger = { textContent : "", className : "", hidden : true, innerHTML : "" };
    const o     = { querySelector : (s) => ic[s] };
    for (const ad of Object.keys(deger)) Object.defineProperty(o, ad, { get : () => deger[ad], set : (d) => { yazim++; deger[ad] = d; } });
    return o;
};
const nokta = oge(), dugme = oge(), kok = new Set();
const bolme = { olcu : oge(), sorun : oge(), zaman : oge(), tarih : oge(), saat : oge(), hal : oge(), yas : oge(),
    baglanti : oge({ ".kp-nokta" : nokta, button : dugme }) };
bolme.zaman.dataset = SAYFA_ANI ? { an : String(SAYFA_ANI) } : {};
globalThis.document = {
    querySelector : (s) => bolme[s.replace(".kp-alt-", "")],
    body          : { classList : { toggle : (ad, var_) => (var_ ? kok.add(ad) : kok.delete(ad)) } },
};
const { altOlcu, altSorun, altBaglanti } = await import("%s");
const { sunucuSaati } = await import("%s");
const hal = () => ({ yazi : bolme.hal.textContent + bolme.yas.textContent, sinif : bolme.hal.className, nokta : nokta.hidden ? "" : nokta.className,
    dugme : !dugme.hidden, kutu : !bolme.baglanti.hidden, zaman : !bolme.zaman.hidden, tarih : bolme.tarih.textContent, solar : kok.has("kp-kopuk") });
const z   = [];
const yaz = (...x) => z.push(...x);
%s
console.log(JSON.stringify(z));
"""


class Sablon(unittest.TestCase):
    def ciz(self, cagri: str, **veri) -> str:
        env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True)
        return env.from_string('{% from "kekik_panel/alt.html.j2" import alt_bolmeler %}{{ ' + cagri + " }}").render(**veri)

    def test_bolmeler(self):
        "Betikle çizen ürün: boş bölmeler gerçekten boş (:empty), zaman ve bağlantı ilk çağrıya dek gizli; marka kaçırılır."
        html = self.ciz("alt_bolmeler(marka)", marka="A & <b>")
        self.assertIn('<span class="kp-alt-marka">A &amp; &lt;b&gt;</span><span class="kp-alt-olcu"></span><span class="kp-alt-sorun"></span>', html)
        self.assertIn('<span class="kp-alt-zaman" hidden>', html)
        self.assertIn('<span class="kp-alt-baglanti" hidden>', html)
        self.assertIn('<button type="button" class="kp-alt-baglan" hidden>', html)
        self.assertNotIn("\n", html)

    def test_sunucuda_cizilen_olcu(self):
        "Ölçü ve sorun sunucudan HTML gelir; işaretsiz metin kaçırılır."
        html = self.ciz("alt_bolmeler('X', olcu, sorun)", olcu=Markup("<span>Ölçü <b>1</b></span>"), sorun="<i>")
        self.assertIn('<span class="kp-alt-olcu"><span>Ölçü <b>1</b></span></span><span class="kp-alt-sorun">&lt;i&gt;</span>', html)


    def test_sunucunun_ani(self):
        "Tarih ve saat ilk HTML'de İstanbul saatiyle yazılı, bağlantı bölmesi görünür ve yazısı yalnız yer tutar."
        an   = datetime(2026, 12, 24, 21, 30, 5, tzinfo=timezone.utc)
        html = self.ciz("alt_bolmeler('X', an=an)", an=sunucu_ani(an))
        self.assertIn(
            f'<span class="kp-alt-zaman" data-an="{an.timestamp()}"><span class="kp-alt-tarih">Cuma, 25 Aralık 2026</span>'
            '<span class="kp-alt-saat">00:30:05</span></span><span class="kp-alt-baglanti"><span class="kp-nokta kp-gri">', html
        )
        self.assertIn('<span class="kp-alt-hal kp-alt-bekler" role="status" aria-live="polite">canlı</span>', html)
        self.assertNotIn("\n", html)
        self.assertRegex((STATIC / "CSS/alt.css").read_text("utf-8"), r"\.kp-alt-bekler \{ visibility: hidden; \}")


    def test_akissiz_sayfa_verinin_saatiyle_gelir(self):
        an, veri = sunucu_ani(datetime(2026, 12, 25, 9, 40, tzinfo=timezone.utc)), sunucu_ani(datetime(2026, 12, 25, 9, 35, tzinfo=timezone.utc))
        html     = self.ciz("alt_bolmeler('X', an=an, veri=veri)", an=an, veri=veri)
        self.assertIn('<span class="kp-alt-baglanti"><span class="kp-nokta kp-gri" hidden></span>', html)
        self.assertIn('<span class="kp-alt-hal" role="status" aria-live="polite">Veri 12:35</span>', html)
        self.assertIn('<span class="kp-alt-baglanti" hidden>', self.ciz("alt_bolmeler('X', an=an, veri=false)", an=an))


class Dokunma(unittest.TestCase):
    def test_dugmenin_alani_cubugun_ustune_tasar(self):
        "44 px'lik katman 28 px'lik çubuğun dibinden yukarı açılır; çubuk dikeyde kesseydi 28 px'te kalırdı."
        css   = (STATIC / "CSS/alt.css").read_text("utf-8")
        cubuk = css.split(".kp-alt {", 1)[1].split("}", 1)[0]
        self.assertIn("overflow-x: clip;", cubuk)
        self.assertNotIn("overflow: hidden", cubuk)
        katman = css.split(".kp-alt-baglan::after {", 1)[1].split("}", 1)[0]
        self.assertIn("bottom: calc(50% - var(--kp-alt-yukseklik) / 2); width: max(100%, 44px); height: 44px;", katman)


@unittest.skipUnless(shutil.which("node"), "node yok")
class Cubuk(unittest.TestCase):
    def kos(self, adimlar: str, an: float | None = None, dilim: str = "Europe/Istanbul") -> list:
        script = SAHNE % (json.dumps(an), (STATIC / "JS/alt.js").as_uri(), (STATIC / "JS/bicim.js").as_uri(), adimlar)
        return json.loads(subprocess.run(
            ["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True, timeout=30,
            env = {**os.environ, "TZ" : dilim}
        ).stdout)

    def test_haller(self):
        ilk, canli, kisa, uzun, donen = self.kos("""
            altBaglanti({ durum : "baglaniyor" }); simdi += 1000; altBaglanti({ durum : "baglaniyor" }); yaz(hal()); simdi -= 1000;
            const veriAn = simdi;
            altBaglanti({ durum : "canli", veriAn }); yaz(hal());
            simdi += 29000; altBaglanti({ durum : "kopuk", kopukSn : 29, veriAn }); yaz(hal());
            simdi += 91000; altBaglanti({ durum : "kopuk", kopukSn : 120, veriAn }); yaz(hal());
            altBaglanti({ durum : "canli", veriAn }); yaz(hal());""")
        self.assertEqual((ilk["yazi"], ilk["nokta"], ilk["tarih"], ilk["zaman"], ilk["kutu"]), ("bağlanıyor…", "kp-nokta kp-gri", "", True, True))
        self.assertEqual((canli["yazi"], canli["sinif"], canli["nokta"]), ("canlı", "kp-alt-hal kp-renkli kp-iyi", "kp-nokta kp-iyi kp-nabiz"))
        self.assertEqual(canli["tarih"], "Cuma, 25 Aralık 2026")
        self.assertEqual((kisa["yazi"], kisa["sinif"], kisa["dugme"], kisa["solar"]), ("koptu · 29\u00a0sn", "kp-alt-hal", False, False))
        self.assertEqual((uzun["yazi"], uzun["dugme"], uzun["solar"]), ("koptu · 2\u00a0dk", True, True))
        self.assertEqual(donen, canli)

    def test_sayfa_gecisinde_saat_bos_kalmaz(self):
        "Sunucunun günü ilk çağrıda yazılır, cihaz başka günde ve başka dilimde olsa da; yanıttan beri geçen 2 sn üstüne sayılır."
        an = datetime(2026, 10, 28, 21, 15, tzinfo=timezone.utc)
        z  = self.kos(
            """altBaglanti({ durum : "baglaniyor" }); yaz(hal().tarih, bolme.saat.textContent);
            simdi += 1000; altBaglanti({ durum : "canli" }); yaz(hal().tarih, bolme.saat.textContent);""", an.timestamp(), "America/New_York"
        )
        self.assertEqual(z, ["Perşembe, 29 Ekim 2026", "00:15:02", "Perşembe, 29 Ekim 2026", "00:15:03"])

    def test_sunucu_ve_betik_ayni_yazar(self):
        "Sunucunun yazdığı tarih ve saat betiğinkiyle harfi harfine aynıdır: ilk çağrı metni değiştirmez."
        anlar = [datetime(2026, ay, 5 + ay, ay * 2 - 1, 7, 9, tzinfo=timezone.utc) for ay in range(1, 13)]
        z     = self.kos(f"""for (const an of {json.dumps([an.timestamp() for an in anlar])}) {{
            sunucuSaati(an); altBaglanti({{ durum : "canli" }}); yaz([bolme.tarih.textContent, bolme.saat.textContent]); }}""")
        self.assertEqual(z, [[yazi["tarih"], yazi["saat"]] for yazi in map(sunucu_ani, anlar)])

    def test_kisa_baglanti_yazilmaz(self):
        'Bir saniyeden kısa süren bağlantıda bölme "canlı"nın yerini tutar; aşınca "bağlanıyor…" yazılır.'
        z = self.kos("""const bak = () => yaz([hal().yazi, hal().sinif, hal().kutu]);
            altBaglanti({ durum : "baglaniyor" }); bak(); simdi += 999; altBaglanti({ durum : "baglaniyor" }); bak();
            simdi += 1; altBaglanti({ durum : "baglaniyor" }); bak();""")
        self.assertEqual(z, [["canlı", "kp-alt-hal kp-alt-bekler", True]] * 2 + [["bağlanıyor…", "kp-alt-hal", True]])

    def test_akissiz_sayfa_canli_demez(self):
        "Verinin saati yazılır, nokta yok; veri gelmemişse bağlantı bölmesi çizilmez, saat durur."
        yok, var = self.kos("""altBaglanti({ durum : "veri" }); yaz(hal()); altBaglanti({ durum : "veri", veriAn : simdi }); yaz(hal());""")
        self.assertEqual((yok["kutu"], yok["zaman"], yok["yazi"]), (False, True, ""))
        self.assertEqual((var["kutu"], var["yazi"], var["nokta"], var["dugme"]), (True, "Veri 11:30", "", False))

    def test_verisiz_kopuk_yas_uydurmaz(self):
        self.assertEqual(self.kos("""altBaglanti({ durum : "kopuk", kopukSn : 40 }); yaz(hal().yazi);"""), ["koptu"])

    def test_bitti_cubuga_dokunmaz(self):
        self.assertEqual(
            self.kos("""altBaglanti({ durum : "canli" }); yazim = 0; simdi += 5000; altBaglanti({ durum : "bitti" }); yaz(yazim, hal().yazi);"""),
            [0, "canlı"]
        )

    def test_yalniz_degisen_yazilir(self):
        "Aynı saniyede hiçbir şey, sonraki saniyede yalnız saat; kopukta saat ile yaş. Hâl yeniden yazılmaz."
        z = self.kos("""
            altBaglanti({ durum : "canli" }); yazim = 0;
            altBaglanti({ durum : "canli" }); yaz(yazim);
            simdi += 1000; altBaglanti({ durum : "canli" }); yaz(yazim, bolme.saat.textContent);
            const veriAn = simdi - 40000, h = { durum : "kopuk", veriAn }; altBaglanti({ ...h, kopukSn : 40 }); yazim = 0;
            simdi += 1000; altBaglanti({ ...h, kopukSn : 41 }); yaz(yazim);""")
        self.assertEqual(z, [0, 1, "11:30:06", 2])

    def test_saat_sunucunun(self):
        "Kayık istemci saati ve verinin yazılan saati düzeltilir; verinin yaşı istemci saatiyle ölçüldüğü için oynamaz."
        z = self.kos("""sunucuSaati(simdi / 1000 + 3600); altBaglanti({ durum : "kopuk", kopukSn : 5, veriAn : simdi - 5000 });
            yaz(bolme.saat.textContent, bolme.yas.textContent); altBaglanti({ durum : "veri", veriAn : simdi - 60000 }); yaz(hal().yazi);""")
        self.assertEqual(z, ["12:30:05", " · 5\u00a0sn", "Veri 12:29"])

    def test_yeniden_baglanma(self):
        "Düğme aynı öğedir, son verilen işi çağırır."
        z = self.kos("""let n = 0; const h = { durum : "kopuk", kopukSn : 40 };
            altBaglanti({ ...h, baglan : () => { n += 1; } }); altBaglanti({ ...h, baglan : () => { n += 10; } }); dugme.onclick(); yaz(n);""")
        self.assertEqual(z, [10])

    def test_olcu_ve_sorun(self):
        z = self.kos("""altOlcu(null); yaz(bolme.olcu.innerHTML.split("kp-isk-hap").length - 1);
            altOlcu("<span>a · b</span>"); yaz(bolme.olcu.innerHTML); altOlcu(""); yaz(bolme.olcu.innerHTML);
            altSorun({ kritik : 0, uyari : 3 }); yaz(bolme.sorun.innerHTML);
            altSorun({ kritik : "<b>", uyari : 0 }); yaz(bolme.sorun.innerHTML);
            altSorun(null); yaz(bolme.sorun.innerHTML);""")
        self.assertEqual(z, [
            3, "<span>a ·\u00a0b</span>", "", '<span class="">0 kritik</span><span class="kp-renkli kp-uyari">3 uyarı</span>',
            '<span class="kp-renkli kp-kritik">NaN kritik</span><span class="">0 uyarı</span>', ""
        ])


if __name__ == "__main__":
    unittest.main()
