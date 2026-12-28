# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Eşzamanlı aynı işin tek koşusu: `Kekik.cache` ve `Kekik.api.gorev` paylaşır. Paket kökü bu modülü içe aktarmaz."""

from collections.abc import Awaitable, Callable, Hashable
import asyncio


async def shared_work[T](pending: dict, key: Hashable, work: Callable[[], Awaitable[T]]) -> T:
    """`key` için süren iş varsa sonucunu bekler, yoksa `work()`ü başlatır; `pending` süren işlerin deposudur. İş çağıranın içinde
    değil kendi görevinde koşar: başlatanın iptali (ör. kısa `wait_for`) süresi dolmamış bekleyenleri düşürmez. Bekleyen kalmayınca
    iş iptal edilir, sahipsiz sürmez."""
    if (entry := pending.get(key)) is None:
        entry = pending[key] = {"task" : asyncio.ensure_future(work()), "waiters" : 0}

    task              = entry["task"]
    entry["waiters"] += 1
    try:
        # `wait` bekleyenin iptalini göreve geçirmez; `shield` iptal edilen bekleyenden sonra düşen işi ayrıca günlüğe yazardı.
        await asyncio.wait((task,))
        return task.result()
    finally:
        entry["waiters"] -= 1
        if not entry["waiters"]:
            if pending.get(key) is entry:
                del pending[key]

            if not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
