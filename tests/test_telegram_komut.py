# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.telegram.komut: üyenin komutu nasıl yazabileceği ve karşılığı olmayan komuta verilen yanıt."""

from unittest             import IsolatedAsyncioTestCase, main
from unittest.mock        import AsyncMock, patch
from Kekik.telegram.komut import Komutlar
from telethon             import events
from types                import SimpleNamespace

YANIT = "Bu komutu tanımıyorum. Komutları görmek için / yazın."


class Ornek(Komutlar):
    ad   = "OrnekRobot"
    ayar = SimpleNamespace(yetkili=(1,))

    def __init__(self):
        super().__init__()
        self._adlar |= {"selam" : False, "start" : False, "duyuru" : True}

    async def log_yolla(self, event):
        pass


def mesaj(metin, gonderen=9, ozel=True):
    return SimpleNamespace(raw_text=metin, sender_id=gonderen, is_private=ozel, reply=AsyncMock())


class KomutTesti(IsolatedAsyncioTestCase):
    def test_komut_deseni(self):
        desen = Ornek().desen("yetiskin")
        for metin, deger in {
            "/yetiskin"                   : None,
            "!Yetiskin"                   : None,
            " .YETİŞKİN "                 : None,
            "/yetişkin@OrnekRobot"        : None,
            "/yetiskin@ornekrobot a b "   : "a b",
            "/yetiskin ilk\nikinci satır" : "ilk\nikinci satır",
        }.items():
            with self.subTest(metin=metin):
                self.assertEqual(desen.match(metin)[1], deger)

        for metin in ("yetiskin", "/yetiskinler", "/yetiskin@BaskaRobot", "/yetiskin@OrnekRobot2", "/yetiskin,a", "/", ""):
            with self.subTest(metin=metin):
                self.assertIsNone(desen.match(metin))

    def test_degersiz(self):
        desen = Ornek().desen("temizle", degersiz=True)
        self.assertTrue(desen.match("/temizle@OrnekRobot "))
        self.assertIsNone(desen.match("/temizle x"))

    def test_komut_deseni_event(self):
        # telethon'un kendi süzgeci: derlenmiş desen kabul edilir, eşleşme olaya yazılır
        kural = events.NewMessage(pattern=Ornek().desen("ara", "bul"))
        self.assertEqual(kural.pattern("/bul Ömer")[1], "Ömer")

    async def test_tanimsiz_komut(self):
        bot = Ornek()
        for olay, yanit in (
            (mesaj("/yok"), True),
            (mesaj("/yok@ornekrobot bir şey"), True),
            (mesaj("/selamlar"), True),
            (mesaj("/yok@OrnekRobot", ozel=False), False),
        ):
            with self.subTest(metin=olay.raw_text, ozel=olay.is_private), patch.object(bot, "log_yolla", AsyncMock()) as gunluk:
                self.assertTrue(bot.tanimsiz_mi(olay))
                await bot._tanimsiz_komut(olay)
                gunluk.assert_awaited_once_with(olay)
                self.assertEqual([cagri.args for cagri in olay.reply.await_args_list], [(YANIT,)] * yanit)

        for olay in (
            mesaj("/selam"), mesaj("/SELAM@OrnekRobot x", ozel=False), mesaj("/yok@BaskaRobot"), mesaj("/yok", ozel=False), mesaj("yok"),
            mesaj(".yok"), mesaj("/"), mesaj("/usr/bin"), mesaj("/yok", gonderen=1)
        ):
            with self.subTest(metin=olay.raw_text, ozel=olay.is_private):
                self.assertFalse(bot.tanimsiz_mi(olay))

    def test_kayitli_mi(self):
        """Yetkilinin yanıtı ancak kayıtlı komutsa üyeye gitmez: "/duyurular" düz yazıdır."""
        bot = Ornek()
        for metin, beklenen in {"/duyuru" : True, ".SELAM@OrnekRobot" : True, "/duyurular" : False, "duyuru" : False, "" : False}.items():
            with self.subTest(metin=metin):
                self.assertIs(bot.kayitli_mi(metin), beklenen)

    def test_komut_mu(self):
        bot      = Ornek()
        komutlar = {
            "!selam"          : True,
            "!duyuru"         : True,
            "/yok"            : True,
            "/yok@OrnekRobot" : True,
            "/yok@BaskaRobot" : False,
            "selam"           : False,
            ".yok"            : False,
            ""                : False
        }
        for metin, beklenen in komutlar.items():
            with self.subTest(metin=metin):
                self.assertIs(bot.komut_mu(metin), beklenen)


if __name__ == "__main__":
    main()
