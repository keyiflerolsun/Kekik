# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.mcp testleri: araç adı, hata sonucunun alanları ve /mcp adresinin HTTP davranışı. Uygulama uydurmadır."""

from fastapi            import FastAPI, APIRouter, Header, HTTPException, Query, Request
from fastapi.responses  import JSONResponse
from fastapi.testclient import TestClient
from fastmcp            import Client
from mcp                import MCPError
from Kekik.mcp          import setup_mcp, operation_id, REQUIRED
from typing             import Annotated
import asyncio, unittest


def build(**mount):
    app = FastAPI(generate_unique_id_function=operation_id)
    api = APIRouter(prefix="/api/v1")

    @api.get("/urun/{kod}")
    async def urun(kod: str, adet: int = 1):
        if kod == "yok":
            raise HTTPException(404, "Ürün bulunamadı.")
        if kod == "yogun":
            return JSONResponse({"message" : "Çok sık istek.", "code" : "RATE_LIMIT"}, status_code=429, headers={"Retry-After" : "7"})
        if kod == "yasak":
            raise HTTPException(403, "Yetki yok.")
        if kod == "bakim":
            raise HTTPException(503, "Bakımda.")
        if kod == "patla":
            raise RuntimeError("iç ayrıntı 192.0.2.1")
        return {"kod" : kod, "adet" : adet}

    @api.get("/baslik")
    async def baslik(request: Request):
        return {name : request.headers.get(name) for name in ("user-agent", "x-api-key", "x-forwarded-for", "cookie", "authorization")}

    # Proxy zincirine güvenen uç: X-Forwarded-For'u yalnız güvenilen proxy'den (yerel adres) gelince okur.
    @api.get("/adres")
    async def adres(request: Request):
        peer = request.client.host
        return {"ip" : request.headers.get("x-forwarded-for", peer) if peer == "127.0.0.1" else peer}

    @api.get("/fiyat")
    async def fiyat(
        gun: Annotated[str, Query(description="Gün, YYYY-AA-GG", json_schema_extra=REQUIRED)] = None,
        dil: str = "tr",
        anahtar: str | None = Header(None, alias="X-API-Key")
    ):
        if not gun:
            return JSONResponse({"success" : False, "usage" : "/api/v1/fiyat?gun=2026-01-13"}, status_code=410)
        return {"gun" : gun, "anahtar" : anahtar}

    @api.get("/ret/{alan}/{durum}")
    async def ret(alan: str, durum: int):
        return JSONResponse({"success" : False, alan : "açıklama"}, status_code=durum)

    @api.get("/gizli")
    async def gizli():
        return {}

    @app.get("/sayfa")
    async def sayfa():
        return {}

    # Uygulamanın genel yolu `/mcp`'yi yakalamamalı.
    @app.get("/{dil}")
    async def dil(dil: str):
        return {"dil" : dil}

    app.include_router(api, tags=["api_v1"])
    return app, setup_mcp(app, name="Deneme", version="2026-12-07", instructions="Deneme sunucusu.", exclude=("gizli_get",), **mount)


def call(server, name, arguments):
    async def run():
        async with Client(server) as client:
            return await client.call_tool(name, arguments, raise_on_error=False)
    return asyncio.run(run())


