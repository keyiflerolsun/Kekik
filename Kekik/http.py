# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Uygulama boyunca açık kalan HTTP istemcisi (curl_cffi): tek oturum, eşzamanlılık sınırı, çağıranın adı.
Yanıt, başlık, çerez ve hata sınıfları curl_cffi'nindir; proje onları da buradan alır (`__all__`), istemci değişirse değişiklik burada kalır.
Kendi oturumunu açan kod (`AsyncSession`) curl_cffi'yi doğrudan kullanır. Ek: `Kekik[http]`."""

from .public_proxy                 import start_public_proxy
from .request_limiter              import RequestLimiter
from curl_cffi                     import CurlError, CurlOpt
from curl_cffi.requests            import AsyncSession, Cookies, Headers, Response
from curl_cffi.requests.exceptions import ConnectionError, ConnectTimeout, DNSError, HTTPError, InvalidSchema, InvalidURL, ProxyError, RequestException, SSLError, Timeout
from typing                        import Self
from urllib.parse                  import SplitResult, urlsplit
import asyncio, re

# Tarayıcı kimliği isteyen sitede istemcinin adı yerine: HttpClient(USER_AGENT)
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 15_7_3) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Safari/605.1.15"

__all__ = (
    "HttpClient", "USER_AGENT", "Response", "Headers", "Cookies", "RequestException", "HTTPError", "ConnectionError", "ConnectTimeout", "Timeout",
    "DNSError", "SSLError", "ProxyError", "InvalidSchema", "InvalidURL"
)


# Sunucu adında bulunamayan karakterler
_BAD_HOST = re.compile(r"[\x00-\x20\x7f%<>\\^`{|}\"]")


def _parsed(url: str) -> SplitResult:
    """Ayrıştırılan adres; bozuk köşeli ayraç ve geçersiz port da `InvalidURL` olur."""
    try:
        target = urlsplit(url)
        # Port ancak okununca denetlenir
        _      = target.port
    except ValueError as error:
        raise InvalidURL("Adres geçersiz") from error

    return target


