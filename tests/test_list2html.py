# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""list2html: tek dosyalık sayfa, sütunlar, sayı yazımı ve kaçış."""

from html.parser     import HTMLParser
from Kekik.list2html import list2html
from unittest        import TestCase, main
import re


class Tablo(HTMLParser):
    def __init__(self, sayfa: str):
        super().__init__()
        self.hucreler, self.adresler, self._hucre = [], [], None
        self.feed(sayfa)

    def handle_starttag(self, tag, attrs):
        ozellik        = dict(attrs)
        self.adresler += [ozellik[ad] for ad in ("src", "href") if ad in ozellik]
        if tag in ("th", "td"):
            self._hucre = [tag, ozellik.get("class") or "", ""]
            self.hucreler.append(self._hucre)

    def handle_data(self, data):
        if self._hucre:
            self._hucre[2] += data

    def handle_endtag(self, tag):
        if tag in ("th", "td"):
            self._hucre = None


class ListeTesti(TestCase):
    def test_sutunlar(self):
        tablo = Tablo(list2html("a", [{"Ad" : "Ali", "Komut" : 1234, "ID" : "42"}, {"Ad" : "<b>Işık</b>", "Komut" : None, "Not" : "x"}]))
        self.assertEqual([tuple(hucre) for hucre in tablo.hucreler], [
            ("th", "", "Ad"), ("th", "kp-sayi", "Komut"), ("th", "", "ID"), ("th", "", "Not"),
            ("td", "", "Ali"), ("td", "kp-sayi", "1.234"), ("td", "", "42"), ("td", "", "—"),
            ("td", "", "<b>Işık</b>"), ("td", "kp-sayi", "—"), ("td", "", "—"), ("td", "", "x"),
        ])

    def test_disariya_cikmaz(self):
        sayfa = list2html("a", [{"Ad" : "Ali"}])
        self.assertTrue(all(adres.startswith("data:") for adres in Tablo(sayfa).adresler))
        self.assertEqual(re.findall(r"url\((?!\"data:)[^)]*|@import[^;]*", sayfa), [])

    def test_baslik_ve_bos_liste(self):
        sayfa = list2html("bot", [], "Kullanıcılar & üyeler")
        self.assertIn("<title>bot</title>", sayfa)
        self.assertIn("<h1>Kullanıcılar &amp; üyeler</h1>", sayfa)
        self.assertIn("Kayıt yok", sayfa)
        self.assertNotIn("<script>", sayfa)


if __name__ == "__main__":
    main()
