# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from unittest  import mock
from datetime  import datetime, timezone
from Kekik.api import day_window, hourly_counts
import asyncio, unittest

SIMDI = datetime(2026, 12, 18, 1, 30, tzinfo=timezone.utc)  # Türkiye 04.30


class Imlec:
    def __init__(self, satirlar):
        self.satirlar = satirlar

    async def to_list(self, length=None):
        return self.satirlar


class Koleksiyon:
    "Mongo istemci sınırı: verilen grup satırlarını döndürür, gelen pipeline'ı saklar."

    def __init__(self, satirlar):
        self.satirlar = satirlar
        self.pipeline = None

    async def aggregate(self, pipeline, **secenek):
        self.pipeline = pipeline
        return Imlec(self.satirlar)


class Seri(unittest.TestCase):
    def test_gun_penceresi(self):
        with mock.patch("Kekik.api.seri.datetime_now", return_value=SIMDI):
            baslangic, gunler = day_window(7)

        self.assertEqual(gunler, ["2026-12-12", "2026-12-13", "2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"])
        self.assertEqual(baslangic, datetime(2026, 12, 11, 21, tzinfo=timezone.utc))

    def test_son_24_saat(self):
        koleksiyon = Koleksiyon([{"_id" : "2026-12-17T05", "count" : 3}, {"_id" : "2026-12-18T04", "count" : 7}, {"_id" : "2026-12-18T02", "count" : 1}])
        with mock.patch("Kekik.api.seri.datetime_now", return_value=SIMDI):
            saatler = asyncio.run(hourly_counts(koleksiyon, {"is_bot" : True}))

        self.assertEqual(len(saatler), 24)
        self.assertEqual(saatler[0], {"hour" : 5, "count" : 3})
        self.assertEqual(saatler[-1], {"hour" : 4, "count" : 7})
        self.assertEqual(saatler[-3], {"hour" : 2, "count" : 1})
        self.assertEqual(sum(s["count"] for s in saatler), 11)
        eslesme = koleksiyon.pipeline[0]["$match"]
        self.assertTrue(eslesme["is_bot"])
        self.assertEqual(eslesme["timestamp"]["$gte"], datetime(2026, 12, 17, 2, tzinfo=timezone.utc))
