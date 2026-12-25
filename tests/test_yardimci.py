# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kökteki küçük yardımcılar: slugify, dict2json, proxy_ver."""

from Kekik           import dict2json, slugify
from Kekik.proxy_ver import proxy_ver
from pathlib         import Path
from tempfile        import TemporaryDirectory
from unittest        import TestCase, main
import json


class YardimciTesti(TestCase):
    def test_slugify_noktasiz_i(self):
        self.assertEqual([slugify(metin) for metin in ("Işık Yıldız", "İzmir Çığlık", "Ömer Faruk")], ["isik-yildiz", "izmir-ciglik", "omer-faruk"])

    def test_dict2json(self):
        with TemporaryDirectory() as klasor:
            yol = Path(klasor, "kisi.json")
            self.assertTrue(dict2json({"ad" : "veli"}, "ad", str(yol)))
            self.assertTrue(dict2json({"ad" : "ali"}, "ad", str(yol)))
            self.assertFalse(dict2json({"ad" : "ali"}, "ad", str(yol)))
            self.assertEqual(json.loads(yol.read_text()), [{"ad" : "ali"}, {"ad" : "veli"}])
            with self.assertRaises(TypeError):
                dict2json({"ad" : "can", "yol" : yol}, "ad", str(yol))
            self.assertEqual(json.loads(yol.read_text()), [{"ad" : "ali"}, {"ad" : "veli"}])

    def test_proxy_ver_varsayilani(self):
        with TemporaryDirectory() as klasor:
            yol = Path(klasor, "proxy.txt")
            yol.write_text("127.0.0.1:3310\n")
            self.assertEqual(proxy_ver(str(yol)), {"http" : "http://127.0.0.1:3310", "https" : "http://127.0.0.1:3310"})


if __name__ == "__main__":
    main()