class HttpClient:
    """
    `agent` çağıranın adıdır, User-Agent olarak gider. Aynı anda en çok `global_limit`, alan adı başına `domain_limit` istek açılır;
    `timeout` isteğin bütün süresidir (sn). `stall` sessizlik sınırıdır (tam sn): o kadar süre veri gelmezse istek `Timeout` olur, damlayan
    büyük dosya kesilmez. Yanıt başlamadan geçen bekleme de sayılabilir; geç yanıtlayan uca verilmez.
    Çerez istekler arasında taşınmaz; `cookies=True` ile saklanır, kavanoz istemcinindir ve onunla kapanır.
    `public_only` adresi dışarıdan gelen istek içindir: yalnız herkese açık adrese bağlanır, yönlendirmede de; ötekiler `InvalidURL` olur.
    """

    def __init__(
        self,
        agent        : str,
        *,
        global_limit : int        = 200,
        domain_limit : int        = 50,
        timeout      : float      = 30,
        stall        : int | None = None,
        cookies      : bool       = False,
        public_only  : bool       = False
    ):
        self.agent        = agent
        self.global_limit = global_limit
        self.domain_limit = domain_limit
        self.timeout      = timeout
        self.stall        = stall
        self.cookies      = cookies
        self.public_only  = public_only

        self._session : AsyncSession   | None = None
        self._limiter : RequestLimiter | None = None
        self._gate    : asyncio.Server | None = None

    async def start(self):
        """Oturumu açar (uygulama açılırken)."""
        if self._session is None:
            quiet = {CurlOpt.LOW_SPEED_LIMIT : 1, CurlOpt.LOW_SPEED_TIME : self.stall} if self.stall else {}
            route = {}
            if self.public_only:
                # socks5h: adı curl değil kapı çözer. Ortamdaki vekil ayarı kapıyı atlatmasın diye okunmaz
                self._gate, address = await start_public_proxy()
                route               = {"proxy" : f"socks5h://{address}", "trust_env" : False}

            self._session = AsyncSession(
                max_clients     = self.global_limit,
                timeout         = self.timeout,
                discard_cookies = not self.cookies,
                curl_options    = quiet,
                **route
            )
            self._limiter = RequestLimiter(self.global_limit, self.domain_limit)

    async def stop(self):
        """Oturumu kapatır (uygulama kapanırken)."""
        if self._session is not None:
            session, self._session = self._session, None
            task  = asyncio.current_task()
            asked = task.cancelling()
            await session.close()
            if self._gate is not None:
                self._gate.close()
                self._gate = None

            # curl_cffi kapanırken CancelledError'ı susturur: o sırada çağırana gelen iptal de kaybolur, görev durmazdı
            if task.cancelling() > asked:
                raise asyncio.CancelledError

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
        """`options` curl_cffi'nin istek seçenekleridir. `retry_after` yalnız yinelenmesi zararsız isteğe verilir: bağlantı kurulamaz ya da
        yanıt gelirken koparsa (yarım gövde dahil) o kadar saniye beklenip istek bir kez daha atılır. Hata yanıtı, süre aşımı ve TLS hatası yinelenmez.
        Yeniden başlayan Docker'ın portu, uygulama açılana dek bağlantıyı kabul edip kapatır: kopan bağlantı da bu yüzden sayılır."""
        try:
            return await self._send(method, url, options)
        except ConnectionError as error:
            if retry_after is None or isinstance(error, SSLError):
                raise

        # Sınırdaki yer bırakılmıştır: bekleyen istek başkasını tutmaz
        await asyncio.sleep(retry_after)

        return await self._send(method, url, options)

    async def _send(self, method: str, url: str, options: dict) -> Response:
        if self._session is None or self._limiter is None:
            raise RuntimeError("HttpClient açık değil: önce start() çağrılır")

        # libcurl file:// ile diskten okur, şemasız adresi de kendisi tamamlar
        target = _parsed(url)
        if target.scheme not in ("http", "https"):
            raise InvalidSchema(f"Yalnız http ve https adresi açılır: {target.scheme or 'şema yok'}")

        # urlsplit satır sonunu sessizce atar, curl reddeder: atıldıysa sunucu bölümü adreste birebir geçmez
        if not (target.hostname or "").strip(".") or _BAD_HOST.search(target.hostname) or target.netloc not in url:
            raise InvalidURL("Adreste geçerli bir sunucu adı yok")

        # Boş `proxies` da oturumun kapısını kaldırır
        if self.public_only and options.keys() & {"proxy", "proxies"}:
            raise ValueError("public_only istemcide vekil verilmez")

        # Taklitte User-Agent tarayıcınınkidir: proje adı Chrome başlıklarıyla çelişirdi
        if not options.get("impersonate"):
            headers = Headers(options.get("headers"))
            headers.setdefault("User-Agent", self.agent)
            options = options | {"headers" : headers}

        async with self._limiter.slot(target.netloc), self._limiter.global_semaphore:
            try:
                return await self._session.request(method, url, **options)
            except ProxyError as error:
                if not self.public_only:
                    raise

                # Kapının yanıtı curl'ün metninde sondaki sayıdır: 2 izin yok, 4 ad çözülemedi ya da bağlanılamadı
                if "(2)" in str(error):
                    raise InvalidURL("Adres herkese açık değil", error.code) from error

                raise ConnectionError(str(error), error.code) from error
            except HTTPError as error:
                # curl_cffi yarım gövdeyi ve HTTP/2 kopmasını da HTTPError sayar; HTTPError yalnız hata yanıtıdır, onun curl kodu yoktur
                if not error.code:
                    raise

                raise ConnectionError(str(error), error.code, error.response) from error
            except CurlError as error:
                # curl'ün ayrıştıramadığı adres RequestException değil, ham CurlError'dır
                if isinstance(error, RequestException) or "URL rejected" not in str(error):
                    raise

                raise InvalidURL("Adres geçersiz", error.code) from error
