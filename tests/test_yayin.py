# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.api.event_stream: haber ve kalp atışı akışa düşer, kopan bağlantı bırakılır, açık akış kapanışı (TERM, HUP) bekletmez."""

from contextlib import contextmanager
from fastapi    import FastAPI, Request
from Kekik.api  import Signal, event_stream, add_request_logging, SERVER
from pathlib    import Path
from tempfile   import TemporaryDirectory
from time       import monotonic, sleep
import httpx2, os, signal, socket, subprocess, sys, threading, unittest, uvicorn

# Süreç testlerinin uygulaması: akış, işçi kimliği ve ürünlerin kullandığı istek günlüğü middleware'i
APP = """
from fastapi   import FastAPI, Request
from Kekik.api import Signal, event_stream, add_request_logging
import os

app, haber = FastAPI(), Signal()
add_request_logging(app)

async def oku():
    return [("pid", str(os.getpid()))]

@app.get("/akis")
async def akis(request: Request):
    return event_stream(request, haber, oku)
"""
# Kapanış süresinin sınırı 10 sn (SERVER): akış kendini bitirmezse kapanış bunu doldurur
SINIR = 5


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def olaylar(yanit: httpx2.Response):
    "Akıştaki (ad, veri) olayları; bağlantı kapanınca biter."
    ad = None
    for satir in yanit.iter_lines():
        if satir.startswith("event: "):
            ad = satir[7:]
        elif satir.startswith("data: "):
            yield ad, satir[6:]


def bekle(kosul, sure=5):
    son = monotonic() + sure
    while not kosul():
        if monotonic() > son:
            return False

        sleep(0.02)

    return True


@contextmanager
def ic_sunucu(app):
    "Sunucu testin sürecinde, ayrı thread'de (sinyal işleyicisi kurulmaz)."
    port   = free_port()
    sunucu = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, **SERVER))
    ip     = threading.Thread(target=sunucu.run)
    ip.start()
    try:
        assert bekle(lambda: sunucu.started)
        yield f"http://127.0.0.1:{port}", sunucu
    finally:
        sunucu.should_exit = True
        ip.join()


class Akis(unittest.TestCase):
    def setUp(self):
        self.haber = Signal()
        self.app   = FastAPI()
        add_request_logging(self.app)

        async def oku():
            return [("sayi", str(self.haber.count))]

        @self.app.get("/akis")
        async def akis(request: Request):
            return event_stream(request, self.haber, oku, heartbeat=0.3)

    def test_haber_ve_kalp_atisi(self):
        with ic_sunucu(self.app) as (adres, _), httpx2.stream("GET", f"{adres}/akis", timeout=5) as y:
            self.assertEqual(
                (y.headers["Content-Type"], y.headers["X-Accel-Buffering"], y.headers["Cache-Control"]),
                ("text/event-stream; charset=utf-8", "no", "no-cache, no-transform")
            )
            gelen = olaylar(y)
            (ilk, _), (ad, an) = next(gelen), next(gelen)
            self.assertEqual((ilk, ad), ("sayi", "nabiz"))
            self.assertRegex(an, r"^\d{10}\.\d{3}$")
            # Haber yokken de kalp atışı gelir; haber başka thread'den (testin) verilir
            self.assertEqual([next(gelen), next(gelen)[0]], [("sayi", "0"), "nabiz"])
            self.haber.notify()
            self.assertTrue(any(veri == "1" for (ad, veri), _ in zip(gelen, range(4)) if ad == "sayi"))

    def test_kopan_baglanti_birakilir(self):
        with ic_sunucu(self.app) as (adres, _):
            with httpx2.stream("GET", f"{adres}/akis", timeout=5) as y:
                # Üreteç bloğun sonuna dek tutulur: bırakılınca httpx2 bağlantıyı orada kapatır
                gelen = olaylar(y)
                next(gelen)
                self.assertTrue(self.haber.wakes, "akış haberi beklemiyor")

            self.assertTrue(bekle(lambda: not self.haber.wakes), "kopan bağlantının akışı sürüyor")

    def test_kapanis_oteki_sunucuya_gecmez(self):
        # İlk sunucu açık akışla kapanır; aynı süreçteki ikincinin akışı sürer
        for _ in range(2):
            with ic_sunucu(self.app) as (adres, sunucu), httpx2.stream("GET", f"{adres}/akis", timeout=5) as y:
                gelen = olaylar(y)
                self.assertEqual([next(gelen)[0] for _ in range(6)], ["sayi", "nabiz"] * 3)
                basla              = monotonic()
                sunucu.should_exit = True
                list(gelen)
                self.assertLess(monotonic() - basla, SINIR)

    def test_kapanis_surerken_gelen_istek(self):
        # Boştaki bağlantı kapanışta kesilmez; ondan gelen akış isteği ilk turu yazıp biter
        with ic_sunucu(self.app) as (adres, sunucu), httpx2.Client(timeout=5) as istemci:
            istemci.get(f"{adres}/yok")
            sunucu.should_exit = True
            self.assertTrue(bekle(lambda: sunucu.lifespan.state["kekik_closing"].count))
            with istemci.stream("GET", f"{adres}/akis") as y:
                self.assertEqual([ad for ad, _ in olaylar(y)], ["sayi", "nabiz"])


