# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.api.konum: IP konumunun ön belleği, ağ numarası ve istek kaydında kapatılması (ağsız)."""

from curl_cffi.requests.exceptions import Timeout
from fastapi                       import FastAPI
from types                         import SimpleNamespace
from unittest.mock                 import patch
from Kekik.api                     import add_request_logging, wait_spawned_tasks
from Kekik.api                     import istek, konum
import asyncio, httpx, unittest

KONUM = {"ulke" : "Turkey", "il" : "Istanbul Province", "ilce" : "Kadikoy", "isp" : "X", "sirket" : "X", "host" : "AS1 Ornek Ag Hizmetleri AS"}


class Konum(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        konum._LOCATIONS.clear()

    async def test_yerel_ip_sorulmaz_basari_tutulur(self):
        cagri, yanitlar = [], [{"status" : "fail"}, {"error" : True}, {"bogon" : True}]

        async def fetch(_, adres):
            cagri.append(adres)
            await asyncio.sleep(0.01)
            veri = yanitlar.pop(0) if yanitlar else {
                "country"    : "Turkey",
                "regionName" : "Istanbul",
                "city"       : "Kadikoy",
                "isp"        : "X",
                "org"        : "X",
                "as"         : "AS1"
            }

            return SimpleNamespace(json=lambda: veri)

        with patch.object(konum.HttpClient, "get", fetch):
            self.assertEqual(await konum.ip_location("192.0.2.1"), {"hata" : "Yerel IP"})
            self.assertEqual(await konum.ip_location("yok"), {"hata" : "Geçersiz IP"})
            self.assertEqual(cagri, [])
            self.assertEqual(
                await konum.ip_location("8.8.8.8"),
                {"hata" : "Konum bulunamadı (ip-api.com: kayıt yok; ipapi.co: kayıt yok; ipinfo.io: kayıt yok)"}
            )
            # Başarısız sonuç tutulmaz; eş zamanlı iki soru tek dış sorguya iner, başarılı sonuç tutulur.
            ikisi = await asyncio.gather(konum.ip_location("8.8.8.8"), konum.ip_location("8.8.8.8"))
            self.assertEqual(ikisi[0], ikisi[1])
            self.assertEqual(ikisi[0]["ulke"], "Turkey")
            await konum.ip_location("8.8.8.8")

        self.assertEqual(len(cagri), 4)

    async def test_istek_kaydinda_kapatilir(self):
        # Kapalıyken istemcinin adresi hiçbir sağlayıcıya gitmez, satırın ve kaydın konumu boştur; varsayılan açıktır.
        cagri = []

        async def fetch(_, adres):
            cagri.append(adres)
            return SimpleNamespace(json=lambda: {"country" : "Turkey", "regionName" : "Istanbul", "city" : "Kadikoy", "as" : "AS1 Ornek Ag"})

        for ayar, konumu, soru in (({}, "Turkey | Istanbul | Kadikoy | Ornek Ag", 1), ({"location" : False}, "", 0)):
            with self.subTest(ayar=ayar), patch.object(konum.HttpClient, "get", fetch), patch.object(istek.konsol, "log") as satir:
                cagri.clear()
                konum._LOCATIONS.clear()
                app, kayitlar = FastAPI(), []

                async def record(belge):
                    kayitlar.append(belge)

                app.get("/a")(lambda: {})
                add_request_logging(app, record=record, **ayar)
                async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, client=("8.8.8.8", 5000)), base_url="http://ornek.com") as client:
                    await client.get("/a")

                await wait_spawned_tasks()
                self.assertEqual((len(cagri), kayitlar[0]["konum"], "asn" in kayitlar[0]), (soru, konumu, bool(soru)))
                self.assertEqual(satir.call_args.args[0].fields.get("konum", ""), konumu)

    def test_asn_uc_saglayici(self):
        # Sağlayıcıların ağ alanı örnekleri: ip-api "as", ipapi.co "asn" (yalnız numara), ipinfo "org".
        for host, beklenen in (
            ("AS15169 Google LLC", "AS15169"),
            ("AS9121", "AS9121"),
            ("AS47524 Turksat Uydu-Net Internet", "AS47524"),
            ("Google LLC", None),
            ("", None),
            ("ASLAN Telekom", None),
        ):
            self.assertEqual(konum.asn_of({**KONUM, "host" : host}), beklenen, host)

        self.assertIsNone(konum.asn_of({"hata" : "Yerel IP"}))

    async def test_saglayici_hatasi_nedenle_yazilir(self):
        async def fetch(_, adres):
            raise Timeout("zaman")

        with patch.object(konum.HttpClient, "get", fetch):
            self.assertEqual(
                await konum.ip_location("8.8.4.4"),
                {"hata" : "Konum bulunamadı (ip-api.com: Timeout; ipapi.co: Timeout; ipinfo.io: Timeout)"},
            )


if __name__ == "__main__":
    unittest.main()
