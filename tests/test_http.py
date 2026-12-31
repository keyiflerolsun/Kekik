# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Ortak HTTP istemcisi (`Kekik.http`), gerçek yerel sunucuyla."""

from contextlib import asynccontextmanager
from Kekik.http import ConnectionError, DNSError, HTTPError, HttpClient, InvalidSchema, RequestException, SSLError, Timeout
from pathlib    import Path
from time       import monotonic
import asyncio, socket, struct, unittest


class Sunucu:
    """Gelen istekleri (yol, başlıklar) saklar; yola göre yanıtlar."""

    def __init__(self):
        self.istekler, self.acik, self.tepe = [], 0, 0

    @asynccontextmanager
    async def ac(self, port: int = 0):
        sunucu = await asyncio.start_server(self._baglanti, "127.0.0.1", port, backlog=256)
        try:
            yield f"http://127.0.0.1:{sunucu.sockets[0].getsockname()[1]}"
        finally:
            sunucu.close()
            sunucu.close_clients()

    def sayi(self, yol: str) -> int:
        return sum(y == yol for y, _ in self.istekler)

    async def _baglanti(self, okur, yazar):
        try:
            while bas := await okur.readuntil(b"\r\n\r\n"):
                ilk, *satirlar = bas.decode().split("\r\n")
                basliklar      = {ad.lower() : deger for ad, _, deger in (s.partition(": ") for s in satirlar if s)}
                await okur.readexactly(int(basliklar.get("content-length", 0)))
                yol = ilk.split()[1]
                self.istekler.append((yol, basliklar))

                if yol == "/kopar":
                    return

                if yol == "/yavas":
                    self.acik += 1
                    self.tepe  = max(self.tepe, self.acik)
                    await asyncio.sleep(0.05)
                    self.acik -= 1

                if yol == "/asili":
                    await asyncio.sleep(5)

                if yol in ("/duran", "/damla", "/yarim"):
                    yazar.write(b"HTTP/1.1 200 OK\r\nContent-Length: 8\r\n\r\nx")
                    await yazar.drain()
                    if yol == "/yarim":
                        return

                    for _ in range(7):
                        await asyncio.sleep(0.5 if yol == "/damla" else 2)
                        yazar.write(b"x" if yol == "/damla" else b"")
                        await yazar.drain()

                    continue

                kod = {"/hata" : "500 Hata", "/yonlendir" : "302 Found"}.get(yol, "200 OK")
                ek  = "Set-Cookie: oturum=1; Path=/\r\n" if yol in ("/cerez", "/yonlendir") else ""
                ek += "Location: /son\r\n" if yol == "/yonlendir" else ""
                yazar.write(f"HTTP/1.1 {kod}\r\n{ek}Content-Length: 2\r\n\r\nok".encode())
                await yazar.drain()
        except (asyncio.IncompleteReadError, ConnectionResetError):
            pass
        finally:
            yazar.close()


def bos_port() -> int:
    with socket.socket() as soket:
        soket.bind(("127.0.0.1", 0))

        return soket.getsockname()[1]


