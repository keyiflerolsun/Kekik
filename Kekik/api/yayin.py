# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Canlı akış (SSE): ürün `Signal.notify` ile haber verir, her açık bağlantı kendi `read`'ini çağırıp dönen olayları yazar. Akış async'tir,
açık bağlantı thread tutmaz. Ne yazılacağı, oturum ve süreçler arası haber üründedir."""

from collections.abc   import Awaitable, Callable, Iterable
from contextlib        import contextmanager, suppress
from fastapi           import Request
from fastapi.responses import StreamingResponse
import asyncio, threading, time

# İstemci iki kalp atışı kaçınca bağlantıyı kopuk sayar; ters vekil 60 sn sessiz bağlantıyı keser
HEARTBEAT = 20
# Sunucunun kapanış haberi (`sunucu.HTTP`), uvicorn'un sunucu başına durumunda: süreçteki öteki sunucunun akışına karışmaz
CLOSING   = "kekik_closing"


class Signal:
    """Bekleyen akışları uyandırır; `count` verilen haber sayısıdır. Haber her thread'den verilir."""

    def __init__(self):
        self.count = 0
        self.lock  = threading.Lock()
        self.wakes = {}

    def notify(self) -> None:
        with self.lock:
            self.count += 1
            for wake, loop in self.wakes.items():
                loop.call_soon_threadsafe(wake.set)

    @contextmanager
    def waking(self, wake: asyncio.Event):
        with self.lock:
            self.wakes[wake] = asyncio.get_running_loop()

        try:
            yield
        finally:
            with self.lock:
                del self.wakes[wake]


def event(name: str, data: str) -> bytes:
    """Tek SSE olayı; `data` tek satırdır (JSON metni)."""
    return f"event: {name}\ndata: {data}\n\n".encode()


async def beats(signal: Signal, closing: Signal, read: Callable[[], Awaitable[Iterable[tuple[str, str]]]], heartbeat: float):
    wake = asyncio.Event()
    with signal.waking(wake), closing.waking(wake):
        while True:
            # Okumadan önce temizlenir: okuma sürerken gelen haber sonraki turu hemen başlatır
            wake.clear()
            yield b"".join(event(*row) for row in await read()) + event("nabiz", f"{time.time():.3f}")
            if closing.count:
                return

            with suppress(TimeoutError):
                await asyncio.wait_for(wake.wait(), heartbeat)


def event_stream(request: Request, signal: Signal, read: Callable[[], Awaitable[Iterable[tuple[str, str]]]], heartbeat: float = HEARTBEAT) -> StreamingResponse:
    """`read` açılışta, her haberde ve her kalp atışında çağrılır; (ad, veri) olaylarını döndürür, yazacak yoksa boş. Her turun sonunda
    `nabiz` olayı sunucu saatini kesriyle taşır: tam saniye, sayfada yazılı saati geri sektirirdi. Akış sunucu kapanırken kendini
    bitirir, yoksa açık bağlantı kapanış süresinin tamamını bekletir; `basla` ile açılmayan sunucuda bu haber yoktur."""
    closing = request.scope.get("state", {}).get(CLOSING) or Signal()
    # no-transform: aradaki sunucu akışı sıkıştırmasın; X-Accel-Buffering: ters vekil arabelleğe almasın
    return StreamingResponse(
        beats(signal, closing, read, heartbeat),
        media_type = "text/event-stream; charset=utf-8",
        headers    = {"Cache-Control" : "no-cache, no-transform", "X-Accel-Buffering" : "no"},
    )
