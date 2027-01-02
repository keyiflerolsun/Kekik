# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.search: harf ayırmayan arama, sıralama ve yakın yazılış."""

from Kekik.search         import fold, lower, words, matcher, pattern, ranker
from Kekik.search.suggest import Suggester
import re, unittest

ADLAR = (
    "Honoré de Balzac - Vadideki Zambak", "Honoré de Balzac - Goriot Baba", "Sabahattin Ali - Kürk Mantolu Madonna", "Alper Canıgüz - Tatlı Rüyalar",
    "Blank - Deneme", "Banka Soygunu", "Cennetin Dogusu", "Günün Doğuşu", "Doğuşu Beklerken", "William Blake - Bütün Şiirleri", "Salyangoz Çukuru",
)


def ara(sorgu: str, adlar, key=fold) -> list[str]:
    bulur, sira = matcher(sorgu), ranker(sorgu, key)
    return sorted((ad for ad in adlar if bulur(fold(ad))), key=lambda ad: sira(ad, key(ad)))


class Yazilis(unittest.TestCase):
    def test_harfler(self):
        for metin, sade, kucuk in (
            ("IŞIK İzi", "isik izi", "ışık izi"),
            ("Çağ Öğüt", "cag ogut", "çağ öğüt"),
            ("Hâlâ hakāni", "hala hakani", "hâlâ hakāni"),
            ("Gu\u0308nes\u0327", "gunes", "güneş"),  # ayrık işaret
            ("Ali’nin ‘Evi", "ali'nin 'evi", "ali'nin 'evi"),
            ("", "", ""),
        ):
            self.assertEqual((fold(metin), lower(metin)), (sade, kucuk), metin)

    def test_sozcukler(self):
        self.assertEqual(words("Ali'nin, evi_2 (1984)"), ["Alinin", "evi", "2", "1984"])
        self.assertEqual(words("Ali’nin Ali‘nin"), ["Alinin", "Alinin"])


