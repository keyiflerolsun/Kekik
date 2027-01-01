# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Koordinatın adresi: ilçe hangi alanda gelirse gelsin bulunur, yanıt vermeyen ya da ilçeyi bulamayan servisin yerine yedeği sorulur,
aynı konum iki kez sorulmaz."""

from Kekik.http     import HttpClient, Response
from Kekik.telegram import konum, konum_adresi
from unittest       import IsolatedAsyncioTestCase, main
from unittest.mock  import patch
import asyncio, json, time


def _nominatim(**adres) -> dict:
    return {"address" : {"country" : "Türkiye", "country_code" : "tr"} | adres}


def _photon(**adres) -> dict:
    return {"features" : [{"properties" : {"country" : "Türkiye", "countrycode" : "TR"} | adres}]}


class KonumTesti(IsolatedAsyncioTestCase):
    def setUp(self):
        self.yanit, self.sorulan, self.gecikme = {"nominatim" : _nominatim(province="Balıkesir", town="Gönen"), "photon" : _photon()}, [], 0
        self.yaz = self.enterContext(patch.object(konum, "konsol")).log
        self.enterContext(patch.object(konum, "ARALIK", 0))
        self.enterContext(patch.object(HttpClient, "_send", self._ac))
        konum._sorgular.clear()

    async def _ac(self, yontem, url, secenekler):
        ad = "photon" if "photon" in url else "nominatim"
        self.sorulan.append(url)
        await asyncio.sleep(self.gecikme)
        if isinstance(yanit := self.yanit[ad], Exception):
            raise yanit

        cevap             = Response()
        cevap.content     = json.dumps(yanit).encode()
        cevap.status_code = 503 if yanit == {} else 200

        return cevap

    async def test_adres(self):
        for adres, ilce, yazi in (
            ({"province" : "İstanbul", "town" : "Beyoğlu", "suburb" : "Gümüşsuyu"}, "Beyoğlu", "İstanbul, Beyoğlu, Gümüşsuyu"),
            ({"province" : "İstanbul", "city" : "Kadıköy"}, "Kadıköy", "İstanbul, Kadıköy"),
            ({"province" : "Ankara", "city" : "Ankara", "town" : "Çankaya"}, "Çankaya", "Ankara, Çankaya"),
            ({"province" : "Trabzon", "village" : "Kıyıboyu", "town" : "Of"}, "Of", "Trabzon, Of, Kıyıboyu"),
            ({"province" : "Tokat", "city" : "Tokat Merkez"}, "Merkez", "Tokat, Merkez"),
            ({"province" : "Sivas", "county" : "Sivas"}, "Merkez", "Sivas, Merkez"),
            ({"country" : "Almanya", "country_code" : "de", "state" : "Berlin", "city" : "Berlin", "suburb" : "Mitte"}, "Berlin", "Almanya, Berlin, Mitte"),
        ):
            with self.subTest(yazi):
                konum._sorgular.clear()
                self.yanit["nominatim"] = _nominatim(**adres)
                bulunan                 = await konum_adresi(41.036912, 28.985034)
                self.assertEqual((bulunan.ilce, str(bulunan), bulunan.turkiye), (ilce, yazi, "country" not in adres))

        self.assertTrue(all("nominatim" in url and "lat=41.037&lon=28.985" in url for url in self.sorulan))

    async def test_yedek(self):
        self.yanit["photon"] = _photon(state="Tokat", city="Tokat")
        for ad, yanit in (("yanıtsız", TimeoutError("geç")), ("503", {}), ("ilçesiz", _nominatim(province="Tokat")), ("adressiz", {"error" : "yok"})):
            with self.subTest(ad):
                konum._sorgular.clear()
                self.yanit["nominatim"] = yanit
                self.assertEqual(str(await konum_adresi(40.1, 27.6)), "Tokat, Merkez")

    async def test_bulunamayan(self):
        self.yanit = {"nominatim" : TimeoutError("geç"), "photon" : TimeoutError("geç")}
        self.assertIsNone(await konum_adresi(40.1, 27.6))
        self.assertNotIn("40.1", str(self.yaz.call_args_list))
        self.yanit = {"nominatim" : {"error" : "yok"}, "photon" : {"features" : []}}  # Bulunamayan nokta akılda tutulmaz, yeniden sorulur.
        self.assertIsNone(await konum_adresi(40.1, 27.6))
        self.yanit = {"nominatim" : _nominatim(province="Balıkesir"), "photon" : {"features" : []}}
        self.assertEqual(str(await konum_adresi(40.1, 27.6)), "Balıkesir")
        self.assertEqual(len(self.sorulan), 6)

    async def test_ayni_konum_bir_kez_sorulur(self):
        """Günlük ve eklenti aynı konumu birlikte ister; biri vazgeçse de öteki yanıtını alır, bot bu sırada donmaz."""
        self.gecikme = .3
        vazgecen     = asyncio.create_task(konum_adresi(40.1, 27.6))
        bekleyen     = asyncio.create_task(konum_adresi(40.10004, 27.60004))
        basla        = time.monotonic()
        await asyncio.sleep(.05)
        self.assertLess(time.monotonic() - basla, .2)
        vazgecen.cancel()
        self.assertEqual(str(await bekleyen), "Balıkesir, Gönen")
        self.assertEqual(len(self.sorulan), 1)


if __name__ == "__main__":
    main()
