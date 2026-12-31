# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.api.istek: middleware'in kayıt belgesi, atlanan ve uzun süreli yollar, kimlik adı (ağsız)."""

from fastapi       import FastAPI, Request, Response
from unittest.mock import patch
from Kekik.api     import add_request_logging, wait_spawned_tasks
from Kekik.api     import istek
import asyncio, httpx2, unittest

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
    async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app, client=(ip, 5000)), base_url="http://ornek.com") as client:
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

    async def test_parola_ve_token_yazilmaz(self):
        app, kayitlar = uygulama()
        okunan        = []

        @app.post("/giris")
        async def giris(request: Request):
            okunan.append((request.state.veri, (await request.body()).decode()))
            return {}

        await istekler(app, ("POST", "/giris"), data={"username" : "deneme", "Password" : "Gizli-1", "csrf_token" : "Gizli-2"})
        await istekler(app, ("POST", "/giris"), json=[{"hesap" : {"yeni_parola" : "Gizli-3", "ad" : "x"}}])
        self.assertEqual(kayitlar[0]["params"], {"username" : "deneme", "Password" : "***", "csrf_token" : "***"})
        self.assertEqual(kayitlar[1]["params"], [{"hesap" : {"yeni_parola" : "***", "ad" : "x"}}])
        await istekler(app, ("POST", "/giris?api_key=Gizli-4&apiKey=Gizli-5&key=Gizli-6&initData=Gizli-7&keyword=THYAO&x-api-key-id=Gizli-8"))
        self.assertEqual(
            kayitlar[2]["params"], {"api_key" : "***", "apiKey" : "***", "key" : "***", "initData" : "***", "keyword" : "THYAO", "x-api-key-id" : "***"}
        )
        self.assertNotIn("Gizli", str(self.satirlar))
        self.assertEqual(okunan[0][0]["Password"], "Gizli-1", "rota değeri maskesiz okur")
        self.assertIn("Gizli-1", okunan[0][1])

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

    async def test_hata_govdesi_ve_izi(self):
        # Gövde uçların kendi hatası gibi `hata` alanı taşır, ayrıntı vermez. İstisna middleware'de biter: yeri yalnız günlüktedir ve
        # uygulamanın kendi zaman aşımı istek sınırı diye yazılmaz. Kısa sınır yalnız onu deneyen uçta: yüklü makinede hata da 50 ms'yi aşar.
        app, _     = uygulama()
        sinirli, _ = uygulama(timeout=0.05)

        @app.get("/bozuk")
        async def bozuk():
            raise ValueError("Gizli-2")

        @app.get("/dongu")
        async def dongu():
            raise RuntimeError("Gizli-4")

        @app.get("/dis-servis")
        async def dis_servis():
            raise TimeoutError("Gizli-3")

        for hedef, yol, kod in ((app, "/bozuk", 500), (app, "/dongu", 500), (app, "/dis-servis", 504), (sinirli, "/uzun/analiz", 504)):
            async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=hedef, client=("8.8.8.8", 5000)), base_url="http://ornek.com") as client:
                with self.subTest(yol=yol):
                    yanit = await client.get(yol)
                    self.assertEqual((yanit.status_code, set(yanit.json())), (kod, {"ups", "hata"}))
                    self.assertNotIn("Gizli", yanit.text)

        await wait_spawned_tasks()
        ic, calisma, dis, sinir = [a[1] for a, k in self.satirlar if not k]
        self.assertEqual(
            (ic["hata"], calisma["hata"], dis["hata"], sinir["sınır"]),
            ("ValueError: Gizli-2", "RuntimeError: Gizli-4", "TimeoutError: Gizli-3", "0.05 sn")
        )
        self.assertTrue("in bozuk\n" in ic["iz"] and "in dis_servis\n" in dis["iz"])
        self.assertTrue("sınır" not in dis and "iz" not in sinir)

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

        async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app, client=("8.8.8.8", 5000)), base_url="http://ornek.com") as client:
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


if __name__ == "__main__":
    unittest.main()
