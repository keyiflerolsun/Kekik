# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kökteki küçük yardımcılar: metin ve sayı işlevleri."""

from Kekik        import next_same_day, okunabilir_byte, slugify, unicode_tr, zaman_donustur
from Kekik.konsol import thousands
from datetime     import date
from unittest     import TestCase, main


class MetinTesti(TestCase):
    def test_slugify_noktasiz_i(self):
        self.assertEqual([slugify(metin) for metin in ("Işık Yıldız", "İzmir Çığlık", "Ömer Faruk")], ["isik-yildiz", "izmir-ciglik", "omer-faruk"])

    def test_unicode_tr(self):
        self.assertEqual([unicode_tr("ILIK İĞNE").lower(), unicode_tr("ılık iğne").upper()], ["ılık iğne", "ILIK İĞNE"])
        self.assertEqual([unicode_tr(metin).capitalize() for metin in ("", "iZMİR")], ["", "İzmir"])
        self.assertEqual([unicode_tr(metin).title() for metin in ("anti-ilaç  ışık", "o'nun", "1i")], ["Anti-İlaç Işık", "O'Nun", "1İ"])

    def test_sayi_yazimi(self):
        self.assertEqual([thousands(1234567), thousands(1234.5), thousands(1234.5, 2), thousands(1234.5, 0)], ["1.234.567", "1.234,5", "1.234,50", "1.234"])
        self.assertEqual([okunabilir_byte(deger) for deger in (1023, 1024, 1048575, -2048)], ["1023 B", "1.00 KB", "1.00 MB", "-2.00 KB"])
        self.assertEqual([zaman_donustur(deger) for deger in (923, 59.7, 86400)], ["15 dakika, 23 saniye", "1 dakika", "1 gün"])

    def test_ay_gununun_sonraki_gelisi(self):
        gunler = {
            date(2027, 1, 15) : date(2027, 2, 15),
            date(2027, 1, 31) : date(2027, 3, 31),
            date(2027, 1, 29) : date(2027, 3, 29),
            date(2028, 1, 29) : date(2028, 2, 29)
        }
        self.assertEqual({gun : next_same_day(gun) for gun in gunler}, gunler)


if __name__ == "__main__":
    main()
