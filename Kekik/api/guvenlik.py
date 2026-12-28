# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from starlette.datastructures import MutableHeaders

SECURITY_HEADERS = {
    "X-Content-Type-Options"       : "nosniff",
    "X-Frame-Options"              : "SAMEORIGIN",
    "X-XSS-Protection"             : "0",
    "Referrer-Policy"              : "strict-origin-when-cross-origin",
    "Cross-Origin-Opener-Policy"   : "same-origin",
    "Cross-Origin-Resource-Policy" : "cross-origin",
    "Strict-Transport-Security"    : "max-age=31536000; includeSubDomains; preload",
    "Permissions-Policy"           : "camera=(), microphone=(), geolocation=(), payment=(), fullscreen=(self)",
}
SOFTWARE_HEADERS = ("server", "x-powered-by")


class SecurityHeaders:
    """Saf ASGI: BaseHTTPMiddleware'in istek başı görev ve akış maliyeti yok."""

    def __init__(self, app, headers, noindex):
        self.app, self.headers, self.noindex = app, headers, noindex

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        headers = self.headers | ({"X-Robots-Tag" : "noindex, nofollow"} if scope["path"].startswith(self.noindex) else {})

        async def send_headers(message):
            if message["type"] == "http.response.start":
                sent = MutableHeaders(scope=message)
                sent.update(headers)
                for name in SOFTWARE_HEADERS:
                    del sent[name]

            await send(message)

        await self.app(scope, receive, send_headers)


def add_security_headers(app, noindex: tuple[str, ...] = ("/api",), headers: dict[str, str] = SECURITY_HEADERS):
    """Her HTTP yanıtına `headers`ı yazar, sunucu yazılımını söyleyen başlıkları siler; `noindex` önekli yollar arama motoruna kapanır."""
    app.add_middleware(SecurityHeaders, headers=headers, noindex=noindex)
