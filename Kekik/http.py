# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Uygulama boyunca açık kalan HTTP istemcisi (curl_cffi): tek oturum, eşzamanlılık sınırı, çağıranın adı.
Yanıt ve hata sınıfları curl_cffi'nindir. Ek: `Kekik[http]`."""

from .request_limiter              import RequestLimiter
from curl_cffi                     import CurlECode
from curl_cffi.requests            import AsyncSession, Headers, Response
from curl_cffi.requests.exceptions import ConnectionError
from typing                        import Self
from urllib.parse                  import urlsplit
import asyncio

# Sunucuya hiç ulaşmamış istek. curl_cffi'nin ConnectionError'ı istek gittikten sonra kopan bağlantıyı da kapsar, o yinelenmez
NOT_CONNECTED = (CurlECode.COULDNT_RESOLVE_HOST, CurlECode.COULDNT_CONNECT)


class HttpClient:
    """
    `agent` çağıranın adıdır, User-Agent olarak gider. Aynı anda en çok `global_limit`, alan adı başına `domain_limit` istek açılır;
    `timeout` isteğin bütün süresidir (sn). Çerez istekler arasında taşınmaz.
    """

    def __init__(self, agent: str, *, global_limit: int = 200, domain_limit: int = 50, timeout: float = 30):
        self.agent        = agent
        self.global_limit = global_limit
        self.domain_limit = domain_limit
        self.timeout      = timeout

        self._session : AsyncSession   | None = None
        self._limiter : RequestLimiter | None = None

    async def start(self):
        """Oturumu açar (uygulama açılırken)."""
        if self._session is None:
            self._session = AsyncSession(max_clients=self.global_limit, timeout=self.timeout, discard_cookies=True)
            self._limiter = RequestLimiter(self.global_limit, self.domain_limit)

    async def stop(self):
        """Oturumu kapatır (uygulama kapanırken)."""
        if self._session is not None:
            session, self._session = self._session, None
            await session.close()

    async def __aenter__(self) -> Self:
        await self.start()

        return self

    async def __aexit__(self, *_):
        await self.stop()

    async def get(self, url: str, **options) -> Response:
        return await self.request("GET", url, **options)

    async def post(self, url: str, **options) -> Response:
        return await self.request("POST", url, **options)

    async def request(self, method: str, url: str, *, retry_after: float | None = None, **options) -> Response:
        """`options` curl_cffi'nin istek seçenekleridir. `retry_after` verilirse bağlantı kurulamayınca o kadar saniye beklenip istek
        bir kez daha atılır; hata yanıtı, süre aşımı ve kopan bağlantı yinelenmez. libcurl'ün kendi davranışı ayrıdır: yeniden
        kullandığı bağlantı yanıt vermeden kapanırsa isteği yeni bağlantıda bir kez daha yollar."""
        try:
            return await self._send(method, url, options)
        except ConnectionError as error:
            if retry_after is None or error.code not in NOT_CONNECTED:
                raise

        # Sınırdaki yer bırakılmıştır: bekleyen istek başkasını tutmaz
        await asyncio.sleep(retry_after)

        return await self._send(method, url, options)

    async def _send(self, method: str, url: str, options: dict) -> Response:
        if self._session is None or self._limiter is None:
            raise RuntimeError("HttpClient açık değil: önce start() çağrılır")

        # Taklitte User-Agent tarayıcınınkidir: proje adı Chrome başlıklarıyla çelişirdi
        if not options.get("impersonate"):
            headers = Headers(options.get("headers"))
            headers.setdefault("User-Agent", self.agent)
            options = options | {"headers" : headers}

        async with self._limiter.slot(urlsplit(url).netloc), self._limiter.global_semaphore:
            return await self._session.request(method, url, **options)
