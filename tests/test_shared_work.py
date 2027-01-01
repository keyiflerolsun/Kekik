# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Eşzamanlı aynı işin tek koşusu iki dekoratörde de aynıdır; bekleyen kalmayınca `cache_miss_protection` işi keser, `kekik_cache` sürdürür."""

from Kekik.api   import cache_miss_protection
from Kekik.cache import kekik_cache
import asyncio, unittest


class OrtakIs(unittest.TestCase):
    def dene(self, senaryo, is_, dekoratorler=(kekik_cache(use_redis=False), cache_miss_protection)):
        """Senaryoyu dekoratörlerin hepsiyle koşar; döngünün günlüğe yazacağı sahipsiz hata kalmamalı."""
        for dekorator in dekoratorler:
            with self.subTest(dekorator=dekorator):
                sahipsiz = []

                async def run():
                    asyncio.get_running_loop().set_exception_handler(lambda _, baglam: sahipsiz.append(baglam["message"]))
                    await senaryo(dekorator(is_))
                    await asyncio.sleep(0)

                asyncio.run(run())
                self.assertEqual(sahipsiz, [])

    def test_baslatan_dusunce_bekleyen_sonucu_alir(self):
        cagri = []

        async def getir(anahtar):
            cagri.append(anahtar)
            await asyncio.sleep(0.05)

            return anahtar

        async def senaryo(islev):
            cagri.clear()
            baslatan   = asyncio.create_task(asyncio.wait_for(islev("k"), 0.01))
            await asyncio.sleep(0)
            bekleyenler = [asyncio.create_task(islev("k")) for _ in range(2)]
            with self.assertRaises(TimeoutError):
                await baslatan

            self.assertEqual(await asyncio.gather(*bekleyenler, islev("k")), ["k"] * 3)
            self.assertEqual(cagri, ["k"])

        self.dene(senaryo, getir)

    def test_bekleyen_kalmayinca_is_iptal_edilir(self):
        durum = []

        async def getir(anahtar):
            try:
                await asyncio.sleep(0.05 if durum else 5)
                return anahtar
            except asyncio.CancelledError:
                await asyncio.sleep(0)
                durum.append("iptal")

                raise

        async def senaryo(islev):
            durum.clear()
            sonuc = await asyncio.gather(*(asyncio.wait_for(islev("k"), 0.01) for _ in range(2)), return_exceptions=True)
            self.assertEqual([type(s) for s in sonuc], [TimeoutError] * 2)
            # İşin kendi temizliği bitmiştir, sonraki çağrı yeniden başlatır.
            self.assertEqual(durum, ["iptal"])
            self.assertEqual(await islev("k"), "k")

        self.dene(senaryo, getir, (cache_miss_protection,))

    def test_hata_herkese_ulasir_ve_saklanmaz(self):
        cagri = []

        async def getir(anahtar):
            cagri.append(anahtar)
            await asyncio.sleep(0.02)

            raise ValueError(len(cagri))

        async def senaryo(islev):
            cagri.clear()
            gorevler = [asyncio.create_task(islev("k")) for _ in range(3)]
            await asyncio.sleep(0.01)
            gorevler[0].cancel()
            sonuc = await asyncio.gather(*gorevler, return_exceptions=True)
            self.assertEqual([type(s) for s in sonuc], [asyncio.CancelledError, ValueError, ValueError])
            with self.assertRaises(ValueError) as hata:
                await islev("k")

            self.assertEqual(hata.exception.args, (2,))

        self.dene(senaryo, getir)


if __name__ == "__main__":
    unittest.main()
