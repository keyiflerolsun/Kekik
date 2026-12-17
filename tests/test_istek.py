# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.api.istek: ara katmanın kayıt belgesi, atlanan ve uzun süreli yollar, kimlik adı ve konum ön belleği (ağsız)."""

from fastapi       import FastAPI, Request, Response
from unittest.mock import patch
from Kekik.api     import add_request_logging, wait_spawned_tasks
from Kekik.api     import istek, konum
import asyncio, httpx, unittest

KONUM = {"ulke" : "Turkey", "il" : "Istanbul Province", "ilce" : "Kadikoy", "isp" : "X", "sirket" : "X", "host" : "AS1 Ornek Ag Hizmetleri AS"}


async def sahte_konum(ip: str) -> dict[str, str]:
    return dict(KONUM) if ip == "8.8.8.8" else {"hata" : "Yerel IP"}


def uygulama(**ayar) -> tuple[FastAPI, list[dict]]:
    app, kayitlar = FastAPI(), []

    async def record(belge: dict):
        kayitlar.append(belge)

    @app.post("/b")
    async def b(request: Request):
        request.state.cred_name = "deneme"
        return {}

    @app.get("/uzun/analiz")
    async def uzun():
        await asyncio.sleep(0.2)
        return {}

    for yol in ("/a", "/static/x", "/admin/x", "/logo"):
        app.get(yol)(lambda: {})
    add_request_logging(app, record=record, **ayar)
    return app, kayitlar


async def istekler(app: FastAPI, *yollar, ip="8.8.8.8", **secenek) -> list[int]:
    kodlar = []
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=(ip, 5000)), base_url="http://ornek.com") as client:
        for metod, yol in yollar:
            kodlar.append((await client.request(metod, yol, **secenek)).status_code)
    await wait_spawned_tasks()
    return kodlar


class Istek(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.enterContext(patch.object(istek, "ip_location", sahte_konum))
        self.satirlar = []
        self.enterContext(patch.object(istek.konsol, "log", lambda *a, **k: self.satirlar.append((a, k))))

    async def test_kayit_belgesi(self):
        app, kayitlar = uygulama()
        bas = {"User-Agent" : "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)", "X-API-Key" : "abcdefghijklmnopq"}
        await istekler(app, ("POST", "/b?x=1"), headers=bas)
        belge = kayitlar[0]
        self.assertEqual(belge.pop("timestamp")[:2], "20")
        self.assertEqual(belge, {
            "method"   : "POST", "url" : "http://ornek.com/b", "status_code" : 200, "duration" : belge["duration"], "ip" : "8.8.8.8",
            "konum"    : "Turkey | Istanbul | Kadikoy | Ornek Ag Hizmetleri", "device" : belge["device"], "is_bot" : True,
            "bot_name" : "Googlebot", "params" : {"x" : "1"}, "asn" : "AS1",
        })
        self.assertIn("deneme", self.satirlar[0][0][0])

    async def test_konsol_satirinda_asn(self):
        # Satırın kayıt alanları (konsol.jsonl) belgeyle aynı ASN'yi taşır; konumu çözülmeyen istekte alan yoktur.
        app, _ = uygulama()
        await istekler(app, ("GET", "/a"))
        await istekler(app, ("GET", "/a"), ip="127.0.0.1")
        self.assertEqual(self.satirlar[0][0][0].fields["asn"], "AS1")
        self.assertNotIn("asn", self.satirlar[1][0][0].fields)

    async def test_atlanan_ve_kaydedilmeyen(self):
        app, kayitlar = uygulama(
            skip_paths = ("/logo",), unrecorded=("/admin",), skip=lambda request, response: request.headers.get("X-Isitici") == "1"
        )
        await istekler(app, ("GET", "/static/x"), ("GET", "/logo"), ("GET", "/admin/x"))
        await istekler(app, ("GET", "/a"), headers={"X-Isitici" : "1"})
        self.assertEqual(len(self.satirlar), 1)
        self.assertEqual(kayitlar, [])

    async def test_uzun_yol_ve_zaman_asimi(self):
        app, _ = uygulama(timeout=0.05)
        self.assertEqual(await istekler(app, ("GET", "/uzun/analiz")), [504])
        app, _ = uygulama(timeout=0.05, long_paths=("/uzun",))
        self.assertEqual(await istekler(app, ("GET", "/uzun/analiz")), [200])
        app, _ = uygulama(timeout=None)
        self.assertEqual(await istekler(app, ("GET", "/uzun/analiz")), [200])

    async def test_alanlar_ve_yanitli_atlama(self):
        async def alanlar(request, response):
            await asyncio.sleep(0)
            return {"veri" : {"x" : "***"}, "method" : "HEAD", "account" : "a@b.c", "total" : 7}

        app, kayitlar = uygulama(
            fields = alanlar,
            skip   = lambda request, response: response.status_code == 404,
        )
        await istekler(app, ("POST", "/b?x=1"), ("GET", "/olmayan"))
        self.assertEqual(len(kayitlar), 1)
        self.assertEqual((kayitlar[0]["method"], kayitlar[0]["params"]), ("HEAD", {"x" : "***"}))
        satir = self.satirlar[-1][0][0]
        self.assertIn("a@b.c", satir)
        self.assertIn("7", satir)

    async def test_alan_hatasi_satiri_dusurmez(self):
        async def alanlar(request, response):
            raise RuntimeError("oturum")

        app, kayitlar = uygulama(fields=alanlar)
        await istekler(app, ("GET", "/a"))
        self.assertEqual(len(kayitlar), 1)
        self.assertIn("RuntimeError: oturum", str(self.satirlar))

    async def test_rota_govdeyi_yeniden_okur(self):
        app, _ = uygulama()

        @app.post("/form")
        async def form(request: Request):
            return {"form" : dict(await request.form()), "veri" : request.state.veri}

        @app.post("/json")
        async def json(request: Request):
            return await request.json()

        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("8.8.8.8", 5000)), base_url="http://ornek.com") as client:
            self.assertEqual(
                (await client.post("/form", data={"csrf_token" : "abc", "a" : "1"})).json(),
                {"form" : {"csrf_token" : "abc", "a" : "1"}, "veri" : {"csrf_token" : "abc", "a" : "1"}}
            )
            self.assertEqual((await client.post("/json", json={"a" : 1})).json(), {"a" : 1})
        await wait_spawned_tasks()

    async def test_govde_kosulu(self):
        app, kayitlar = uygulama()
        await istekler(app, ("POST", "/b"), json={"a" : 1})
        await istekler(app, ("POST", "/b"), data={"a" : "1"})
        await istekler(app, ("POST", "/b"), content=b'{"a" : 1}', headers={"Content-Type" : "text/plain"})
        await istekler(app, ("POST", "/b"), content=b'{"a" : "' + b"x" * istek.BODY_LIMIT + b'"}', headers={"Content-Type" : "application/json"})
        await istekler(app, ("POST", "/b"), files={"dosya" : ("a.txt", b"abc")})
        self.assertEqual([k["params"] for k in kayitlar], [{"a" : 1}, {"a" : "1"}, {}, {}, {}])

    async def test_mcp_yalniz_hatada_yazilir(self):
        app, kayitlar = uygulama()
        okunan = []

        @app.post("/mcp/")
        async def mcp(request: Request):
            okunan.append(request.state.veri)
            return Response(status_code=int(request.headers["X-Kod"]))

        await istekler(app, ("POST", "/mcp/"), json={"a" : 1}, headers={"X-Kod" : "200"})
        await istekler(app, ("POST", "/mcp/"), json={"a" : 1}, headers={"X-Kod" : "406"})
        self.assertEqual(okunan, [{}, {}])
        self.assertEqual([k["status_code"] for k in kayitlar], [406])

    async def test_yerel_konum_notu(self):
        app, _ = uygulama()
        await istekler(app, ("GET", "/a"), ip="192.0.2.5")
        self.assertIn("Yerel IP", self.satirlar[-1][0][0])

    async def test_anahtarsiz_uygulama(self):
        app, _ = uygulama(api_keys=False)
        await istekler(app, ("GET", "/a"), headers={"X-API-Key" : "abcdefghijklmnopq"})
        self.assertNotIn("abcdefghijkl", self.satirlar[0][0][0])