class Surec(unittest.TestCase):
    "Yöneticili sunucu (basla): dört açık akışla durdurma ve işçi yenileme."

    def setUp(self):
        klasor = TemporaryDirectory()
        self.addCleanup(klasor.cleanup)
        Path(klasor.name, "uygulama.py").write_text(APP)
        port        = free_port()
        self.gunluk = Path(klasor.name, "gunluk")
        komut       = f"from Kekik.api import basla; basla('uygulama:app', 'test', '127.0.0.1', {port}, 2)"
        with self.gunluk.open("w") as cikti:
            self.surec = subprocess.Popen([sys.executable, "-c", komut], cwd=klasor.name, env=os.environ | {"KEKIK_LOG_DIR" : ""}, stdout=cikti, stderr=cikti)

        self.addCleanup(self.durdur)
        self.adres = f"http://127.0.0.1:{port}/akis"
        self.assertTrue(bekle(self.acik, 30), "sunucu açılmadı")

    def durdur(self):
        self.surec.terminate()
        self.surec.wait(timeout=20)

    def acik(self):
        try:
            return self.isci()
        except httpx2.TransportError:
            return False

    def isci(self):
        with httpx2.stream("GET", self.adres, timeout=2) as y:
            return next(olaylar(y))[1]

    def akislar(self):
        "Dört akış açar; dönüş her birinin kapandığı anı dolduran liste ve thread'ler."
        acildi, bitis = threading.Barrier(5), []

        def izle():
            with httpx2.stream("GET", self.adres, timeout=40) as y:
                gelen = olaylar(y)
                next(gelen)
                acildi.wait(10)
                list(gelen)

            bitis.append(monotonic())

        ipler = [threading.Thread(target=izle) for _ in range(4)]
        for ip in ipler:
            ip.start()

        acildi.wait(10)

        return bitis, ipler

    def sina(self, sinyal, sinir):
        bitis, ipler = self.akislar()
        basla        = monotonic()
        self.surec.send_signal(sinyal)
        for ip in ipler:
            ip.join(30)

        self.assertEqual(len(bitis), 4)
        print(f"\n{sinyal.name}: son akış {max(bitis) - basla:.1f} sn'de kapandı", file=sys.stderr)
        self.assertLess(max(bitis) - basla, sinir)

    def test_term(self):
        self.sina(signal.SIGTERM, SINIR)
        self.assertEqual(self.surec.wait(timeout=SINIR), 0)
        self.assertNotIn("exceeded", self.gunluk.read_text())

    def test_hup(self):
        # İşçiler sırayla yenilenir: iki işçinin kapanış sınırı 20 sn, akışlar bunun çok altında kapanır ve yeni işçi akışı sürdürür
        once = {self.isci() for _ in range(20)}
        self.sina(signal.SIGHUP, 2 * SINIR)
        self.assertTrue(bekle(lambda: self.isci() not in once, 20), "akış yeni işçiden gelmiyor")
        self.assertNotIn("exceeded", self.gunluk.read_text())


if __name__ == "__main__":
    unittest.main()
