# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from rich.console                import Group
from rich.constrain              import Constrain
from uvicorn                     import Config
from uvicorn.protocols.http.auto import AutoHTTPProtocol
from uvicorn.supervisors         import Multiprocess
from Kekik.konsol                import konsol
from .yayin                      import Signal, CLOSING
from sys                         import version_info
from time                        import monotonic
import os

class HTTP(AutoHTTPProtocol):
    """Kapanışta boştaki bağlantıyı kesmez, son isteğine bırakır. uvicorn boştaki bağlantıyı (yeni kabul edilmiş ya da keep-alive)
    hemen kapatır; yolda olan istek yanıtsız düşer (HUP'ta 20 yenilemede yeni bağlantıyla 10, keep-alive ile 33 istek). Burada gelen
    istek Connection: close ile yanıtlanır (uvicorn'un bağlantı yaşı sınırı), istek gelmezse keep-alive süresinde kapanır.
    Canlı akışlar (`yayin.event_stream`) kapanış haberini buradan alır: 4 açık akışla kapanış 10 sn'lik sınıra dayanıyordu, haberle
    akışlar 1 sn'nin altında biter; süreç boştaki bağlantıların keep-alive süresini yine bekler."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.closing = self.app_state.setdefault(CLOSING, Signal())

    def shutdown(self) -> None:
        # Bağlantı başına bir kez çağrılır, haber bir kez verilir. Boştaki bağlantıda da: ondan sonra gelecek akış isteği ilk turda biter
        if not self.closing.count:
            self.closing.notify()

        if self.cycle is not None and not self.cycle.response_complete:
            return super().shutdown()

        self.deadline = 0
        if self.timeout_keep_alive_task is None:
            self.timeout_keep_alive_task = self.loop.call_later(self.timeout_keep_alive, self.timeout_keep_alive_handler)


# uvicorn yöneticisinin sabit seçenekleri. HUP'ta yönetici işçileri sırayla yeniler: yeni işçi hazır olmadan eskisi kapanmaz, sağlık
# süresinde açılmazsa yenileme durur. Kapanışta süren istek en çok 10 sn beklenir (docker stop_grace_period 30 sn). Erişim günlüğü
# kapalı: istek günlüğü uygulamanındır. İşçi istek sınırı (limit_max_requests) yok: iki işçi aynı pencerede yenilenince istekler
# karşılıksız kalıyordu. İstemci adresini uygulama çözer; sunucunun proxy başlığı middleware'i request.client'ı yeniden yazmaz.
SERVER = {
    "http"                       : HTTP,
    "lifespan"                   : "on",
    "timeout_keep_alive"         : 5,
    "timeout_graceful_shutdown"  : 10,
    "timeout_worker_healthcheck" : 60,
    "log_level"                  : "warning",
    "access_log"                 : False,
    "server_header"              : False,
    "proxy_headers"              : False,
}


def log_worker_ready(imported: float, began: float):
    """`lifespan` kaynaklarını açınca çağrılır. HUP'ta yeni işçi bu satırdan görülür (pid eskisinden farklı); süreler içe aktarma ile
    kaynakların payını ayırır: `imported` içe aktarmanın, `began` kaynakların başladığı `monotonic()`."""
    konsol.log("İşçi açıldı", {"pid" : os.getpid(), "içe aktarma" : f"{began - imported:.2f} sn", "kaynaklar" : f"{monotonic() - began:.2f} sn"})


def basla(app: str, proje: str, host: str, port: int, workers: int, **options):
    """Açılış olayını yazar, süreci uvicorn yöneticisi olarak sürdürür (kapta PID 1, docker stop'un SIGTERM'ü yöneticiye ulaşır).
    Yönetici tek işçide de koşar: uvicorn yöneticiyi yalnız birden çok işçide açar, tek süreç HUP'ı yakalamaz ve kapanırdı; yönetici
    HUP'ta yeni işçiyi açıp hazır olunca eskisini kapatır. `app`: "Core:kekik_FastAPI" gibi içe aktarma yolu; `options` SERVER'ı ezer."""
    surum    = f"{version_info[0]}.{version_info[1]}"
    satirlar = [
        konsol.render_str(f"\n[bold gold1]{proje}[/] [yellow]:bird:[/] [turquoise2]Python {surum}[/] [bold yellow2]uvicorn[/]"),
        konsol.render_str(f"[red]{host}[light_coral]:[/]{port}[pale_green1] başlatılmıştır...[/]\n"),
    ]
    for satir in satirlar:
        satir.justify = "center"

    konsol.log(
        "Sunucu başladı",
        {"proje" : proje, "python" : surum, "adres" : f"{host}:{port}", "işçi" : workers},
        prepared = Constrain(Group(*satirlar), width=70)
    )
    config = Config(app, host=host, port=port, workers=workers, **(SERVER | options))
    Multiprocess(config, sockets=[config.bind_socket()]).run()
