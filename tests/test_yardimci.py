# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kökteki küçük yardımcılar: metin, sayı, dosya ve bağlantı işlevleri."""

from Kekik             import csv2dict, dict2csv, dict2json, link_ayikla, okunabilir_byte, satir_ekle, satir_sil, satirlar_ekle, slugify, unicode_tr, youtube_link_mi, zaman_donustur
from Kekik.konsol      import thousands
from Kekik.liste_fetis import n_adete_bol, n_er_hale_getir
from Kekik.proxy_ver   import proxy_ver
from pathlib           import Path
from tempfile          import TemporaryDirectory
from unittest          import TestCase, main
import json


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

    def test_liste_bolme(self):
        self.assertEqual(n_adete_bol([1, 2, 3, 4], 3), [[1, 4], [2], [3]])
        self.assertEqual(n_er_hale_getir([1, 2, 3, 4], 3), [[1, 2, 3], [4]])


class BaglantiTesti(TestCase):
    def test_link_ayikla(self):
        metin = "(https://f.io/a_(b)), www.c.net/y?z=1; d.com.tr/z c.istanbul/yol. son..."
        self.assertEqual(link_ayikla(metin), ["https://f.io/a_(b)", "www.c.net/y?z=1", "d.com.tr/z", "c.istanbul/yol"])

    def test_uzun_noktalama_takilmaz(self):
        self.assertEqual(link_ayikla("http://a" + "!" * 5000 + "("), ["http://a"])

    def test_youtube(self):
        evet  = ("https://youtu.be/a", "https://m.youtube.com/watch?v=a", "https://youtube.com/shorts/a", "https://www.youtube.com/watch?app=d&v=a")
        hayir = ("https://youtu.be/", "https://youtube.com/channel/x", "https://ornek.com/watch?v=a")
        self.assertEqual([youtube_link_mi(link) for link in evet + hayir], [True] * 4 + [False] * 3)


class DosyaTesti(TestCase):
    def setUp(self):
        klasor = TemporaryDirectory()
        self.addCleanup(klasor.cleanup)
        self.klasor = Path(klasor.name)

    def test_dict2json(self):
        yol = self.klasor / "kisi.json"
        self.assertTrue(dict2json({"ad" : "veli", "tel" : [1]}, "ad", yol))
        self.assertTrue(dict2json({"ad" : "ali"}, "ad", yol))
        self.assertFalse(dict2json({"ad" : "ali"}, "ad", yol))
        with self.assertRaises(TypeError):
            dict2json({"ad" : "can", "yol" : yol}, "ad", yol)
        self.assertEqual(json.loads(yol.read_text()), [{"ad" : "ali"}, {"ad" : "veli", "tel" : [1]}])

    def test_csv(self):
        yol = self.klasor / "alt" / "kisi.csv"
        for veri in ([{"ad" : "Işık", "not" : "a,b\nc"}], []):
            self.assertTrue(dict2csv(yol, veri))
            self.assertEqual(csv2dict(yol), veri)
        yol.write_bytes(b"\xef\xbb\xbfad\nali\n")
        self.assertEqual(csv2dict(yol), [{"ad" : "ali"}])

    def test_satirlar(self):
        yol = self.klasor / "alt" / "liste.txt"
        satirlar_ekle(yol, ["elma", "armut", "kiraz"])
        satir_sil(yol, "kiraz")
        satir_ekle(yol, "şeftali")
        self.assertEqual(yol.read_text(encoding="utf-8"), "elma\narmut\nşeftali")

    def test_proxy_ver(self):
        yol = self.klasor / "proxy.txt"
        yol.write_text("127.0.0.1:3310\n")
        self.assertEqual(proxy_ver(yol), {"http" : "http://127.0.0.1:3310", "https" : "http://127.0.0.1:3310"})
        yol.write_text("127.0.0.1:3310:ali:p@r:1\n")
        self.assertEqual(proxy_ver(yol, "httpx")["http://"], "http://ali:p%40r%3A1@127.0.0.1:3310")
        self.assertEqual(proxy_ver(yol, "aiohttp")[1].password, "p@r:1")


if __name__ == "__main__":
    main()
