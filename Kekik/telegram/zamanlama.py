# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Zamanlanmış işin (APScheduler) kapanışta yarıda kalmaması. `shutdown(wait=True)` eşzamansız işi beklemez, iptal eder: gönderilen
ileti kaydedilmeden kesilirse açılışta yeniden gider. Kekik.telegram bu modülü yüklemez: APScheduler'ı yalnız kullanan bot kurar."""

from apscheduler.events import EVENT_JOB_ERROR, EVENT_JOB_EXECUTED, EVENT_JOB_MISSED, EVENT_JOB_SUBMITTED
from Kekik.konsol       import konsol
from .bot               import KAPANIS_BEKLEME
from collections        import Counter
from contextlib         import suppress
import asyncio


def zamanlayici_bagla(bot, zamanlayici, bekleme: float = KAPANIS_BEKLEME) -> None:
    """Bot kapanırken zamanlayıcı yeni iş başlatmaz, süreni bitirir. Zamanlayıcı başlamadan önce çağrılır. `bekleme` uzatılırsa
    Docker'ın kapanış süresi (`stop_grace_period`) da o kadar uzatılır."""
    bot.kapaninca(SurenIsler(zamanlayici, bekleme).bitir, bekleme + 1)


class SurenIsler:
    """Zamanlayıcının o an koşan işlerini olaylarından sayar."""

    def __init__(self, zamanlayici, bekleme: float):
        self.zamanlayici = zamanlayici
        self.bekleme     = bekleme
        self.isler       = Counter()
        self.bitti       = asyncio.Event()
        zamanlayici.add_listener(self._basladi, EVENT_JOB_SUBMITTED)
        zamanlayici.add_listener(self._bitti, EVENT_JOB_EXECUTED | EVENT_JOB_ERROR | EVENT_JOB_MISSED)

    def _basladi(self, olay) -> None:
        # Birikmiş saatler tek seferde verilir, bitiş olayı her saat için ayrı gelir
        self.isler[olay.job_id] += len(olay.scheduled_run_times)
        self.bitti.clear()

    def _bitti(self, olay) -> None:
        self.isler -= Counter([olay.job_id])
        if not self.isler:
            self.bitti.set()

    async def bitir(self) -> None:
        """Yeni iş başlatmaz, süreni en çok `bekleme` saniye bekler; bitmeyeni adıyla günlüğe yazıp keser."""
        if not self.zamanlayici.running:
            return

        self.zamanlayici.pause()
        if self.isler:
            with suppress(TimeoutError):
                async with asyncio.timeout(self.bekleme):
                    await self.bitti.wait()

        if self.isler:
            konsol.log("Süren iş yarıda kesildi", {"iş" : ", ".join(sorted(self.isler)), "beklenen" : f"{self.bekleme} sn"}, "uyari")

        self.zamanlayici.shutdown(wait=False)
