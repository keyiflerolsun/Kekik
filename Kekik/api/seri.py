# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from datetime import timedelta, timezone
from .zaman   import datetime_now, to_turkey_time

def day_window(days: int) -> tuple:
    """Son `days` Türkiye günü: ilk günün Türkiye gece yarısı (UTC) ve "YYYY-AA-GG" etiketleri. "Şimdi − days×24 sa" penceresi sekizinci
    günün bir parçasını sayıma katar, toplam günlük serinin toplamını tutmaz; sorgu ve grafik aynı günleri sayar."""
    bugun  = to_turkey_time(datetime_now()).replace(hour=0, minute=0, second=0, microsecond=0)
    gunler = [(bugun - timedelta(days=days - i - 1)).strftime("%Y-%m-%d") for i in range(days)]

    return bugun.astimezone(timezone.utc) - timedelta(days=days - 1), gunler

async def hourly_counts(collection, match: dict | None = None, hours: int = 24) -> list[dict]:
    """Son `hours` saatin (Türkiye saati, içinde bulunulan saat dahil) kayıt sayısı, eskiden yeniye ve boş saatler 0: [{hour, count}].
    `hour` saatin günündeki sırasıdır (0–23); gün dönümünde pencere dünün son saatlerinden başlar, gelecek saat çizilmez."""
    simdi    = to_turkey_time(datetime_now()).replace(minute=0, second=0, microsecond=0)
    saatler  = [simdi - timedelta(hours=hours - i - 1) for i in range(hours)]
    pipeline = [
        {"$match" : {**(match or {}), "timestamp" : {"$gte" : saatler[0].astimezone(timezone.utc)}}},
        {"$group" : {"_id" : {"$dateToString" : {"format" : "%Y-%m-%dT%H", "date" : "$timestamp", "timezone" : "Europe/Istanbul"}}, "count" : {"$sum" : 1}}},
    ]
    sayim    = {row["_id"] : row["count"] for row in await (await collection.aggregate(pipeline)).to_list(length=hours + 1)}

    return [{"hour" : saat.hour, "count" : sayim.get(saat.strftime("%Y-%m-%dT%H"), 0)} for saat in saatler]
