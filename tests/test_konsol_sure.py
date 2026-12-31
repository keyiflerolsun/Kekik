# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.konsol.sure: iş ve adım süreleri tek satırda."""

from asyncio             import CancelledError
from concurrent.futures  import ThreadPoolExecutor
from unittest            import TestCase, main
from unittest.mock       import patch
from Kekik.konsol        import Sureler
from Kekik.konsol.gunluk import duration_text


class SurelerTesti(TestCase):
    def _kos(self, adimlar, toplam, hata=None):
        """Adımları verilen sürelerle koşar; saat yalnız burada ilerler. Yazılan olayı (düz metin, alanlar) döner."""
        saat = [100.0]
        with patch("Kekik.konsol.sure.perf_counter", lambda: saat[0]), patch("Kekik.konsol.sure.konsol.log") as yaz:
            try:
                with Sureler("Gece koşusu") as sure:
                    for ad, gecen in adimlar:
                        with sure.adim(ad):
                            saat[0] += gecen

                    saat[0] = 100.0 + toplam
                    if hata:
                        raise hata
            except type(hata) if hata else () as yukselen:
                self.assertIs(yukselen, hata)
            else:
                self.assertIsNone(hata)

        yaz.assert_called_once()
        baslik, alanlar = yaz.call_args.args
        self.assertEqual(baslik, "Süreler")

        return yaz.call_args.kwargs["prepared"].plain, alanlar

    def test_adimlar_toplanir_uzundan_kisaya(self):
        metin, alanlar = self._kos([("kayıt", 30), ("kaynak", 50), ("kayıt", 15), ("kaynak", 40)], 140)
        self.assertTrue(metin.endswith("Gece koşusu 2 dk 20 sn · kaynak: 1 dk 30 sn · kayıt: 45.00s"), metin)
        self.assertEqual(alanlar, {"iş" : "Gece koşusu", "toplam_sn" : 140, "adımlar" : {"kaynak" : 90, "kayıt" : 45}})
        self.assertEqual(list(alanlar["adımlar"]), ["kaynak", "kayıt"])

    def test_oteki_yalniz_yuzde_besi_gecince(self):
        for toplam, var in ((100, False), (105, False), (106, True)):
            with self.subTest(toplam):
                metin, alanlar = self._kos([("kaynak", 100)], toplam)
                self.assertEqual("öteki" in metin, var, metin)
                self.assertNotIn("öteki", str(alanlar))

        self.assertTrue(self._kos([], 8000)[0].endswith("Gece koşusu 2 sa 13 dk"))

    def test_es_zamanli_adimlar(self):
        metin, _ = self._kos([("a", 8), ("b", 7)], 9)
        self.assertTrue(metin.endswith("Gece koşusu 9.00s (eşzamanlı) · a: 8.00s · b: 7.00s"), metin)

    def test_hata_ve_iptal(self):
        """Hata yazılır ve yükselir; iptal hata sayılmaz."""
        metin, alanlar = self._kos([("a", 3)], 3, ValueError("[x] bozuk"))
        self.assertTrue(metin.endswith("Gece koşusu 3.00s · a: 3.00s · hata: ValueError: [x] bozuk"), metin)
        self.assertEqual(alanlar["hata"], "ValueError: [x] bozuk")
        for kesen in (CancelledError(), KeyboardInterrupt()):
            with self.subTest(kesen):
                metin, alanlar = self._kos([("a", 3)], 3, kesen)
                self.assertTrue(metin.endswith("Gece koşusu 3.00s · yarıda kesildi · a: 3.00s"), metin)
                self.assertEqual((alanlar["durum"], "hata" in alanlar), ("yarıda kesildi", False))

    def test_dusen_adim_da_olculur(self):
        with patch("Kekik.konsol.sure.konsol.log") as yaz, self.assertRaises(OSError), Sureler("iş") as sure, sure.adim("ağ"):
            raise OSError("yok")

        self.assertIn("ağ", yaz.call_args.args[1]["adımlar"])

    def test_threadlerde_adim_kaybolmaz(self):
        def kos(_):
            with sure.adim("a"):
                pass

        with patch("Kekik.konsol.sure.konsol.log"), patch("Kekik.konsol.sure.perf_counter", iter(range(10 ** 6)).__next__):
            with Sureler("iş") as sure, ThreadPoolExecutor(8) as havuz:
                list(havuz.map(kos, range(500)))

        self.assertGreaterEqual(sure.adimlar["a"], 500)

    def test_sure_metni(self):
        for saniye, metin in (
            (59.99, "59.99s"), (59.996, "1 dk"), (60, "1 dk"), (90, "1 dk 30 sn"), (3599.4, "59 dk 59 sn"), (3599.6, "1 sa"), (3600, "1 sa"),
            (8040, "2 sa 14 dk"), (7199, "2 sa"), (90000, "25 sa"),
        ):
            with self.subTest(saniye):
                self.assertEqual(duration_text(saniye), metin)


if __name__ == "__main__":
    main()