class Konum(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        konum._LOCATIONS.clear()

    async def test_yerel_ip_sorulmaz_basari_tutulur(self):
        cagri, yanitlar = [], [{"status" : "fail"}, {"error" : True}, {"bogon" : True}]

        async def fetch(adres, **ayar):
            cagri.append(adres)
            await asyncio.sleep(0.01)
            veri = yanitlar.pop(0) if yanitlar else {
                "country"    : "Turkey",
                "regionName" : "Istanbul",
                "city"       : "Kadikoy",
                "isp"        : "X",
                "org"        : "X",
                "as"         : "AS1"
            }
            return httpx.Response(200, json=veri)

        with patch.object(konum.global_request, "fetch", fetch):
            self.assertEqual(await konum.ip_location("192.0.2.1"), {"hata" : "Yerel IP"})
            self.assertEqual(await konum.ip_location("yok"), {"hata" : "Geçersiz IP"})
            self.assertEqual(cagri, [])
            self.assertEqual(
                await konum.ip_location("8.8.8.8"),
                {"hata" : "Konum bulunamadı (ip-api.com: kayıt yok; ipapi.co: kayıt yok; ipinfo.io: kayıt yok)"}
            )
            # Başarısız sonuç tutulmaz; eş zamanlı iki soru tek dış sorguya iner, başarılı sonuç tutulur.
            ikisi = await asyncio.gather(konum.ip_location("8.8.8.8"), konum.ip_location("8.8.8.8"))
            self.assertEqual(ikisi[0], ikisi[1])
            self.assertEqual(ikisi[0]["ulke"], "Turkey")
            await konum.ip_location("8.8.8.8")
        self.assertEqual(len(cagri), 4)

    def test_asn_uc_saglayici(self):
        # Sağlayıcıların ağ alanı örnekleri: ip-api "as", ipapi.co "asn" (yalnız numara), ipinfo "org".
        for host, beklenen in (
            ("AS15169 Google LLC", "AS15169"),
            ("AS9121", "AS9121"),
            ("AS47524 Turksat Uydu-Net Internet", "AS47524"),
            ("Google LLC", None),
            ("", None),
            ("ASLAN Telekom", None),
        ):
            self.assertEqual(konum.asn_of({**KONUM, "host" : host}), beklenen, host)
        self.assertIsNone(konum.asn_of({"hata" : "Yerel IP"}))

    async def test_saglayici_hatasi_nedenle_yazilir(self):
        async def fetch(adres, **ayar):
            raise httpx.ReadTimeout("zaman")

        with patch.object(konum.global_request, "fetch", fetch):
            self.assertEqual(
                await konum.ip_location("8.8.4.4"),
                {"hata" : "Konum bulunamadı (ip-api.com: ReadTimeout; ipapi.co: ReadTimeout; ipinfo.io: ReadTimeout)"},
            )


if __name__ == "__main__":
    unittest.main()
