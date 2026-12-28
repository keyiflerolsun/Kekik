# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Nesne: iç içe sözlük, olmayan alan, kopyalama ve alan değişikliği."""

from copy     import copy, deepcopy
from Kekik    import Nesne
from unittest import TestCase, main
import pickle


class NesneTesti(TestCase):
    def setUp(self):
        self.nesne = Nesne({"ad" : "Ali", "adres" : {"il" : "İzmir"}, "liste" : [{"no" : 1}, 2]})

    def test_erisim(self):
        self.assertEqual([self.nesne.adres.il, self.nesne["adres"]["il"], self.nesne.liste[0].no], ["İzmir", "İzmir", 1])
        self.assertFalse(hasattr(self.nesne, "yok"))
        with self.assertRaises(KeyError):
            self.nesne["yok"]

    def test_kopya(self):
        for kopya in (copy(self.nesne), deepcopy(self.nesne), pickle.loads(pickle.dumps(self.nesne))):
            self.assertEqual(repr(kopya), repr(self.nesne))

    def test_degisen_alan_yazilir(self):
        nesne = Nesne({"ad" : "Ali, ", "yas" : 3})
        del nesne["yas"]
        nesne.il = "İzmir"
        self.assertEqual(repr(nesne), "Nesne(ad=Ali, , il=İzmir)")


if __name__ == "__main__":
    main()