class Istemci(unittest.IsolatedAsyncioTestCase):
    async def test_kimlik(self):
        sunucu = Sunucu()
        async with sunucu.ac() as kok, HttpClient("Deneme") as http:
            await http.get(kok)
            await http.get(kok, headers={"user-agent" : "Baska", "X-Ek" : "1"})
            await http.get(kok, impersonate="chrome")

        kimlikler = [basliklar["user-agent"] for _, basliklar in sunucu.istekler]
        self.assertEqual((kimlikler[:2], sunucu.istekler[1][1]["x-ek"]), (["Deneme", "Baska"], "1"))
        self.assertIn("Chrome/", kimlikler[2])
        self.assertNotIn("Deneme", kimlikler[2])

    async def test_cerez_tasinmaz(self):
        sunucu = Sunucu()
        async with sunucu.ac() as kok, HttpClient("Deneme") as http:
            self.assertEqual((await http.get(f"{kok}/cerez")).cookies["oturum"], "1")
            await http.get(f"{kok}/", cookies={"elle" : "1"})
            await http.get(f"{kok}/yonlendir")
            await http.get(f"{kok}/bos")

        cerezler = {yol : basliklar.get("cookie") for yol, basliklar in sunucu.istekler}
        self.assertEqual(cerezler, {"/cerez" : None, "/" : "elle=1", "/yonlendir" : None, "/son" : "oturum=1", "/bos" : None})

    async def test_cerez_acilinca_istemcide_kalir(self):
        sunucu = Sunucu()
        async with sunucu.ac() as kok, HttpClient("Acik", cookies=True) as acik, HttpClient("Bos", cookies=True) as bos, HttpClient("Kapali") as kapali:
            for http in (acik, kapali):
                await http.get(f"{kok}/cerez")

            for http in (acik, bos, kapali):
                await http.get(f"{kok}/son")

        cerezler = {basliklar["user-agent"] : basliklar.get("cookie") for yol, basliklar in sunucu.istekler if yol == "/son"}
        self.assertEqual(cerezler, {"Acik" : "oturum=1", "Bos" : None, "Kapali" : None})

    async def test_yalniz_http_adresi_acilir(self):
        sunucu = Sunucu()
        async with sunucu.ac() as adres, HttpClient("Deneme") as istemci:
            for url in (Path(__file__).as_uri(), " FILE:///etc/hostname", "ftp://127.0.0.1/a", adres.removeprefix("http://"), "/etc/hostname", ""):
                with self.subTest(url), self.assertRaises(InvalidSchema):
                    await istemci.get(url)

            self.assertEqual((await istemci.get(adres.upper() + "/a")).status_code, 200)

        self.assertEqual([yol for yol, _ in sunucu.istekler], ["/a"])

    async def test_baglanamayan_istek_bir_kez_yinelenir(self):
        sunucu, port = Sunucu(), bos_port()
        async with HttpClient("Deneme", global_limit=1) as http:
            istek = asyncio.create_task(http.post(f"http://127.0.0.1:{port}/is", json={}, retry_after=0.5))
            await asyncio.sleep(0.2)
            async with sunucu.ac() as baska:
                # Tek yer var: bekleyen istek onu tutsaydı bu istek 0,5 sn beklerdi
                self.assertEqual((await asyncio.wait_for(http.get(baska), 0.2)).status_code, 200)

            async with sunucu.ac(port):
                self.assertEqual((await istek).status_code, 200)

        self.assertEqual(sunucu.sayi("/is"), 1)

    async def test_yeniden_baslayan_servis(self):
        # Uygulaması henüz açılmamış Docker'ın portu: bağlantıyı kabul eder, yanıtsız kapatır (52) ya da sıfırlar (56)
        for kod, sifirla in ((52, False), (56, True)):
            port, gelen = bos_port(), []

            async def kapat(okur, yazar):
                gelen.append(await okur.readuntil(b"\r\n\r\n"))
                if sifirla:
                    yazar.get_extra_info("socket").setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))

                yazar.close()

            with self.subTest(kod=kod):
                sunucu = Sunucu()
                async with HttpClient("Deneme") as http:
                    vekil = await asyncio.start_server(kapat, "127.0.0.1", port)
                    with self.assertRaises(ConnectionError) as hata:
                        await http.get(f"http://127.0.0.1:{port}/is")

                    istek = asyncio.create_task(http.get(f"http://127.0.0.1:{port}/is", retry_after=0.3))
                    await asyncio.sleep(0.1)
                    vekil.close()
                    async with sunucu.ac(port):
                        self.assertEqual((await istek).status_code, 200)

                self.assertEqual((hata.exception.code, len(gelen), sunucu.sayi("/is")), (kod, 2, 1))

    async def test_yinelenen_ve_yinelenmeyen_hata(self):
        async def tls_degil(_, yazar):
            yazar.write(b"HTTP/1.1 400 Hata\r\n\r\n")
            yazar.close()

        sunucu, tls = Sunucu(), await asyncio.start_server(tls_degil, "127.0.0.1", 0)
        async with tls, sunucu.ac() as kok, HttpClient("Deneme") as http:
            for url, tur, yinelenir in (
                (f"http://127.0.0.1:{bos_port()}", ConnectionError, True),
                ("http://yok.invalid", DNSError, True),
                (f"https://127.0.0.1:{tls.sockets[0].getsockname()[1]}", SSLError, False),
                (f"{kok}/asili", Timeout, False),
            ):
                with self.subTest(url=url):
                    basla = monotonic()
                    with self.assertRaises(tur):
                        await http.get(url, timeout=0.2, retry_after=0.5)

                    self.assertEqual(monotonic() - basla >= 0.5, yinelenir)

            self.assertEqual((await http.post(f"{kok}/hata", json={}, retry_after=0)).status_code, 500)

        self.assertEqual([sunucu.sayi(yol) for yol in ("/hata", "/asili")], [1, 1])

    async def test_acik_baglanti_koparsa(self):
        # `retry_after` olmadan da libcurl, yeniden kullandığı bağlantı yanıtsız kapanınca isteği bir kez daha yollar
        for once, sayi in ((False, 1), (True, 2)):
            sunucu = Sunucu()
            async with sunucu.ac() as kok, HttpClient("Deneme") as http:
                if once:
                    await http.get(kok)

                with self.assertRaises(ConnectionError):
                    await http.post(f"{kok}/kopar", json={})

            with self.subTest(once=once):
                self.assertEqual(sunucu.sayi("/kopar"), sayi)

    async def test_sessizlik_siniri(self):
        sunucu = Sunucu()
        async with sunucu.ac() as kok, HttpClient("Deneme", stall=1) as http, HttpClient("Deneme") as sinirsiz:
            duran, damla, uzun = await asyncio.gather(
                http.get(f"{kok}/duran"), http.get(f"{kok}/damla"), sinirsiz.get(f"{kok}/duran", timeout=9), return_exceptions=True
            )

        self.assertIsInstance(duran, Timeout)
        self.assertEqual(damla.content, b"x" * 8)
        self.assertIsInstance(uzun, Timeout)
        self.assertIn("Operation too slow", str(duran))
        self.assertNotIn("Operation too slow", str(uzun))

    async def test_yarim_govde_kopan_baglantidir(self):
        sunucu = Sunucu()
        async with sunucu.ac() as kok, HttpClient("Deneme") as http:
            with self.assertRaises(ConnectionError) as yarim:
                await http.get(f"{kok}/yarim")

            with self.assertRaises(ConnectionError):
                await http.get(f"{kok}/yarim", retry_after=0)

            with self.assertRaises(HTTPError) as hata:
                (await http.get(f"{kok}/hata")).raise_for_status()

        self.assertEqual((yarim.exception.code, yarim.exception.response.status_code), (18, 200))
        self.assertEqual((hata.exception.code, hata.exception.response.status_code), (0, 500))
        self.assertEqual(sunucu.sayi("/yarim"), 3)

    async def test_http2_kopmasi_kopan_baglantidir(self):
        async def kes(okur, yazar):
            await okur.readuntil(b"SM\r\n\r\n")
            await okur.read(4096)
            # SETTINGS, ardından ilk akış için RST_STREAM (INTERNAL_ERROR)
            yazar.write(bytes.fromhex("000000040000000000" "000004030000000001" "00000002"))
            await yazar.drain()
            await okur.read()
            yazar.close()

        sunucu = await asyncio.start_server(kes, "127.0.0.1", 0)
        async with sunucu, HttpClient("Deneme") as http:
            with self.assertRaises(ConnectionError) as kopma:
                await http.get(f"http://127.0.0.1:{sunucu.sockets[0].getsockname()[1]}", http_version="v2_prior_knowledge")

            sunucu.close_clients()

        self.assertEqual(kopma.exception.code, 92)

    async def test_sinirlar(self):
        for secenek, tepe in (({"domain_limit" : 3}, 3), ({"global_limit" : 2}, 2), ({}, 20)):
            sunucu = Sunucu()
            async with sunucu.ac() as kok, HttpClient("Deneme", **secenek) as http:
                await asyncio.gather(*(http.get(f"{kok}/yavas") for _ in range(20)))

            with self.subTest(secenek=secenek):
                self.assertEqual((sunucu.tepe, sunucu.sayi("/yavas")), (tepe, 20))

    async def test_acilis_ve_kapanis(self):
        sunucu, http = Sunucu(), HttpClient("Deneme", timeout=0.2)
        with self.assertRaisesRegex(RuntimeError, "start"):
            await http.get("http://127.0.0.1")

        async with sunucu.ac() as kok:
            for _ in range(2):
                await http.start()
                await http.start()
                self.assertEqual((await http.get(kok)).text, "ok")
                await http.stop()
                await http.stop()

            with self.assertRaisesRegex(RuntimeError, "start"):
                await http.get(kok)

            async with http:
                with self.assertRaises(RequestException):
                    await http.get(f"{kok}/asili")

    async def test_kapanista_gelen_iptal_yutulmaz(self):
        async def baglamla():
            async with HttpClient("Deneme"):
                pass

        http = HttpClient("Deneme")
        await http.start()
        for ad, kapanis in (("stop", http.stop), ("async with", baglamla)):
            with self.subTest(ad):
                gorev = asyncio.create_task(kapanis())
                # Bir döngü turu sonra görev oturumun kapanmasını bekliyordur
                await asyncio.sleep(0)
                gorev.cancel()
                await asyncio.wait([gorev])
                self.assertTrue(gorev.cancelled())
                self.assertIsNone(http._session)

    async def test_iptal_edilen_gorev_kapanisi_bitirir(self):
        async def calis():
            async with HttpClient("Deneme") as http:
                try:
                    await asyncio.sleep(60)
                finally:
                    await http.stop()
                    kapandi.append(http._session is None)

        kapandi = []
        gorev   = asyncio.create_task(calis())
        await asyncio.sleep(0)
        gorev.cancel()
        await asyncio.wait([gorev])
        self.assertEqual((gorev.cancelled(), kapandi), (True, [True]))


if __name__ == "__main__":
    unittest.main()
