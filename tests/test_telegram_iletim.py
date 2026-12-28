# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.telegram.iletim: kopyada üye görünmese de yanıtın gideceği üye bulunur, bot yeniden açılınca da."""

from unittest                import IsolatedAsyncioTestCase, main
from unittest.mock           import AsyncMock
from Kekik.telegram          import MongoUyeDB, TinyUyeDB
from telethon.errors         import PeerIdInvalidError
from types                   import SimpleNamespace
from tests.test_telegram_bot import BotKurulumu, mesaj

GORUNEN = {
    "üyenin kendi mesajı" : (SimpleNamespace(sender_id=9), 0),
    "başkasının mesajı"   : (SimpleNamespace(sender_id=77), 1),
    "kanal gönderisi"     : (SimpleNamespace(sender_id=None), 1),
    "kopya sayılmayan"    : (None, 1),
}


class IletimTesti(BotKurulumu):
    async def test_yanit_iletene_gider(self):
        bot     = self.bot()
        yetkili = bot.ayar.yetkili[0]
        bot.db  = TinyUyeDB("uye.json", "OrnekDB")
        for no, (ad, (gorunen, kayit)) in enumerate(GORUNEN.items(), start=100):
            with self.subTest(ad):
                olay                         = mesaj("selam")
                kopya                        = SimpleNamespace(id=no, forward=gorunen)
                olay.client.forward_messages = AsyncMock(return_value=kopya)
                once                         = len(bot.db.db.table("iletiler"))
                await bot.yetkiliye_ilet(olay)
                self.assertEqual(
                    [cagri.args for cagri in olay.client.forward_messages.await_args_list],
                    [(kimlik, olay.message) for kimlik in bot.ayar.yetkili]
                )
                self.assertEqual(len(bot.db.db.table("iletiler")) - once, kayit * len(bot.ayar.yetkili))
                bot.db.db.close()
                bot.db = TinyUyeDB("uye.json", "OrnekDB")
                self.assertEqual(await bot.ileten_uye(yetkili, kopya), 9)

        self.assertEqual(await bot.db.tum_uyeler(), {})

    async def test_kaydi_olmayan_kopya(self):
        bot    = self.bot()
        bot.db = TinyUyeDB("uye.json", "OrnekDB")
        for gorunen, beklenen in ((SimpleNamespace(sender_id=77), 77), (SimpleNamespace(sender_id=None), None), (None, None)):
            with self.subTest(beklenen):
                self.assertEqual(await bot.ileten_uye(1, SimpleNamespace(id=5, forward=gorunen)), beklenen)

    async def test_ulasilamayan_yetkili(self):
        bot                          = self.bot()
        olay                         = mesaj("selam")
        olay.client.forward_messages = AsyncMock(side_effect=PeerIdInvalidError(None))
        await bot.yetkiliye_ilet(olay)
        self.assertEqual(olay.client.forward_messages.await_count, len(bot.ayar.yetkili))


class MongoTesti(IsolatedAsyncioTestCase):
    async def test_ayni_sozlesme(self):
        kayitlar    = []
        db          = MongoUyeDB("mongodb://127.0.0.1:1", "OrnekRobot")
        db.iletiler = SimpleNamespace(
            insert_one = AsyncMock(side_effect=kayitlar.append),
            find_one   = AsyncMock(side_effect=lambda sorgu, _: next((kayit for kayit in kayitlar if sorgu.items() <= kayit.items()), None))
        )
        await db.ileti_ekle(1, 100, 9)
        self.assertEqual([await db.ileten_ver(*anahtar) for anahtar in ((1, 100), (1, 101), (2, 100))], [9, None, None])


if __name__ == "__main__":
    main()
