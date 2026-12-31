# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.konsol: sağ kenara yaslı not, terminal öykünücüsünün ekranında. Konsol kendi genişliğini 80 sanır, pencere başka genişliktedir."""

from unittest      import TestCase, main
from Kekik.konsol  import Konsol
from rich.text     import Text
from tempfile      import TemporaryDirectory
from pathlib       import Path
from unittest.mock import patch
import io, json, pyte

NOT = "12 sonuç · 420ms"


def bas(metin, on="", **ayar):
    konsol = Konsol(file=io.StringIO(), width=80, **ayar)
    konsol.log("arama", {"sonuç" : 12}, prepared=Text(metin), note=NOT)

    return on + konsol.file.getvalue()


def ekran(cikti, genislik):
    pencere = pyte.Screen(genislik, 12)
    pyte.Stream(pencere).feed(cikti.replace("\n", "\r\n"))

    return pencere


class KenarTesti(TestCase):
    def test_not_pencerenin_kenarinda(self):
        """Uzun metin kırpılmaz ve notun altında kalmaz: yer yoksa not alt satırın kenarına iner."""
        for genislik in (90, 120, 169):
            for on in ("", "ornekbot  | "):
                bos = genislik - len(on) - len("[00:00:00] ") - len(NOT) - 2
                for metin, satir in (("masa", 0), ("🚀🚀 山田", 0), ("a" * bos, 0), ("a" * (bos + 1), 1), ("a" * (bos + len(NOT) + 2), 1), ("a" * 2 * genislik, 2)):
                    with self.subTest(genislik=genislik, on=on, metin=metin[:8], boy=len(metin)):
                        pencere = ekran(bas(metin, on, force_terminal=True, color_system="truecolor"), genislik)
                        self.assertTrue(pencere.display[satir].endswith(NOT), pencere.display)
                        self.assertIn(metin.replace(" ", ""), "".join(pencere.display[: satir + 1]).replace(" ", ""))
                        self.assertEqual(pencere.cursor.y, satir + 1)

    def test_renksiz_cikti(self):
        for ayar in ({}, {"force_terminal" : True, "color_system" : None}, {"force_terminal" : True, "no_color" : True, "color_system" : "truecolor"}):
            with self.subTest(ayar):
                cikti = bas("masa", **ayar)
                self.assertTrue(cikti.rstrip("\n").removesuffix("\x1b[0m").endswith(f"masa  {NOT}"), repr(cikti))
                self.assertNotIn("\x1b[999C", cikti)

    def test_dosya_kaydi(self):
        with TemporaryDirectory() as klasor, patch.dict("os.environ", {"KEKIK_LOG_DIR" : klasor}):
            bas("masa", force_terminal=True, color_system="truecolor")
            duz, satir = (Path(klasor, ad).read_text(encoding="utf-8") for ad in ("konsol.log", "konsol.jsonl"))

        self.assertTrue(duz.endswith(f"masa  {NOT}\n"), repr(duz))
        self.assertEqual((json.loads(satir)["text"], json.loads(satir)["alanlar"]), (f"masa  {NOT}", {"sonuç" : 12}))
        self.assertNotIn("\x1b", duz + satir)


if __name__ == "__main__":
    main()
