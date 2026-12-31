# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.Sifreleme: paketlenmiş ve şifrelenmiş JS çıktısı aslına çözülür."""

from Kekik.Sifreleme import AESManager, CryptoJS, HexCodec, Packer, StreamDecoder, StringCodec
from unittest        import TestCase, main
import re


def paketle(kaynak: str, taban: int = 62) -> str:
    """Dean Edwards paketleyicisi: her ASCII sözcük sembol tablosundaki sırasının koduyla yer değiştirir."""
    sozcukler = list(dict.fromkeys(re.findall(r"\w+", kaynak, re.ASCII)))
    govde     = re.sub(r"\w+", lambda m: Packer.encode(sozcukler.index(m[0]), taban), kaynak, flags=re.ASCII).replace("'", r"\'")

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


class SifrelemeTesti(TestCase):
    # CryptoJS'in "parola" ile ürettiği çıktı: biçim değişirse sitelerin verisi çözülmez
    def test_cryptojs(self):
        key, iv = CryptoJS.evp_kdf(b"parola", b"12345678")
        self.assertEqual((key.hex(), iv.hex()), ("87247ef567eb231bd874165e8215a1cf4cefce371525ccecba1dfd35c634d5c1", "3bff6000bcf8a3a62733b73f8bddb065"))
        self.assertEqual(CryptoJS.decrypt("parola", "U2FsdGVkX18xMjM0NTY3OOMC1ZRqB49h9gG9vSVt15Y="), "Çilek 🍓")
        for metin in ("", "a" * 16, "Çilek 🍓"):
            self.assertEqual(CryptoJS.decrypt("ş", CryptoJS.encrypt("ş", metin)), metin)
            self.assertEqual(AESManager.decrypt(AESManager.encrypt(metin, "ş"), "ş"), metin)

    def test_kodlama(self):
        self.assertEqual([StringCodec.encode("Ali"), StringCodec.decode("DJkc")], ["DJkc", "Ali"])
        self.assertEqual([HexCodec.encode("Aş"), HexCodec.decode(r"\X41\xc5\x9f"), HexCodec.decode("düz")], [r"\x41\xc5\x9f", "Aş", r"d\xfcz"])

    def test_stream(self):
        # İşlem sırası koddan okunur: ters çevir, sonra iki kez Base64
        sifreli = StringCodec.btoa(StringCodec.btoa("https://ornek.com/a.m3u8"))[::-1]
        islev   = "function dc(value_parts){let v=value_parts.join('');v=v.split('').reverse().join('');v=atob(atob(v));return v}"
        script  = f"{islev}var s=dc(['{sifreli[:9]}','{sifreli[9:]}']);"
        self.assertEqual(StreamDecoder.extract_stream_url(script), "https://ornek.com/a.m3u8")
        with self.assertRaises(ValueError):
            StreamDecoder("var a;")


if __name__ == "__main__":
    main()
