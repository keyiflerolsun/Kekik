# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kitin canlı akış bağlantısı (akis.js): kopma ve dönüş, bekçi, çevrimdışı ve `bitti`den sonra yeniden açılmama. Sahte yalnız
tarayıcı sınırında: EventSource, saat, zamanlayıcı ve pencere olayları."""

from Kekik.panel import STATIC
import json, shutil, subprocess, unittest

SAHNE = """
import { akisAc } from "%s";
let simdi = 1e12, tik, dinleyen = {}, acilan = [], cizim = 0, biten = 0, gelen = [];
Date.now = () => simdi;
globalThis.setInterval      = (f) => (tik = f, 1);
globalThis.clearInterval    = () => { tik = () => {}; };
globalThis.addEventListener = (ad, f) => { dinleyen[ad] = f; };
Object.defineProperty(globalThis, "navigator", { value : { onLine : true }, configurable : true });
globalThis.EventSource = class {
    static CONNECTING = 0; static OPEN = 1; static CLOSED = 2;
    constructor(adres) { this.adres = adres; this.readyState = 0; this.d = {}; acilan.push(this); }
    addEventListener(ad, f) { this.d[ad] = f; }
    close() { this.readyState = 2; }
    acildi() { this.readyState = 1; this.onopen(); }
    dustu(hal) { this.readyState = hal; this.onerror(); }
    olay(ad, data) { this.d[ad]({ data }); }
};
const son  = () => acilan.at(-1);
const gec  = (sn) => { simdi += sn * 1000; };
const akis = akisAc({ adres : "/ornek", olaylar : { veri : (m) => gelen.push(m) }, degisti : () => cizim++, bitti : () => biten++ });
const hal  = () => { const h = akis.hal(); return h.kopukSn == null ? h.durum : `${h.durum} ${h.kopukSn}`; };
const z    = [];
const yaz  = (...x) => z.push(x);
%s
console.log(JSON.stringify(z));
"""


@unittest.skipUnless(shutil.which("node"), "node yok")
class Akis(unittest.TestCase):
    def kos(self, adimlar: str) -> list:
        script = SAHNE % ((STATIC / "JS/akis.js").as_uri(), adimlar)
        return json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True, timeout=30).stdout)

    def test_acilis_ve_olay(self):
        z = self.kos("""yaz(hal(), son().adres); son().acildi(); yaz(hal(), cizim); son().olay("veri", "{}"); yaz(gelen);
            son().olay("nabiz", "1000000000"); yaz(hal(), cizim);""")
        self.assertEqual(z, [["baglaniyor", "/ornek"], ["canli", 1], [["{}"]], ["canli", 2]])

    def test_acilmadan_dusen_akis_kopuktur(self):
        "Açılışta 500: tarayıcı denemeyi bırakır, bekçi yeniden açar; kopma süresi ilk hatadan sayılır."
        z = self.kos("""son().dustu(2); gec(5); yaz(hal()); tik(); yaz(acilan.length, hal()); son().dustu(2); gec(5); yaz(hal());
            tik(); son().acildi(); yaz(acilan.length, hal());""")
        self.assertEqual(z, [["kopuk 5"], [2, "kopuk 5"], ["kopuk 10"], [3, "canli"]])

    def test_tarayicinin_denemesine_karisilmaz(self):
        "Ağ hatasında EventSource kendisi yeniden bağlanır: bekçi ikinci bağlantı açmaz."
        self.assertEqual(
            self.kos("son().acildi(); son().dustu(0); gec(5); tik(); yaz(acilan.length, hal()); son().acildi(); yaz(hal());"),
            [[1, "kopuk 5"], ["canli"]]
        )

    def test_nabzi_kesilen_baglanti(self):
        "Açık görünen bağlantı iki nabız (20 sn) + 5 sn sonra kopuktur; bekçi kapatıp açar, süre baştan başlamaz."
        z = self.kos("""son().acildi(); gec(45); tik(); yaz(acilan.length, hal()); gec(5); yaz(hal()); tik();
            yaz(acilan.length, acilan[0].readyState, hal());""")
        self.assertEqual(z, [[1, "canli"], ["kopuk 5"], [2, 2, "kopuk 5"]])

    def test_cevrimdisi(self):
        "Ağ düşünce hemen kopuk, çevrimdışıyken deneme yok; ağ dönünce yeniden açılır."
        z = self.kos("""son().acildi(); navigator.onLine = false; dinleyen.offline(); gec(5); tik(); yaz(acilan.length, hal());
            navigator.onLine = true; dinleyen.online(); yaz(acilan.length); son().acildi(); yaz(hal());""")
        self.assertEqual(z, [[1, "kopuk 5"], [2], ["canli"]])

    def test_bitti_sonrasi_acilmaz(self):
        "Oturum sonu: bağlantı kapanır; bekçi, ağın dönmesi, çevrimdışı ve elle bağlanma yeniden açmaz."
        z = self.kos("""son().acildi(); const bekci = tik; son().olay("bitti", ""); gec(60); bekci(); tik(); dinleyen.offline();
            dinleyen.online(); akis.yenidenBaglan(); yaz(acilan.length, son().readyState, biten, hal());""")
        self.assertEqual(z, [[1, 2, 1, "bitti"]])


if __name__ == "__main__":
    unittest.main()