class Mcp(unittest.TestCase):
    def test_araclar(self):
        _, server = build()
        async def names():
            async with Client(server) as client:
                return sorted(tool.name for tool in await client.list_tools())
        self.assertEqual(asyncio.run(names()), ["adres_get", "baslik_get", "fiyat_get", "ret_alan_durum_get", "urun_kod_get"])

    def test_basari(self):
        _, server = build()
        result = call(server, "urun_kod_get", {"kod" : "elma", "adet" : 3})
        self.assertFalse(result.is_error)
        self.assertEqual(result.structured_content, {"kod" : "elma", "adet" : 3})

    def test_hatalar(self):
        _, server = build()
        cases = {
            "yok"   : {"code" : "NOT_FOUND", "http_status" : 404, "message" : "Ürün bulunamadı.", "retryable" : False},
            "yogun" : {"code" : "RATE_LIMIT", "http_status" : 429, "message" : "Çok sık istek.", "retryable" : True, "retry_after" : "7"},
        }
        for kod, expected in cases.items():
            result = call(server, "urun_kod_get", {"kod" : kod})
            self.assertTrue(result.is_error)
            self.assertEqual(result.structured_content, expected)

    def test_hata_iletisi(self):
        # Uygulamanın yazdığı ileti hangi alandaysa gelir; 5xx'te `error` ve `usage` geçmez, durumun adı kalır.
        _, server = build()
        for alan, durum, ileti in (
            ("message", 404, "açıklama"),
            ("detail", 404, "açıklama"),
            ("hata", 410, "açıklama"),
            ("error", 400, "açıklama"),
            ("usage", 410, "açıklama"),
            ("hata", 503, "açıklama"),
            ("error", 500, "Internal Server Error"),
            ("usage", 500, "Internal Server Error"),
            ("baska", 410, "Gone")
        ):
            result = call(server, "ret_alan_durum_get", {"alan" : alan, "durum" : durum})
            self.assertEqual((result.structured_content["http_status"], result.structured_content["message"]), (durum, ileti), (alan, durum))

    def test_arac_semasi(self):
        # Zorunlu alan araçta zorunlu, uçta değil; başlık parametresi araçta yok ama değeri bağlantının başlığından uca varır.
        app, server = build()
        async def schema():
            async with Client(server) as client:
                return next(tool.input_schema for tool in await client.list_tools() if tool.name == "fiyat_get")
        sema = asyncio.run(schema())
        self.assertEqual((sorted(sema["properties"]), sema["required"]), (["dil", "gun"], ["gun"]))
        self.assertIn("YYYY-AA-GG", str(sema["properties"]["gun"]))
        self.assertNotIn("x-required", str(sema))
        self.assertIn("x-required", str(app.openapi()["paths"]["/api/v1/fiyat"]))

        headers = {"accept" : "application/json, text/event-stream", "content-type" : "application/json", "x-api-key" : "anahtar"}
        body    = {"jsonrpc" : "2.0", "id" : 1, "method" : "tools/call", "params" : {"name" : "fiyat_get", "arguments" : {"gun" : "2026-01-13"}}}
        with TestClient(app) as client:
            self.assertEqual((client.get("/api/v1/fiyat").status_code, client.get("/api/v1/fiyat").json()["usage"]), (410, "/api/v1/fiyat?gun=2026-01-13"))
            self.assertEqual(
                client.post("/mcp", json=body, headers=headers).json()["result"]["structuredContent"],
                {"gun" : "2026-01-13", "anahtar" : "anahtar"}
            )

    def test_ret_hata_gunlugune_dusmez(self):
        # Beklenen ret (yetki, kota, bulunamadı) INFO; 5xx ve beklenmeyen istisna ERROR kalır.
        _, server = build()
        levels = {"yasak" : (403, "INFO"), "yogun" : (429, "INFO"), "yok" : (404, "INFO"), "bakim" : (503, "ERROR"), "patla" : (500, "ERROR")}
        for kod, (status, level) in levels.items():
            with self.subTest(kod), self.assertLogs("fastmcp.server.server", "INFO") as logs:
                result = call(server, "urun_kod_get", {"kod" : kod})
            self.assertEqual((result.structured_content["http_status"], [row.levelname for row in logs.records]), (status, [level]))

    def test_bilinmeyen_arac(self):
        _, server = build()
        result = call(server, "olmayan", {})
        self.assertEqual((result.structured_content["code"], result.structured_content["http_status"]), ("NOT_FOUND", 404))

    def test_dinleme_kapali(self):
        # Dinleme akışı açılmaz ve bağlantıyı bozmaz: aynı istemcinin liste ve araç çağrısı sürer.
        _, server = build()
        async def run():
            async with Client(server, mode="2026-07-28") as client:
                with self.assertRaisesRegex(MCPError, "Method not found"):
                    async with client.listen(tools_list_changed=True):
                        pass
                return len(await client.list_tools()), (await client.call_tool("urun_kod_get", {"kod" : "elma"})).structured_content["kod"]
        self.assertEqual(asyncio.run(run()), (5, "elma"))

    def test_beklenmeyen_hata_metni_sizmaz(self):
        _, server = build()
        result = call(server, "urun_kod_get", {"kod" : "patla"})
        self.assertEqual(result.structured_content["code"], "INTERNAL")
        self.assertNotIn("192.0.2.1", str(result.content))

    def test_dogrulama(self):
        _, server = build()
        result = call(server, "urun_kod_get", {"kod" : "elma", "adet" : "çok"})
        self.assertTrue(result.is_error)
        self.assertEqual((result.structured_content["code"], result.structured_content["http_status"]), ("INVALID_ARGUMENT", 422))

    def test_http(self):
        app, _ = build()
        with TestClient(app) as client:
            self.assertEqual(client.get("/mcp").status_code, 405)
            # HEAD de reddedilir: çatının 405'ine (Allow: GET, POST, DELETE) düşmez.
            head = client.head("/mcp")
            self.assertEqual((head.status_code, head.headers["allow"]), (405, "POST"))
            names = {route.path : route.name for route in app.router.routes if getattr(route, "name", "").startswith("mcp:")}
            self.assertEqual((names["/mcp"], names["/mcp/"]), ("mcp:/mcp", "mcp:/mcp/"))
            self.assertNotIn("/{dil}", names)
            self.assertEqual(client.delete("/mcp").json(), {"detail" : "Bu adres yalnız POST isteğiyle kullanılır."})
            big = client.post("/mcp", content=b"{}", headers={"content-length" : str(5 * 1024 * 1024)})
            self.assertEqual((big.status_code, big.json()["detail"]), (413, "İstek gövdesi çok büyük."))
            headers = {"accept" : "application/json, text/event-stream", "content-type" : "application/json"}
            init    = {
                "jsonrpc" : "2.0",
                "id"      : 1,
                "method"  : "initialize",
                "params"  : {"protocolVersion" : "2025-06-18", "capabilities" : {}, "clientInfo" : {"name" : "t", "version" : "1"}}
            }
            for path in ("/mcp", "/mcp/"):
                response = client.post(path, json=init, headers=headers, follow_redirects=False)
                self.assertEqual(response.status_code, 200, path)
                self.assertEqual(response.json()["result"]["serverInfo"]["version"], "2026-12-07")


    def test_istemci_basliklari(self):
        # Araç çağrısının iç isteğine istemci başlıkları geçer; authorization ve cookie geçmez.
        app, _ = build()
        headers = {
            "accept"          : "application/json, text/event-stream",
            "content-type"    : "application/json",
            "user-agent"      : "istemci/1",
            "x-api-key"       : "anahtar",
            "x-forwarded-for" : "203.0.113.9",
            "cookie"          : "oturum=1",
            "authorization"   : "Bearer gizli"
        }
        body    = {"jsonrpc" : "2.0", "id" : 1, "method" : "tools/call", "params" : {"name" : "baslik_get", "arguments" : {}}}
        with TestClient(app) as client:
            result = client.post("/mcp", json=body, headers=headers).json()["result"]["structuredContent"]
        self.assertEqual(
            result,
            {"user-agent" : "istemci/1", "x-api-key" : "anahtar", "x-forwarded-for" : "203.0.113.9", "cookie" : None, "authorization" : None}
        )

    def test_istemci_adresi(self):
        # İç istek dış isteğin istemci adresiyle gelir: sahte X-Forwarded-For araç yoluyla da güvenilen proxy başlığına dönüşmez.
        app, _ = build()
        headers = {"accept" : "application/json, text/event-stream", "content-type" : "application/json", "x-forwarded-for" : "203.0.113.9"}
        body    = {"jsonrpc" : "2.0", "id" : 1, "method" : "tools/call", "params" : {"name" : "adres_get", "arguments" : {}}}
        with TestClient(app, client=("198.51.100.7", 50000)) as client:
            direct = client.get("/api/v1/adres", headers=headers).json()
            tool   = client.post("/mcp", json=body, headers=headers).json()["result"]["structuredContent"]
        self.assertEqual((direct, tool), ({"ip" : "198.51.100.7"}, {"ip" : "198.51.100.7"}))

    def test_parcali_govde(self):
        # Uzunluk bildirmeyen gövde de sınırla sayılır.
        app, _ = build(body_limit=10)
        with TestClient(app) as client:
            response = client.post("/mcp", content=iter([b"x" * 6, b"x" * 6]), headers={"content-type" : "application/json"})
        self.assertEqual(response.status_code, 413)

    def test_baglama_secenekleri(self):
        # refuse uygulamanın hata biçimini verir; slash=False `/mcp/` eklemez: uygulamanın kendi eğik çizgi yönlendirmesi kalır.
        def refuse(request, status, message):
            return JSONResponse({"detail" : message, "code" : status}, status_code=status)

        app, _ = build(refuse=refuse, body_limit=10, slash=False)
        with TestClient(app) as client:
            self.assertEqual(client.get("/mcp").json(), {"detail" : "Bu adres yalnız POST isteğiyle kullanılır.", "code" : 405})
            self.assertEqual(client.get("/mcp").headers["allow"], "POST")
            self.assertEqual(client.post("/mcp", content=b"x" * 11).json()["code"], 413)
            # Sınır özniteliği yalnız /mcp ucunda; sayı olmayan content-length 500 değil, ön denetim atlanır.
            limits = {route.path : getattr(route.endpoint, "body_limit", None) for route in app.router.routes if "mcp" in getattr(route, "path", "")}
            self.assertEqual(limits, {"/mcp" : 10})
            self.assertNotEqual(client.post("/mcp", content=b"{}", headers={"content-length" : "abc"}).status_code, 500)
            self.assertEqual(client.post("/mcp/", json={}, follow_redirects=False).status_code, 307)

if __name__ == "__main__":
    unittest.main()
