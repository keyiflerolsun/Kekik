# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Async olmayan kodun istemcisi (`SyncHttpClient`), gerçek yerel sunucuyla: çok thread, kapanış, yanlış yerden çağrı."""

from concurrent.futures import ThreadPoolExecutor
from http.server        import BaseHTTPRequestHandler, ThreadingHTTPServer
from Kekik.http         import ConnectionError, InvalidSchema, SyncHttpClient, Timeout
from threading          import Event, Thread
from time               import monotonic
import threading, unittest


class SyncTesti(unittest.TestCase):
    def setUp(self):
        self.geldi, self.birak = Event(), Event()
        sinama                 = self

        class Ucu(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def do_GET(self):
                if self.path == "/asili":
                    sinama.geldi.set()
                    sinama.birak.wait(10)

                govde = f"{self.path} {self.headers['User-Agent']}".encode()
                self.send_response(404 if self.path == "/yok" else 200)
                self.send_header("Content-Length", str(len(govde)))
                self.end_headers()
                self.wfile.write(govde)

            def log_message(self, *_):
                pass

        sunucu = ThreadingHTTPServer(("127.0.0.1", 0), Ucu)
        Thread(target=sunucu.serve_forever, daemon=True).start()
        self.addCleanup(sunucu.server_close)
        self.addCleanup(sunucu.shutdown)
        self.addCleanup(self.birak.set)
        self.adres = f"http://127.0.0.1:{sunucu.server_port}"

    def test_istek_ve_hata(self):
        with SyncHttpClient("Deneme") as http:
            self.assertEqual(http.get(f"{self.adres}/a").text, "/a Deneme")
            self.assertEqual(http.get(f"{self.adres}/yok").status_code, 404)
            with self.assertRaises(InvalidSchema):
                http.get("file:///etc/hostname")

            with self.assertRaises(Timeout):
                http.get(f"{self.adres}/asili", timeout=0.3)

            with self.assertRaisesRegex(ValueError, "akış"):
                http.get(self.adres, stream=True)

    def test_cok_thread(self):
        "Her thread kendi yanıtını alır; istemci tek thread ekler ve kapanınca onu bırakmaz."
        with SyncHttpClient("Deneme") as http, ThreadPoolExecutor(16) as havuz:
            yanitlar = list(havuz.map(lambda i: http.get(f"{self.adres}/{i}").text, range(200)))
            self.assertEqual(sum(t.name == "Kekik.http" for t in threading.enumerate()), 1)

        self.assertEqual(yanitlar, [f"/{i} Deneme" for i in range(200)])
        self.assertFalse([t for t in threading.enumerate() if t.name == "Kekik.http"])

    def test_acilmamis_ve_kapanmis_istemci(self):
        http = SyncHttpClient("Deneme")
        http.stop()
        for _ in range(2):
            with self.assertRaisesRegex(RuntimeError, "açık değil"):
                http.get(self.adres)

            http.start()
            http.start()
            self.assertEqual(http.get(f"{self.adres}/a").status_code, 200)
            http.stop()
            http.stop()

    def test_suren_istek_kapanisi_tutmaz(self):
        http = SyncHttpClient("Deneme")
        http.start()
        with ThreadPoolExecutor(1) as havuz:
            istek = havuz.submit(http.get, f"{self.adres}/asili")
            self.assertTrue(self.geldi.wait(5))
            basla = monotonic()
            http.stop()
            with self.assertRaisesRegex(ConnectionError, "kapandı"):
                istek.result(5)

            self.assertLess(monotonic() - basla, 2)

    def test_kapanisla_yarisan_istek_asili_kalmaz(self):
        "Kapanış anında gelen istek ya yanıt alır ya hata; hiçbiri beklemede kalmaz."
        for _ in range(20):
            http = SyncHttpClient("Deneme")
            http.start()
            with ThreadPoolExecutor(8) as havuz:
                istekler = [havuz.submit(http.get, f"{self.adres}/a") for _ in range(16)]
                http.stop()
                for istek in istekler:
                    if hata := istek.exception(5):
                        self.assertIsInstance(hata, (RuntimeError, ConnectionError))

    def test_kendi_dongusunden_cagri(self):
        "Döngünün thread'inde beklemek kendini kilitlerdi."
        with SyncHttpClient("Deneme") as http:
            sonuc, bitti = [], Event()

            def dongude():
                for cagri in (lambda: http.get(self.adres), http.stop):
                    try:
                        cagri()
                    except RuntimeError as hata:
                        sonuc.append(str(hata))

                bitti.set()

            http._loop.call_soon_threadsafe(dongude)
            self.assertTrue(bitti.wait(5))
            self.assertEqual(len(sonuc), 2)
            self.assertIn("kendi döngüsünün", sonuc[0])
            self.assertEqual(http.get(f"{self.adres}/a").status_code, 200)


if __name__ == "__main__":
    unittest.main()
