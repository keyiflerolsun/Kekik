# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.api.add_security_headers ve log_worker_ready."""

from fastapi           import FastAPI
from fastapi.responses import RedirectResponse, StreamingResponse
from Kekik.api         import SECURITY_HEADERS, add_security_headers, log_worker_ready
from Kekik.konsol      import konsol
from time              import monotonic
from unittest          import IsolatedAsyncioTestCase, main
import httpx2


def client(**options):
    app = FastAPI()
    add_security_headers(app, **options)

    @app.get("/")
    async def home():
        return {}

    @app.get("/yazilim")
    async def software():
        return StreamingResponse(iter(["a", "b"]), headers={"Server" : "x", "X-Powered-By" : "y", "X-Frame-Options" : "DENY"})

    @app.get("/api/git")
    async def go():
        return RedirectResponse("/")

    return httpx2.AsyncClient(transport=httpx2.ASGITransport(app), base_url="http://test")


class GuvenlikTesti(IsolatedAsyncioTestCase):
    async def test_her_yanit(self):
        async with client() as http:
            for path, code, closed in (("/", 200, False), ("/yok", 404, False), ("/yazilim", 200, False), ("/api/git", 307, True)):
                answer = await http.get(path)
                self.assertEqual(answer.status_code, code)
                self.assertEqual({name : answer.headers.get(name) for name in SECURITY_HEADERS}, SECURITY_HEADERS)
                self.assertEqual(answer.headers.get("x-robots-tag"), "noindex, nofollow" if closed else None)
                self.assertFalse({"server", "x-powered-by"} & set(answer.headers))

    async def test_parametreler(self):
        async with client(noindex=("/",), headers={}) as http:
            answer = await http.get("/")
            self.assertEqual(answer.headers["x-robots-tag"], "noindex, nofollow")
            self.assertNotIn("strict-transport-security", answer.headers)

    def test_acilis_satiri(self):
        with konsol.capture() as screen:
            log_worker_ready(monotonic() - 2, monotonic() - 1)

        for text in ("İşçi açıldı", "1.00 sn"):
            self.assertIn(text, screen.get())


if __name__ == "__main__":
    main()
