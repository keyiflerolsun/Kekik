# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.telegram.gorunum: olay satırının sütunları."""

from unittest            import TestCase, main
from Kekik.telegram      import olay_satiri
from Kekik.konsol.gunluk import CORAL, CYAN, MINT, ORANGE, RED
from rich.cells          import cell_len

ADLAR = {
    "Türkçe"        : "Çağrı Işıkgöl",
    "tam sığan"     : "On Yedi Harfli Ad",
    "uzun"          : "Sütuna Hiç Sığmayan Çok Uzun Bir Ad",
    "emoji"         : "🚀 Yıldız 🚀",
    "ZWJ"           : "Aile 👨‍👩‍👧‍👦",
    "sınırda ZWJ"   : "On Üç Harf Ad 👨‍👩‍👧‍👦👨‍👩‍👧‍👦",
    "ten rengi"     : "Selam 👋🏽",
    "CJK"           : "山田 太郎",
    "sınırda geniş" : "a" + "山" * 10,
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
        self.assertIn("Sütuna Hiç Sığma…  /start", satir)
        self.assertIn("On Yedi Harfli Ad  /start", olay_satiri("💬 PRIVATE", 9, ADLAR["tam sığan"], "/start").plain)
        self.assertNotIn("\u200d…", olay_satiri("💬 PRIVATE", 9, ADLAR["sınırda ZWJ"], "/start").plain)

    def test_sohbet_simgeyle_adi_sonda(self):
        """Türün adı yazılmaz, simgesi yeter; grubun ya da kanalın adı mesajın ardındadır, hizayı bozmaz."""
        beklenen = cell_len(olay_satiri("💬 PRIVATE", 9, "Ad", "").plain)
        for sohbet, simge, son in (
            ("💬 PRIVATE", "💬", "/start"), ("👤 KİŞİ", "👤", "/start"), ("🤖 BOT", "🤖", "/start"), ("👥 GRUP", "👥", "/start"), ("📢 KANAL", "📢", "/start"),
            ("🔍 INLINE", "🔍", "/start"), ("👥 @ornek_grup", "👥", "/start  · @ornek_grup"), ("📢 Uzun Kanal Adı", "📢", "/start  · Uzun Kanal Adı"),
        ):
            with self.subTest(sohbet):
                satir = olay_satiri(sohbet, 9, "Ad", "/start").plain
                self.assertTrue(satir.startswith(f"» {simge}  9 "))
                self.assertTrue(satir.endswith(f"  {son}"))
                self.assertEqual(cell_len(satir.removesuffix(son)), beklenen)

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
