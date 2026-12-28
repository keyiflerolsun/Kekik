# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Uzun işin süresi adım adım: iş bitince tek satır, adımlar uzundan kısaya."""

from .gunluk    import duration_text
from .konsol    import event_text, konsol
from asyncio    import CancelledError
from contextlib import contextmanager
from threading  import Lock
from time       import perf_counter

OTEKI = .05  # Adımlara girmeyen süre toplamın bu payını geçerse yazılır.


class Sureler:
    """`with Sureler("Gece koşusu") as sure:` işi, içindeki `with sure.adim("kaynak"):` adımı ölçer. Aynı adlı adımlar toplanır. Adımlar aynı
    anda koşup toplamı aşarsa satır bunu söyler. Hata ve iptal satıra yazılır, istisna olduğu gibi yükselir:
    hata olayını onu yakalayan yazar, süre satırı bu yüzden hep bilgi seviyesindedir."""

    def __init__(self, ad: str):
        self.ad       = ad
        self.adimlar  = {}
        self._kilit   = Lock()  # Adımlar thread'lerde de koşabilir.
        self._baslama = perf_counter()

    def __enter__(self):
        self._baslama = perf_counter()
        return self

    @contextmanager
    def adim(self, ad: str):
        baslama = perf_counter()
        try:
            yield
        finally:
            gecen = perf_counter() - baslama
            with self._kilit:
                self.adimlar[ad] = self.adimlar.get(ad, 0) + gecen

    def __exit__(self, tur, hata, iz):
        toplam  = perf_counter() - self._baslama
        sirali  = dict(sorted(self.adimlar.items(), key=lambda adim: -adim[1]))
        oteki   = toplam - sum(sirali.values())
        gorunum = {ad : duration_text(sure) for ad, sure in sirali.items()}
        kayit   = {"iş" : self.ad, "toplam_sn" : round(toplam, 3), "adımlar" : {ad : round(sure, 3) for ad, sure in sirali.items()}}
        baslik  = f"{self.ad} {duration_text(toplam)}"
        if sirali and oteki > toplam * OTEKI:
            gorunum["öteki"] = duration_text(oteki)

        if oteki < 0:
            baslik += " (eşzamanlı)"

        if tur and issubclass(tur, (CancelledError, KeyboardInterrupt)):
            baslik        += " · yarıda kesildi"
            kayit["durum"] = "yarıda kesildi"
        elif tur:
            gorunum["hata"] = kayit["hata"] = f"{tur.__name__}: {hata}"

        konsol.log("Süreler", kayit, prepared=event_text(baslik, gorunum, "bilgi"))
