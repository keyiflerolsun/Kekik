# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from starlette.staticfiles import StaticFiles
from starlette.responses   import PlainTextResponse
import re


class BuiltOnlyStaticFiles(StaticFiles):
    """Yalnız derlenmiş (`.min.css`, `.min.js`) ve ikili dosyaları sunar; kaynak `.css`, `.js` ve `.map` 404 döner. `immutable`: adı
    bu desene uyan dosyanın 200 yanıtı bir yıl değişmez önbelleğe alınır (adında içerik özeti taşıyan dosyalar için)."""

    def __init__(self, *args, immutable: str | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.immutable = re.compile(immutable) if immutable else None

    async def get_response(self, path, scope):
        lower = path.lower()
        if lower.endswith((".css", ".js", ".map")) and not lower.endswith((".min.css", ".min.js")):
            return PlainTextResponse("Not Found", status_code=404)

        response = await super().get_response(path, scope)
        if self.immutable and response.status_code == 200 and self.immutable.search(path):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"

        return response
