# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from Kekik.request_limiter import RequestLimiter
from urllib.parse          import urlparse
from typing                import Self
import httpx

# Paylaşımlı istemcinin tarayıcı kimliği; kendi istemcisini kuran kod da bunu kullanır.
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 15_7_3) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Safari/605.1.15"


class GlobalClient:
    """
    Optimize edilmiş httpx.AsyncClient singleton yapısı.
    HTTP/2, connection pooling ve reuse sağlar. İstemcinin tek çerez kavanozu vardır: bir yanıtın çerezi sonraki bütün isteklere
    gider (üst kaynağın oturum çerezi gibi). Kullanıcıya özel çerez taşıyan istek bu istemciyi kullanmaz. Her alt sınıf kendi tek
    nesnesini ve istemcisini tutar.
    """
    _instance : Self              | None = None
    _client   : httpx.AsyncClient | None = None
    _limiter  : RequestLimiter    | None = None

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        cls._instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)

        return cls._instance

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None:
            raise RuntimeError("GlobalClient henüz başlatılmadı! lifespan içinde 'start()' çağrılmalı.")

        return self._client

    @property
    def limiter(self) -> RequestLimiter:
        if self._limiter is None:
            self._limiter = RequestLimiter()

        return self._limiter

    def client_options(self, limits: httpx.Limits) -> dict:
        """Alt sınıfın AsyncClient'a eklediği ya da ezdiği seçenekler (ör. `mounts`); `limits` istemcinin bağlantı sınırıdır."""
        return {}

    async def start(self):
        """İstemciyi açar (uygulamanın lifespan açılışında)."""
        if self._client is not None:
            return

        limits       = httpx.Limits(max_connections=200, max_keepalive_connections=50, keepalive_expiry=30.0)
        self._client = httpx.AsyncClient(**{
            "http2"            : True,
            "headers"          : {"User-Agent" : USER_AGENT},
            "limits"           : limits,
            "timeout"          : httpx.Timeout(connect=5.0, read=20.0, write=10.0, pool=5.0),
            "follow_redirects" : True,
        } | self.client_options(limits))

    async def stop(self):
        """İstemciyi kapatır (lifespan kapanışında); sınırlayıcı da sıfırlanır, yeniden açılışta yeni döngüde kurulur."""
        if self._client:
            await self._client.aclose()
            self._client = None

        self._limiter = None

    async def fetch(self, url: str, method: str = "GET", **kwargs) -> httpx.Response:
        """Paylaşımlı istemciyle istek; önce alan adının, sonra genel sınırın yerini tutar (dolu alanı bekleyen genel yer tutmaz)."""
        async with self.limiter.slot(urlparse(url).netloc), self.limiter.global_semaphore:
            return await self.client.request(method, url, **kwargs)


# Uygulama başına tek istemci: GlobalClient() her çağrıda aynı nesneyi döner (alt sınıf kendi nesnesini tutar).
global_request = GlobalClient()