class Arama(unittest.TestCase):
    def test_sira_ve_isaret_onemsiz(self):
        for sorgu in ("madonna kurk", "KÜRK MADONNA", "  mantolu   ali "):
            self.assertEqual(ara(sorgu, ADLAR), [ADLAR[2]], sorgu)

        for sorgu in ("", "  ", "madonna zambak", "\u0308"):
            self.assertEqual(ara(sorgu, ADLAR), [], sorgu)

    def test_kivrik_kesme(self):
        for sorgu, ad in (("Ali'nin", "Ali’nin Evi"), ("Ali’nin", "Ali'nin Evi"), ("Ali‘nin", "Ali’nin Evi")):
            self.assertEqual(ara(sorgu, [ad]), [ad], sorgu)
            self.assertEqual(ranker(sorgu)(ad, fold(ad)), (1, 1), sorgu)

    def test_kesme_bosluk_bitisik(self):
        "Kesmenin üç yazılışı birbirini bulur; bugün tutan adın yeri değişmez, yeni gelen aynı basamaktakilerin arasına girer."
        for adlar, sorgular in (
            (["Kur an Meali", "Kur’an Yolu", "Kuran Dersleri"], ("kuran", "kur'an", "Kur’an", "kur an", "KURAN")),
            (["Laura nın Aslı", "Laura'nın Evi", "Lauranın Günü"], ("lauranın", "laura'nın", "laura nın")),
            (["İbn Arabi - Fusûsu l-Hikem", "Fususu'l-Hikem"], ("fususul", "fususu'l", "hikem fususul")),
            (["Don t Look", "Don't Look"], ("dont look", "don't", "look dont")),
        ):
            for sorgu in sorgular:
                self.assertCountEqual(ara(sorgu, adlar), adlar, sorgu)

        self.assertEqual(
            ara("kuran", ["Kuran", "Kur an", "Akkuran", "Kur'an Yolu", "Meal Kur an"]),
            ["Kuran", "Kur an", "Kur'an Yolu", "Meal Kur an", "Akkuran"]
        )

    def test_kesme_ilgisiz_adi_getirmez(self):
        for sorgu, ad in (
            ("osmanlıda", "Osmanlı da Yanıldı"),  # "da" sözcük de olur
            ("kuran", "Kur Anlatımı"),
            ("anın", "Laura nın Aslı"),
            ("kini", "Güntekin'in Romanları"),
            ("judithr", "Judith R Goodstein"),
            ("'", "Ali Evi"),
        ):
            self.assertEqual(ara(sorgu, [ad]), [], sorgu)

    def test_basamaklar(self):
        adlar = ["Kâr ile Zarar", "Beyaz Kar", "Karanlık", "Ankara", "Kar", "Kar Tanesi", "Kâr"]
        self.assertEqual(ara("kar", adlar), ["Kar", "Kâr", "Kar Tanesi", "Kâr ile Zarar", "Karanlık", "Beyaz Kar", "Ankara"])
        self.assertEqual(ara("kâr", adlar)[:4], ["Kâr", "Kar", "Kâr ile Zarar", "Kar Tanesi"])
        self.assertEqual(ara("kar  beyaz", ["Kar ve Beyaz", "Kar Beyaz"]), ["Kar Beyaz", "Kar ve Beyaz"])

    def test_esitlikte_cagiranin_sirasi_kalir(self):
        self.assertEqual(ara("kar", ["Kar Z", "Kar A"]), ["Kar Z", "Kar A"])

    def test_ozel_yazilis(self):
        self.assertEqual(ranker("as", lower)("Aş", "aş"), (6, 5))
        self.assertEqual(ranker("as")("Aş", "as"), (0, 5))

    def test_ayri_sayilan_harf_sona_kalir(self):
        "`key`in ayırdığı harfle tutan ad, yazıldığı gibi tutanların ardında kendi basamağıyla gelir; `fold` ayırmaz."
        adlar = ["Kaş As", "Aşk", "Aş", "Basit", "Asker", "As"]
        self.assertEqual(ara("as", adlar, lower), ["As", "Asker", "Kaş As", "Basit", "Aş", "Aşk"])
        self.assertEqual(ara("aş", adlar, lower), ["Aş", "Aşk", "Kaş As", "As", "Asker", "Basit"])
        self.assertEqual(ara("as", adlar), ["As", "Aş", "Asker", "Aşk", "Kaş As", "Basit"])
        self.assertEqual(ara("kis gun", ["Güneşli Kış", "Kış Gün", "Gun Kis"], lower), ["Gun Kis", "Kış Gün", "Güneşli Kış"])
        self.assertEqual(ranker("kar")("Zambak", "zambak"), (5, 5))

    def test_desen(self):
        "Desen, `fold`u aynı olan yazımların hepsini ve yalnız onları tutar."
        yazimlar = ("ağaç", "AGAC", "Âğāç", "IŞIK", "ışık", "isik", "İŞİK", "Ali’nin", "ali'nin", "ALİ‘NİN", "c++ (2.", "½ [a-z]")
        for aranan in yazimlar:
            for ad in yazimlar:
                self.assertEqual(bool(re.fullmatch(pattern(aranan), ad, re.I)), fold(aranan) == fold(ad), (aranan, ad))

    def test_ozel_karakter(self):
        self.assertEqual(ara("c++ (2", ["C++ (2. Baskı)", "Cpp"]), ["C++ (2. Baskı)"])


class Oneri(unittest.TestCase):
    def setUp(self):
        self.onerici = Suggester(ADLAR, ignored=frozenset({"pdf"}), sensitive=re.compile("salyan"))

    def _oner(self, sorgu: str) -> list[str]:
        return [oneri.text for oneri in self.onerici.suggest(sorgu)]

    def test_oneriler(self):
        for sorgu, beklenen in (
            ("balsac", ["balzac"]),
            ("Balzac'ın", ["balzac"]),
            ("alper caniguz", ["alper canıgüz"]),
            ("kürk mantolu madpnna pdf", ["kürk mantolu madonna"]),
            ("cennetin dousu", ["cennetin dogusu"]),  # o addaki yazılışı
            ("Blanka", ["blank", "banka"]),
            ("madonna balsac", []),  # ikisi ayrı adda
            ("zalzac", []),  # ilk harf doğru sayılır
            ("balz", []),
            ("12345", []),
            ("sakyangoz", []),  # arayan yazmadı
            ("salyangos", ["salyangoz"]),
            ("!!!!", []),
        ):
            self.assertEqual(self._oner(sorgu), beklenen, sorgu)

    def test_duzeltme_sayisi(self):
        self.assertEqual([oneri.cost for sorgu in ("alper caniguz", "balsac") for oneri in self.onerici.suggest(sorgu)], [0, 1])

    def test_ekle_cikar(self):
        self.assertEqual(self._oner("dostoyevsky"), [])
        self.onerici.add("Dostoyevski - Budala")
        self.assertEqual(self._oner("dostoyevsky"), ["dostoyevski"])
        for ad in ("Dostoyevski - Budala", "Listede Olmayan", ""):
            self.onerici.remove(ad)

        self.assertEqual(self._oner("dostoyevsky"), [])


if __name__ == "__main__":
    unittest.main()
