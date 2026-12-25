# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.Sifreleme.Packer: JS paketleyicisinin çıktısı aslına çözülür."""

from Kekik.Sifreleme import Packer
from unittest        import TestCase, main
import re

RAKAMLAR = Packer.ALPHABET[62]


def kod(sayi: int, taban: int) -> str:
    return (kod(sayi // taban, taban) if sayi >= taban else "") + RAKAMLAR[sayi % taban]


def paketle(kaynak: str, taban: int = 62) -> str:
    """Dean Edwards paketleyicisi: her ASCII sözcük sembol tablosundaki sırasının koduyla yer değiştirir."""
    sozcukler = list(dict.fromkeys(re.findall(r"\w+", kaynak, re.ASCII)))
    govde     = re.sub(r"\w+", lambda m: kod(sozcukler.index(m[0]), taban), kaynak, flags=re.ASCII).replace("'", r"\'")
    return f"eval(function(p,a,c,k,e,d){{while(c--){{}}return p}}('{govde}',{taban},{len(sozcukler)},'{'|'.join(sozcukler)}'.split('|'),0,{{}}))"


class PackerTesti(TestCase):
    def test_turkce_metin_bozulmaz(self):
        kaynak = 'jwplayer("p").setup({tracks:[{file:"/a.vtt",label:"Türkçe Altyazı"},{file:"/b.vtt",label:"İngilizce Çeviri"}]});'
        for taban in (36, 62):
            with self.subTest(taban=taban):
                self.assertEqual(Packer.unpack(paketle(kaynak, taban)), kaynak)

    def test_cok_sozcuk(self):
        kaynak = ";".join(f"var degisken{i}=islev{i}(a_{i})" for i in range(60))
        self.assertEqual(Packer.unpack(paketle(kaynak)), kaynak)

    def test_paketsiz_metin_reddedilir(self):
        self.assertFalse(Packer.detect_packed("var a = 1;"))
        for metin in ("var a = 1;", "x('a',62,1,'b'.split('|')", "'.split('|')"):
            with self.subTest(metin=metin), self.assertRaises(ValueError):
                Packer.unpack(metin)


if __name__ == "__main__":
    main()
