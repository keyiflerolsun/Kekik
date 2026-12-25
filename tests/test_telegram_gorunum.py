# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.telegram.gorunum: olay satırının sütunları."""

from unittest            import TestCase, main
from Kekik.telegram      import olay_satiri
from Kekik.konsol.gunluk import CORAL, CYAN, MINT, ORANGE, RED
from rich.cells          import cell_len

ADLAR = {
    "Türkçe"        : "Çağrı Işıkgöl",
    "tam sığan"     : "Yirmi Yedi Harfli Tam Ad 27",
    "uzun"          : "Sütuna Hiç Sığmayan Çok Uzun Bir Ad",
    "emoji"         : "🚀 Yıldız 🚀",
    "ZWJ"           : "Aile 👨‍👩‍👧‍👦",
    "sınırda ZWJ"   : "Yirmi Üç Harflik Bir Ad 👨‍👩‍👧‍👦👨‍👩‍👧‍👦",
    "ten rengi"     : "Selam 👋🏽",
    "CJK"           : "山田 太郎",
    "sınırda geniş" : "a" + "山" * 16,
    "boş"           : "",
}


class OlaySatiriTesti(TestCase):
    def test_mesaj_hep_ayni_hucrede_baslar(self):
        beklenen = cell_len(olay_satiri("💬 PRIVATE", 9, "Ad", "").plain)
        for ad, kisi in ADLAR.items():
            with self.subTest(ad):
                self.assertEqual(cell_len(olay_satiri("💬 PRIVATE", 9, kisi, "/start").plain.removesuffix("/start")), beklenen)

    def test_uzun_ad_kirpilir(self):
        satir = olay_satiri("💬 PRIVATE", 9, ADLAR["uzun"], "/start").plain
        self.assertIn("Sütuna Hiç Sığmayan Çok Uz… /start", satir)
        self.assertIn("Yirmi Yedi Harfli Tam Ad 27 /start", olay_satiri("💬 PRIVATE", 9, ADLAR["tam sığan"], "/start").plain)
        self.assertNotIn("\u200d…", olay_satiri("💬 PRIVATE", 9, ADLAR["sınırda ZWJ"], "/start").plain)

    def test_tur_rengi(self):
        """Komut değerinden, düğme komuttan rengiyle ayrılır; satırın metni değişmez."""
        for metin, renkler in (
            ("/fiyat elma", [("/fiyat", f"bold {CORAL}"), ("elma", f"bold {CYAN}")]), (".id", [(".id", f"bold {CORAL}")]),
            ("🔘 elma sepete", [("🔘 elma sepete", f"bold {MINT}")]), ("⛔ elma", [("⛔ elma", f"bold {RED}")]),
            ("🔍 elma", [("🔍 elma", f"bold {ORANGE}")]), ("merhaba  dünya", [("merhaba dünya", "bold")]), ("", []),
            ("... tamam", [("... tamam", "bold")]), ("!!!", [("!!!", "bold")]),
        ):
            with self.subTest(metin):
                satir = olay_satiri("💬 PRIVATE", 9, "Ad", metin)
                bas   = len(olay_satiri("💬 PRIVATE", 9, "Ad", "").plain)
                self.assertEqual([(satir.plain[p.start : p.end], str(p.style)) for p in satir.spans if p.start >= bas and p.end > p.start], renkler)


if __name__ == "__main__":
    main()
