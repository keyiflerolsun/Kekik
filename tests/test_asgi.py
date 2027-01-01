# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Uygulamayı ağa çıkmadan çağıran istemci (`Kekik.asgi`), gerçek ASGI uygulamasıyla."""

from fastapi       import FastAPI, Request
from Kekik.asgi    import app_client
from unittest      import IsolatedAsyncioTestCase, main
from unittest.mock import patch
import importlib, sys

app = FastAPI()


@app.get("/kim")
async def kim(request: Request):
    return {"ip" : request.client.host, "adres" : str(request.url), "kok" : request.scope["root_path"], "ad" : request.headers.get("x-ad")}


@app.get("/hata")
async def hata():
    raise LookupError("bozuk")


class AppClient(IsolatedAsyncioTestCase):
    async def test_varsayilan(self):
        async with app_client(app) as client:
            self.assertEqual((await client.get("/kim")).json(), {"ip" : "127.0.0.1", "adres" : "http://test/kim", "kok" : "", "ad" : None})

    async def test_secenekler(self):
        async with app_client(app, "8.8.8.8", "https://ornek.com", root_path="/alt", headers={"x-ad" : "a"}) as client:
            yanit = (await client.get("/kim")).json()

        self.assertEqual((yanit["ip"], yanit["kok"], yanit["ad"]), ("8.8.8.8", "/alt", "a"))
        self.assertTrue(yanit["adres"].startswith("https://ornek.com/"))

    async def test_uygulama_hatasi(self):
        "Hata varsayılan olarak çağırana çıkar; istenirse 500 yanıtı olur."
        async with app_client(app) as client:
            with self.assertRaisesRegex(LookupError, "bozuk"):
                await client.get("/hata")

        async with app_client(app, raise_app_exceptions=False) as client:
            self.assertEqual((await client.get("/hata")).status_code, 500)

    def test_ek_kurulu_degilse_adini_soyler(self):
        with patch.dict("sys.modules", {"httpx2" : None}), self.assertRaisesRegex(ModuleNotFoundError, r"Kekik\[asgi\]"):
            del sys.modules["Kekik.asgi"]
            importlib.import_module("Kekik.asgi")


if __name__ == "__main__":
    main()
