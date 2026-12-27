# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.telegram.Bot'un günlüğü: LOG_ID iletisi yanıtı bekletmez, kapanışta yitmez; hatanın ayrıntısı üyeye gitmez."""

from unittest                import main
from unittest.mock           import AsyncMock, MagicMock, patch
from telethon                import events
from telethon.tl             import types
from types                   import SimpleNamespace
from dataclasses             import replace
from functools               import partial
from time                    import monotonic
from tests.test_telegram_bot import BotKurulumu, mesaj
import asyncio, os, signal


class GunlukTesti(BotKurulumu):
    async def test_hata_karti(self):
        bot   = self.bot()
        hedef = MagicMock(chat_id=9, edit=AsyncMock(), client=MagicMock(send_message=AsyncMock()))
        await bot.hata_log(KeyError("gizli"), hedef)
        await asyncio.gather(*bot._gunlukler)
        hedef.edit.assert_awaited_once_with("⚠️ Bir sorun oluştu. Birkaç dakika sonra yeniden deneyin.")
        self.assertIn("gizli", hedef.client.send_message.await_args.args[1])

        yonetici = MagicMock(chat_id=bot.ayar.yetkili[0], edit=AsyncMock(), client=MagicMock(send_message=AsyncMock()))
        await bot.hata_log(KeyError("gizli"), yonetici)
        self.assertIn("gizli", yonetici.edit.await_args.args[0])
        yonetici.client.send_message.assert_not_called()

    async def test_log_yolla(self):
        bot  = self.bot()
        olay = mesaj("/selam")
        await bot.log_yolla(olay)
        await asyncio.wait(bot._gunlukler)
        bot.db.ekle.assert_awaited_once_with(9, "@kisi", "Kişi")
        hedef, metin = olay.client.send_message.await_args.args
        self.assertEqual(hedef, -100123)
        self.assertEqual(metin, "👤 @kisi\n🆔 `9`\n💬 PRIVATE\n📝 `/selam`")

    async def test_dugme_ve_grup_iletisi(self):
        """Okunamayan grup da özel sohbet sayılmaz."""
        bot, olay       = self.bot(), mesaj("")
        olay.data       = b"urun:12"
        olay.is_private = False
        for chat, sohbet in (
            (RuntimeError("erişim yok"), "👥 GRUP"),
            (None, "👥 GRUP"),
            (SimpleNamespace(username="ornek_grup", title="Örnek"), "👥 @ornek_grup"),
            (SimpleNamespace(username=None, title="Örnek"), "👥 Örnek"),
            (SimpleNamespace(username="ornek_kanal", title="Örnek", broadcast=True), "📢 @ornek_kanal"),
            (SimpleNamespace(username=None, title="Örnek", broadcast=True), "📢 Örnek"),
            (SimpleNamespace(username=None, title=None), "👥 GRUP"),
        ):
            with self.subTest(sohbet):
                olay.get_chat = AsyncMock(side_effect=[chat])
                await bot.log_yolla(olay)
                await asyncio.wait(bot._gunlukler)
                self.assertEqual(olay.client.send_message.await_args.args[1], f"👤 @kisi\n🆔 `9`\n{sohbet}\n🔘 `urun:12`")

    def _calisan_bot(self, kapat):
        """Bağlantısı sahte bot: `kapat` çalışırken beklenir, dönünce bot kapanır."""
        bot, sira                         = self.bot(), []
        bot.client.start                  = AsyncMock()
        bot.client.get_me                 = AsyncMock(return_value=SimpleNamespace(id=3, username="ornek_bot"))
        bot.client.disconnect             = AsyncMock(side_effect=lambda: sira.append("kopar"))
        bot.client.run_until_disconnected = AsyncMock(wraps=partial(kapat, bot, sira))
        return bot, sira

    async def test_yavas_gunluk_yaniti_bekletmez(self):
        bot, olay, acik = self.bot(), mesaj("/selam"), asyncio.Event()

        async def yavas(*_):
            await acik.wait()

        olay.client.send_message.side_effect = yavas
        async with asyncio.timeout(1):
            await bot.log_yolla(olay)
        await asyncio.sleep(0)
        olay.client.send_message.assert_awaited_once()   # gönderim başladı, sürüyor
        self.assertEqual(len(bot._gunlukler), 1)
        acik.set()
        await asyncio.wait(bot._gunlukler)
        self.assertEqual(bot._gunlukler, set())

    async def test_gunluk_hatasi_konsola_yazilir(self):
        bot, olay                             = self.bot(), mesaj("/selam")
        olay.client.send_message.side_effect = ConnectionError("kapalı")
        with patch("Kekik.telegram.gunluk.konsol.log") as yaz:
            await bot.log_yolla(olay)
            await asyncio.wait(bot._gunlukler)
        self.assertEqual(yaz.call_args.args[:2], ("Günlük iletisi gönderilemedi", {"hata" : "ConnectionError: kapalı"}))

    async def test_kapanista_bekleyen_gunluk_gider(self):
        """Durdurma sinyali: bağlantı günlük iletisi gittikten sonra kopar."""
        async def sinyal(bot, sira):
            async def ilet(*_):
                await asyncio.sleep(.05)
                sira.append("günlük")

            olay                                 = mesaj("/selam")
            olay.client.send_message.side_effect = ilet
            await bot.log_yolla(olay)
            koptu                             = asyncio.Event()
            bot.client.disconnect.side_effect = lambda: (sira.append("kopar"), koptu.set())
            os.kill(os.getpid(), signal.SIGTERM)
            await koptu.wait()

        bot, sira = self._calisan_bot(sinyal)
        await bot._calis()
        self.assertEqual(sira[:2], ["günlük", "kopar"])

    async def test_kapanis_takilan_gunlugu_bir_kez_bekler(self):
        """Durdurma sinyali ve ardından gelen bağlantı kopması tek kapanıştır: takılan ileti bir kez beklenir, bağlantı bir kez kapatılır."""
        async def yavas(*_):
            await asyncio.sleep(60)

        async def sinyal(bot, sira):
            koptu                                = asyncio.Event()
            bot.client.disconnect.side_effect    = lambda: (sira.append("kopar"), koptu.set())
            olay                                 = mesaj("/selam")
            olay.client.send_message.side_effect = yavas
            await bot.log_yolla(olay)
            os.kill(os.getpid(), signal.SIGTERM)
            await koptu.wait()

        bot, sira = self._calisan_bot(sinyal)
        with patch("Kekik.telegram.bot.GUNLUK_BEKLEME", 1), patch("Kekik.telegram.gunluk.konsol.log") as yaz:
            basla = monotonic()
            await bot._calis()
            sure  = monotonic() - basla
        self.assertLess(sure, 2)
        self.assertEqual([cagri.args[1] for cagri in yaz.call_args_list if cagri.args[0] == "Günlük iletileri gönderilemeden kapandı"], [{"kalan" : 1}])
        self.assertEqual((sira, bot._gunlukler), (["kopar"], set()))

    def _arama(self, metin="kitap", uye=9, tur=None, offset=""):
        olay            = MagicMock(spec=events.InlineQuery.Event, text=metin, offset=offset, sender_id=uye, is_private=True)
        olay.query      = SimpleNamespace(peer_type=tur)
        olay.get_sender = AsyncMock(return_value=SimpleNamespace(id=uye, username="kisi", first_name="Kişi", last_name=None, bot=False, is_self=False))
        olay.get_chat   = AsyncMock(return_value=None)
        olay.client     = self.istemci
        return olay

    async def test_inline_sohbet_turu(self):
        bot, self.istemci = self.bot(), MagicMock(send_message=AsyncMock())
        for tur, sohbet in (
            (types.InlineQueryPeerTypeSameBotPM(), "💬 PRIVATE"),
            (types.InlineQueryPeerTypePM(), "👤 KİŞİ"),
            (types.InlineQueryPeerTypeBotPM(), "🤖 BOT"),
            (types.InlineQueryPeerTypeChat(), "👥 GRUP"),
            (types.InlineQueryPeerTypeMegagroup(), "👥 GRUP"),
            (types.InlineQueryPeerTypeBroadcast(), "📢 KANAL"),
            (None, "🔍 INLINE"),
        ):
            with self.subTest(sohbet), patch("Kekik.telegram.gunluk.konsol.log") as yaz:
                await bot.log_yolla(self._arama(tur=tur))
                self.assertEqual(yaz.call_args.args, ("🔍 kitap", {"kişi" : "@kisi", "id" : "9", "sohbet" : sohbet}))
        bot.db.ekle.assert_not_awaited()

    async def test_inline_son_hali_gider(self):
        """Her tuş konsola, üyenin durduğunda kalan son hâli LOG_ID'ye yazılır; üyeler birbirinin aramasını silmez."""
        bot, self.istemci = self.bot(), MagicMock(send_message=AsyncMock())
        grup              = types.InlineQueryPeerTypeMegagroup()
        with patch("Kekik.telegram.gunluk.ARAMA_BEKLEME", .05), patch("Kekik.telegram.gunluk.konsol.log") as yaz:
            for olay in (
                self._arama(""), self._arama("ki"), self._arama("masa", uye=8), self._arama("kitap", tur=grup),
                self._arama("kitap", offset="50"), self._arama(" ")
            ):
                await bot.log_yolla(olay)
            self.istemci.send_message.assert_not_awaited()
            await asyncio.wait(bot._gunlukler)
            await bot.log_yolla(self._arama("defter"))
            await asyncio.wait(bot._gunlukler)
        # Yavaş makinede asyncio'nun kendi uyarısı da konsola düşer; yalnız sorgu satırları sayılır.
        self.assertEqual(sum(cagri.args[0].startswith("🔍") for cagri in yaz.call_args_list), 7)
        self.assertEqual([cagri.args[1] for cagri in self.istemci.send_message.await_args_list], [
            "👤 @kisi\n🆔 `8`\n🔍 INLINE\n🔍 `masa`",
            "👤 @kisi\n🆔 `9`\n👥 GRUP\n🔍 `kitap`",
            "👤 @kisi\n🆔 `9`\n🔍 INLINE\n🔍 `defter`",
        ])
        self.assertEqual((bot._aramalar, bot._gunlukler), ({}, set()))

    async def test_inline_log_kanali_yoksa_beklemez(self):
        bot, self.istemci = self.bot(), MagicMock(send_message=AsyncMock())
        bot.ayar          = replace(bot.ayar, log_id=None)
        await bot.log_yolla(self._arama())
        self.assertEqual((bot._aramalar, bot._gunlukler), ({}, set()))

    def _satirlar(self, yaz):
        return [
            (cagri.args[0], cagri.args[1].get("sonuç"), "süre_sn" in cagri.args[1])
            for cagri in yaz.call_args_list
            if "sohbet" in (cagri.args[1:] or [{}])[0]
        ]

    async def test_sonuc_aramanin_satirina_yazilir(self):
        """Bildirilen sonuç kendi aramasının satırına girer, arama tek satır kalır; bildirilmeyen arama süre dolunca sonuçsuz yazılır."""
        bot, self.istemci = self.bot(girdi_gunlugu=True, sonuc_gunlugu=True), MagicMock(send_message=AsyncMock())
        yazi              = mesaj("masa")
        yazi.chat_id, yazi.id, yazi.is_reply = 9, 1, False
        yazi.message.via_bot_id = yazi.message.fwd_from = None
        yazi.__class__    = events.NewMessage.Event
        ilk, son          = self._arama("kit"), self._arama("kitap")
        with (
            patch("Kekik.telegram.gunluk.SONUC_BEKLEME", .05),
            patch("Kekik.telegram.gunluk.ARAMA_BEKLEME", .01),
            patch("Kekik.telegram.gunluk.konsol.log") as yaz,
        ):
            for olay in (yazi, ilk, son):
                await bot.log_yolla(olay)
            bot.sonuc(son, 0)
            bot.sonuc(yazi, 12)
            bot.sonuc(yazi, 13)
            await asyncio.wait(bot._gunlukler)
        self.assertGreaterEqual(min(cagri.args[1].get("süre_sn", 0) for cagri in yaz.call_args_list if len(cagri.args) > 1), 0)
        self.assertCountEqual(self._satirlar(yaz), [("🔍 kitap", 0, True), ("masa", 12, True), ("🔍 kit", None, False)])
        self.assertEqual(bot._sonuclar, {})

    async def test_sonuc_gunlugu_kapaliyken_satir_beklemez(self):
        bot, self.istemci = self.bot(), MagicMock(send_message=AsyncMock())
        arama             = self._arama()
        with patch("Kekik.telegram.gunluk.konsol.log") as yaz:
            await bot.log_yolla(arama)
            bot.sonuc(arama, 3)
            self.assertEqual(self._satirlar(yaz), [("🔍 kitap", None, False)])

    async def test_kapanis_sonuc_beklemez(self):
        async def kapat(bot, sira):
            await bot.log_yolla(self._arama())

        bot, sira      = self._calisan_bot(kapat)
        bot._sonuclu   = True
        self.istemci   = MagicMock(send_message=AsyncMock())
        basla          = monotonic()
        with patch("Kekik.telegram.gunluk.konsol.log") as yaz:
            await bot._calis()
        self.assertLess(monotonic() - basla, 1)
        self.assertEqual(self._satirlar(yaz), [("🔍 kitap", None, False)])

    async def test_kapanista_bekleyen_arama_gider(self):
        async def kapat(bot, sira):
            await bot.log_yolla(self._arama())

        bot, sira    = self._calisan_bot(kapat)
        self.istemci = MagicMock(send_message=AsyncMock(side_effect=lambda *_: sira.append("günlük")))
        basla        = monotonic()
        await bot._calis()
        self.assertLess(monotonic() - basla, 1)
        self.assertEqual(sira, ["günlük", "kopar"])


if __name__ == "__main__":
    main()
