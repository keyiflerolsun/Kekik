# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.telegram.akis: dekoratörle kaydedilen işleyicinin geçtiği yol. Olaylar sahte, süzgeç ve dağıtım telethon'un kendisinin."""

from unittest              import IsolatedAsyncioTestCase, main
from unittest.mock         import AsyncMock, MagicMock, patch
from telethon              import events
from telethon.errors       import MessageNotModifiedError
from Kekik.telegram        import HATA_KARTI
from Kekik.telegram.deneme import DenemeBotu, arama, dugme, mesaj
from dataclasses           import replace
import asyncio


class AkisTesti(IsolatedAsyncioTestCase):
    def kur(self, **kwargs):
        bot               = DenemeBotu("OrnekRobot", yetkili=(7,), **kwargs)
        bot._gunluge_ilet = AsyncMock()

        return bot

    async def test_kosullar(self):
        bot, gelen = self.kur(), []

        @bot.komut("ara", "bul", ozel=True)
        async def ara(event):
            gelen.append(event.pattern_match[1])

        @bot.komut("temizle", yetkili=True, degersiz=True)
        async def temizle(event):
            gelen.append("temizle")

        @bot.komut("sor", suzgec=lambda event: event.is_reply)
        async def sor(event):
            gelen.append("sor")

        yanit          = mesaj("/sor", ozel=False)
        yanit.is_reply = True
        duz            = mesaj("/sor")
        duz.is_reply   = False
        for olay, kosan in (
            (mesaj("/bul Ömer"), ["ara"]),
            (mesaj("/ara", ozel=False), []),
            (mesaj("/temizle", uye=7), ["temizle"]),
            (mesaj("/temizle x", uye=7), []),
            (yanit, ["sor"]),
            (duz, []),
        ):
            with self.subTest(metin=olay.raw_text, ozel=olay.is_private):
                self.assertEqual(await bot.dagit(olay), kosan)

        self.assertEqual(gelen, ["Ömer", "temizle", "sor"])

    async def test_yetkisiz_ne_kosar_ne_yazilir(self):
        bot, govde = self.kur(), AsyncMock(__name__="kapat")
        bot.komut("kapat", yetkili=True)(govde)
        await bot.dagit(mesaj("/kapat"))
        govde.assert_not_awaited()
        bot.log_yolla.assert_not_awaited()

    async def test_yetkisize_yanit(self):
        bot, govde = self.kur(), AsyncMock(__name__="panel")
        bot.komut("panel", yetkili="⛔️ Yalnız yöneticiler")(govde)
        olay = mesaj("/panel")
        await bot.dagit(olay)
        olay.reply.assert_awaited_once_with("⛔️ Yalnız yöneticiler")
        govde.assert_not_awaited()
        self.assertEqual(bot.komutlar, [])
        await bot.dagit(mesaj("/panel", uye=7))
        govde.assert_awaited_once()

    async def test_bot_kendi_mesajini_komut_saymaz(self):
        bot = self.kur()
        bot.komut("ping")(AsyncMock(__name__="ping"))
        self.assertEqual(await bot.dagit(mesaj("/ping", ileti={"out" : True})), [])

    async def test_sira(self):
        """Üye olmayanın komutu günlüğe düşer, gövde koşmaz."""
        bot, sira        = self.kur(), []
        bot.log_yolla    = AsyncMock(side_effect=lambda _: sira.append("günlük"))
        bot.grup_kontrol = AsyncMock(side_effect=lambda _: sira.append("kanal") or len(sira) > 2)
        bot.komut("ping", kanal=True)(AsyncMock(__name__="ping", side_effect=lambda _: sira.append("gövde")))
        await bot.dagit(mesaj("/ping"))
        self.assertEqual(sira, ["günlük", "kanal"])
        await bot.dagit(mesaj("/ping"))
        self.assertEqual(sira[2:], ["günlük", "kanal", "gövde"])

    async def test_gunluk(self):
        bot = self.kur()
        bot.olay(events.NewMessage())(AsyncMock(__name__="sessiz"))
        await bot.dagit(mesaj("selam"))
        bot.log_yolla.assert_not_awaited()
        bot.olay(events.NewMessage(), gunluk=True)(AsyncMock(__name__="yazan"))
        await bot.dagit(mesaj("selam"))
        bot.log_yolla.assert_awaited_once()

    async def test_dugme(self):
        bot, gelen = self.kur(), []

        @bot.dugme("yardim")
        async def yardim(event):
            gelen.append("yardim")

        @bot.dugme(desen="^sil:(.+)$", yetkili=True)
        async def sil(event):
            gelen.append(event.pattern_match[1])

        for veri, gonderen in (("yardim", 9), ("yardimci", 9), ("sil:3", 9), ("sil:3", 7)):
            olay = MagicMock(
                spec      = events.CallbackQuery.Event,
                data      = veri.encode(),
                query     = MagicMock(data=veri.encode()),
                sender_id = gonderen,
                chat_id   = 1,
                answer    = AsyncMock()
            )
            await bot.dagit(olay)
            self.assertEqual(olay.answer.await_count, int((veri, gonderen) == ("sil:3", 9)))

        self.assertEqual(gelen, ["yardim", b"3"])
        for kosul in ({}, {"veri" : "a", "desen" : "b"}):
            with self.assertRaises(ValueError):
                bot.dugme(**kosul)

    async def dusur(self, bot, olay, kayit, bekle=False):
        async def dusen(event):
            if bekle:
                await bot.bekle(event)

            raise ValueError("gizli")

        kayit(dusen)
        with patch("Kekik.telegram.akis.konsol.log") as gunluk:
            await bot.dagit(olay)

        self.assertEqual((gunluk.call_args.args, str(gunluk.call_args.kwargs["error"])), (("İşleyici hatası", {"işleyici" : "dusen"}), "gizli"))

    async def test_hata_karti(self):
        """Hatanın kendisi üyeye yazılmaz; yetkili görür."""
        bot = self.kur()
        for gonderen, beklenen in ((9, HATA_KARTI), (7, "⚠️ **Hata Var !**\n\n🚨 `ValueError`\n\n🔖 __gizli__")):
            olay         = mesaj("/dus", uye=gonderen)
            olay.chat_id = gonderen
            bot._kayitlar.clear()
            await self.dusur(bot, olay, bot.komut("dus"))
            olay.reply.assert_awaited_once_with(beklenen)

    async def test_hata_bekleme_mesajina_yazilir(self):
        """Olayda kart yalnız bekleme mesajına yazılır, sohbete yeni mesaj gitmez. `hata_karti` kapalıyken de öyledir."""
        for kart in (True, False):
            bot         = self.kur(hata_karti=kart)
            olay, bekle = mesaj("selam"), AsyncMock()
            olay.reply  = AsyncMock(return_value=bekle)
            await self.dusur(bot, olay, bot.olay(events.NewMessage()), bekle=True)
            olay.reply.assert_awaited_once_with("⌛️")
            bekle.edit.assert_awaited_once_with(HATA_KARTI)

    async def test_beklet(self):
        """Düğme bekleme yazısını kendi mesajına koyar: kart uyarı penceresine değil o mesaja yazılır."""
        bot, basma = self.kur(), dugme("yenile", edit=AsyncMock())

        async def yenile(event):
            await bot.beklet(event).edit("⌛️")
            raise ValueError("gizli")

        bot.dugme("yenile")(yenile)
        with patch("Kekik.telegram.akis.konsol.log"):
            await bot.dagit(basma)

        self.assertEqual([cagri.args[0] for cagri in basma.edit.await_args_list], ["⌛️", HATA_KARTI])
        basma.answer.assert_not_awaited()

    async def test_hata_kanali(self):
        """Olayları LOG_ID'ye yazmayan bot hatayı yine kanala yollar; yetkilinin kendi hatası gitmez."""
        bot             = DenemeBotu(yetkili=(7,))
        bot.hata_kanali = -100
        bot.client      = AsyncMock()
        for uye, giden in ((9, 1), (7, 1)):
            bot._kayitlar.clear()
            await self.dusur(bot, mesaj("/dus", uye=uye), bot.komut("dus"))
            await asyncio.gather(*bot._gunlukler)
            self.assertEqual(bot.client.send_message.await_count, giden)

        self.assertEqual(bot.client.send_message.await_args.args[0], -100)

    async def test_hata_sessiz(self):
        bot, kapali = self.kur(), self.kur(hata_karti=False)
        for bot, kayit in ((bot, bot.olay(events.NewMessage())), (kapali, kapali.komut("dus"))):
            olay = mesaj("/dus")
            await self.dusur(bot, olay, kayit)
            olay.reply.assert_not_awaited()

    async def test_yanitli_olay(self):
        """Üyeye yanıt veren olay düşünce: mesajda kart, satır içi aramada listenin üstünde kısa yazı."""
        bot   = self.kur()
        olay  = mesaj("kitap adı")
        sorgu = arama("kitap")
        await self.dusur(bot, olay, bot.olay(events.NewMessage(), yanitli=True))
        olay.reply.assert_awaited_once_with(HATA_KARTI)
        bot._kayitlar.clear()
        await self.dusur(bot, sorgu, bot.olay(events.InlineQuery(), yanitli=True))
        sorgu.answer.assert_awaited_once_with([], switch_pm="❌ Bir Hata Oluştu", switch_pm_param="hata", cache_time=0)

    async def test_bekleme_sonraki_isleyiciye_gecmez(self):
        bot, olay, bekle = self.kur(), mesaj("/dus"), AsyncMock()
        olay.reply       = AsyncMock(return_value=bekle)

        @bot.komut("dus")
        async def ilk(event):
            await bot.bekle(event)

        await self.dusur(bot, olay, bot.komut("dus"))
        bekle.edit.assert_not_awaited()

    async def test_degismeyen_mesaj_hata_degil(self):
        """Düğmeye ikinci basış: uyarı açılmaz, günlüğe hata düşmez, düğmenin bekleme simgesi kapanır."""
        bot, dusen = self.kur(), AsyncMock(__name__="yenile", side_effect=MessageNotModifiedError(None))
        bot.dugme("yenile")(dusen)
        bot.komut("yenile")(dusen)
        basma = dugme("yenile")
        olay  = mesaj("/yenile")
        with patch("Kekik.telegram.akis.konsol.log") as gunluk:
            for (isleyici, _), gelen in zip(bot._kayitlar, (basma, olay)):
                await isleyici(gelen)

        basma.answer.assert_awaited_once_with()
        olay.reply.assert_not_awaited()
        gunluk.assert_not_called()

    def test_iki_kez_kayitli_ad(self):
        """Yetkili komutu sayılması için bütün kayıtları yetkili olmalı."""
        for sira in ((True, False), (False, True)):
            bot = self.kur()
            for yetkili in sira:
                bot.komut("ara", yetkili=yetkili)(AsyncMock(__name__="ara"))
                bot.komut("kapat", yetkili=True)(AsyncMock(__name__="kapat"))

            self.assertEqual(bot.komutlar, ["ara"])

    async def test_telethon_durdurmasi_ve_iptal_yukselir(self):
        for hata in (events.StopPropagation, asyncio.CancelledError):
            bot, olay = self.kur(), mesaj("/dur")
            bot.komut("dur")(AsyncMock(__name__="dur", side_effect=hata))
            with self.subTest(hata=hata), self.assertRaises(hata):
                await bot.dagit(olay)

            olay.reply.assert_not_awaited()

    async def test_userbot(self):
        """Hesabın yalnız kendi yazdığı komut çalışır; hata kartı komut mesajının yerine yazılır."""
        bot, olay = self.kur(), mesaj("/dus")
        bot.ayar  = replace(bot.ayar, string_session="oturum")
        olay.edit = AsyncMock()
        olay.message.out = False
        bot.komut("dus")(AsyncMock(__name__="dus"))
        self.assertEqual(await bot.dagit(olay), [])
        olay.message.out = True
        bot._kayitlar.clear()
        await self.dusur(bot, olay, bot.komut("dus"))
        olay.edit.assert_awaited_once_with(HATA_KARTI)
        olay.reply.assert_not_awaited()

    async def test_yurut_ezilir(self):
        bot, donen = self.kur(), []

        async def yurut(event, islev):
            donen.append(await islev(event))

        bot.yurut = yurut
        bot.komut("ping")(AsyncMock(__name__="ping", return_value="pong"))
        await bot.dagit(mesaj("/ping"))
        self.assertEqual(donen, ["pong"])


if __name__ == "__main__":
    main()
