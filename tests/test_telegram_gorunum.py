# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.telegram.gorunum: olay satırının sütunları."""

from unittest            import TestCase, main
from unittest.mock       import patch
from Kekik.konsol        import Konsol
from Kekik.konsol.gunluk import COMMENT, CORAL, CYAN, MINT, ORANGE, RED
from Kekik.telegram      import olay_satiri, olcumlu
from rich.cells          import cell_len
import io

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

    def _bas(self, metin, sonuc=12, sure=.42):
        """Satırın 80 sütunluk terminalde basılmış hâli."""
        terminal = Konsol(file=io.StringIO(), width=80, color_system=None)
        with patch("Kekik.telegram.gorunum.konsol", terminal):
            satir = olcumlu(olay_satiri("💬 PRIVATE", 9, "Ad", metin), sonuc, sure)
        terminal.show(satir)
        return satir, terminal.file.getvalue()

    def test_olcum_sag_kenara_yaslanir(self):
        """Emoji iki hücredir: kenar karakter sayısıyla değil hücreyle tutar."""
        for metin, sonuc, sure, son in (
            ("masa", 12, .42, "12 sonuç · 420ms"), ("🔍 kitap", 0, .095, "0 sonuç · 95ms"), ("🚀🚀 山田", 1132, 1.386, "1132 sonuç · 1.39s"),
            ("a" * 14, 12, .42, "a  12 sonuç · 420ms"),
        ):
            with self.subTest(metin):
                satir, cikti = self._bas(metin, sonuc, sure)
                self.assertEqual(cell_len(cikti.removesuffix("\n")), 80)
                self.assertTrue(cikti.endswith(f"{son}\n"), cikti)
                self.assertEqual(satir.spans[-1].style, COMMENT)

    def test_sigmayan_metin_kirpilmaz(self):
        for uzunluk in (15, 60, 120):
            with self.subTest(uzunluk):
                metin    = "a" * uzunluk
                _, cikti = self._bas(metin)
                self.assertTrue(cikti.endswith(f" {metin}  12 sonuç · 420ms\n"), cikti)
                self.assertEqual(cikti.count("\n"), 1)


if __name__ == "__main__":
    main()
