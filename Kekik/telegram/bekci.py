# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Takılan botu kapatır. Docker'ın `healthcheck`'i ayrı süreçte koşar, donmuş olay döngüsünü göremez."""

from pathlib import Path
import asyncio, faulthandler, os, sys

TAKILMA = 120  # sn; döngü bu kadar işlemezse süreç kapanır, Docker `restart: always` ile başlatır
YENILE  = 30  # sn


async def takilma_bekcisi() -> None:
    """Sayacı olay döngüsünden yeniler. Döngü donarsa sayaç dolar: bütün iş parçacıklarının izi `KEKIK_LOG_DIR`'deki takilma.log'a
    (verilmemişse terminale) yazılır, süreç 1 koduyla kapanır. Ağ kesintisinde döngü işler, bot kapanmaz."""
    klasor = os.environ.get("KEKIK_LOG_DIR")
    dosya  = Path(klasor, "takilma.log").open("a", encoding="utf-8") if klasor else sys.stderr
    try:
        while True:
            faulthandler.dump_traceback_later(TAKILMA, exit=True, file=dosya)
            await asyncio.sleep(YENILE)
    finally:
        faulthandler.cancel_dump_traceback_later()
        if klasor:
            dosya.close()
