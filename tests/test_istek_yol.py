# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.api.istek: günlüğe yazılan yol (`path`) satırda, kayıtta ve olaylarda; atlama ve sağlık denetimi isteğin kendi yoluyla (ağsız)."""

from fastapi       import FastAPI, Request, Response
from unittest.mock import patch
from Kekik.api     import add_request_logging, wait_spawned_tasks
from Kekik.api     import istek
import asyncio, httpx2, unittest


def rota_yolu(request: Request) -> str:
    rota = request.scope.get("route")
    return rota.path if rota else "/eslesmeyen"


class IstekYolu(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.satirlar, self.kayitlar, self.basladi = [], [], asyncio.Event()
        self.enterContext(patch.object(istek.konsol, "log", lambda *a, **k: self.satirlar.append((a, k))))

    def uygulama(self, **ayar) -> FastAPI:
        app = FastAPI()

        async def record(belge: dict):
            self.kayitlar.append(belge)

        @app.get("/belge/{no}")
        async def belge(no: str):
            return {}

        @app.get("/bekle/{no}")
        async def bekle(no: str):
            self.basladi.set()
            await asyncio.sleep(30)

        @app.get("/gec/{no}")
        async def gec(no: str):
            await asyncio.sleep(0.2)

        @app.get("/bozuk/{no}")
        async def bozuk(no: str):
            raise ValueError("bozuk")

        @app.get("/yanitsiz/{no}")
        async def yanitsiz(no: str):
            raise RuntimeError("No response returned.")

        @app.get(istek.HEALTH_PATH)
        async def saglik():
            return {}

        @app.post("/mcp/{no}")
        async def mcp(no: str):
            return Response(status_code=406)

        add_request_logging(app, record=record, location=False, **ayar)

        return app

    async def iste(self, app: FastAPI, yol: str, metod="GET", adres="http://ornek.com", **secenek) -> int:
        async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app, client=("127.0.0.1", 5000)), base_url=adres) as client:
            kod = (await client.request(metod, yol, **secenek)).status_code

        await wait_spawned_tasks()

        return kod

    def adresler(self) -> list[str]:
        "Yazılan istek satırlarının metni (olaylar hariç)."
        return [str(a[0]) for a, k in self.satirlar if k.get("prepared")]

    def olaylar(self) -> list[tuple[str, str]]:
        return [(a[0], a[1]["yol"]) for a, k in self.satirlar if not k]

    async def test_satir_ve_kayit(self):
        for ayar, yol in (({}, "/belge/42"), ({"path" : rota_yolu}, "/belge/{no}")):
            with self.subTest(yol=yol):
                self.satirlar.clear()
                self.kayitlar.clear()
                await self.iste(self.uygulama(**ayar), "/belge/42?x=1", headers={"X-Forwarded-Proto" : "https"})
                self.assertEqual([k["url"] for k in self.kayitlar], [f"http://ornek.com{yol}"])
                self.assertEqual(len(self.adresler()), 1)
                self.assertIn(f"]{yol}[", self.adresler()[0])

        self.assertNotIn("42", self.adresler()[0])

    async def test_iletilen_sema_yalniz_bastadir(self):
        await self.iste(self.uygulama(), "/belge/http-rehberi?adres=http://ornek.com", headers={"X-Forwarded-Proto" : "https"})
        self.assertIn("]/belge/http-rehberi[", self.adresler()[0])

    async def test_eslesmeyen_istek(self):
        self.assertEqual(await self.iste(self.uygulama(path=rota_yolu), "/olmayan/42"), 404)
        self.assertEqual(self.kayitlar[0]["url"], "http://ornek.com/eslesmeyen")

    async def test_hata_olaylari(self):
        for ayar, son in (({}, "42"), ({"path" : rota_yolu}, "{no}")):
            with self.subTest(son=son):
                self.satirlar.clear()
                app = self.uygulama(**ayar)
                self.assertEqual(await self.iste(app, "/bozuk/42"), 500)
                self.assertEqual(await self.iste(app, "/yanitsiz/42"), 204)
                self.assertEqual(await self.iste(self.uygulama(timeout=0.05, **ayar), "/gec/42"), 504)
                self.assertEqual(
                    self.olaylar(), [("Beklenmeyen hata", f"/bozuk/{son}"), ("Yanıt yok", f"/yanitsiz/{son}"), ("İstek zaman aşımı", f"/gec/{son}")]
                )

    async def test_istemci_kopmasi(self):
        for ayar, son in (({}, "42"), ({"path" : rota_yolu}, "{no}")):
            with self.subTest(son=son):
                self.satirlar.clear()
                self.basladi.clear()
                gorev = asyncio.create_task(self.iste(self.uygulama(**ayar), "/bekle/42"))
                await self.basladi.wait()
                gorev.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await gorev

                self.assertEqual(self.olaylar(), [("İstemci bağlantıyı kapattı", f"/bekle/{son}")])

    async def test_ayarlar_istegin_kendi_yoluyla(self):
        # Yazılan yol atlanan yola benzese de satır yazılır, atlanan isteğin yolu değişse de yazılmaz.
        await self.iste(self.uygulama(path=lambda request: "/static/x"), "/belge/42")
        self.assertEqual((len(self.adresler()), len(self.kayitlar)), (1, 1))
        await self.iste(self.uygulama(path=rota_yolu, skip_paths=("/belge/42",)), "/belge/42")
        await self.iste(self.uygulama(path=lambda request: "/baska"), istek.HEALTH_PATH, adres="http://127.0.0.1:8000")
        self.assertEqual((len(self.adresler()), len(self.kayitlar)), (1, 1))
        await self.iste(self.uygulama(path=rota_yolu, unrecorded=("/belge/42",)), "/belge/42")
        self.assertEqual((len(self.adresler()), len(self.kayitlar)), (2, 1))

    async def test_mcp_ic_istegi(self):
        for ayar, son in (({}, "42"), ({"path" : rota_yolu}, "{no}")):
            with self.subTest(son=son):
                self.satirlar.clear()
                await self.iste(self.uygulama(**ayar), "/belge/42", adres="http://fastapi")
                await self.iste(self.uygulama(**ayar), "/mcp/42", metod="POST")
                self.assertIn("]MCP[", self.adresler()[0])
                self.assertIn(f"]/belge/{son}[", self.adresler()[0])
                self.assertIn(f"]/mcp/{son}[", self.adresler()[1])


if __name__ == "__main__":
    unittest.main()
