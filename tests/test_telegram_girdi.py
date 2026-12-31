# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Bot(girdi_gunlugu=True): üyenin özelden yolladığı her tür girdi terminalde bir satır, LOG_ID'de bir kayıttır. Mesajlar gerçek telethon
nesneleridir ve istemcinin kendi dağıtımından geçer; sahte yalnız ağdır."""

from telethon                import events, types
from telethon.sessions       import StringSession
from telethon.crypto         import AuthKey
from Kekik.telegram          import Bot
from tests.test_telegram_bot import AYAR, BotKurulumu
from datetime                import datetime, timezone
from pathlib                 import Path
from unittest                import main
from unittest.mock           import AsyncMock, patch
import asyncio

AN  = datetime(2026, 12, 25, tzinfo=timezone.utc)
UYE = types.User(id=9, first_name="Örnek", username="ornek_uye", access_hash=1)


def belge(*ozellikler, tur="application/octet-stream"):
    return types.MessageMediaDocument(
        document = types.Document(id=1, access_hash=1, file_reference=b"", date=AN, mime_type=tur, size=1, dc_id=2, attributes=list(ozellikler))
    )


SES      = types.DocumentAttributeAudio
VIDEO    = types.DocumentAttributeVideo
GEO      = types.GeoPoint(long=28.985, lat=41.0369, access_hash=1)
ANKET    = types.Poll(id=1, question=types.TextWithEntities("Hangisi?", []), answers=[], hash=0)
GIRDILER = {
    "metin"          : (dict(message="merhaba"), "merhaba"),
    "komut"          : (dict(message="/yok değer"), "/yok değer"),
    "bağlantı"       : (dict(message="https://a.example", media=types.MessageMediaWebPage(types.WebPageEmpty(id=1))), "https://a.example"),
    "fotoğraf"       : (dict(message="alt yazı", media=types.MessageMediaPhoto(photo=types.Photo(1, 1, b"", AN, [], 2))), "📷 Fotoğraf · alt yazı"),
    "video"          : (dict(media=belge(VIDEO(duration=65, w=1, h=1), tur="video/mp4")), "🎬 Video 1:05"),
    "yuvarlak video" : (dict(media=belge(VIDEO(duration=7, w=1, h=1, round_message=True), tur="video/mp4")), "📹 Görüntülü mesaj 0:07"),
    "sesli mesaj"    : (dict(media=belge(SES(duration=7, voice=True), tur="audio/ogg")), "🎤 Ses 0:07"),
    "müzik"          : (dict(media=belge(SES(duration=185), tur="audio/mpeg")), "🎵 Müzik 3:05"),
    "belge"          : (dict(media=belge(types.DocumentAttributeFilename("rapor.pdf"))), "📎 Belge rapor.pdf"),
    "çıkartma"       : (dict(media=belge(types.DocumentAttributeSticker("🙂", types.InputStickerSetEmpty()), tur="image/webp")), "🏷 Çıkartma 🙂"),
    "GIF"            : (dict(media=belge(types.DocumentAttributeAnimated(), VIDEO(duration=2, w=1, h=1), tur="video/mp4")), "🎞 GIF"),
    "konum"          : (dict(media=types.MessageMediaGeo(GEO)), "📍 Konum · İl, İlçe, Mahalle"),
    "canlı konum"    : (dict(media=types.MessageMediaGeoLive(geo=GEO, period=60)), "📍 Konum · İl, İlçe, Mahalle"),
    "mekân"          : (dict(media=types.MessageMediaVenue(GEO, "Kafe", "adres", "", "", "")), "📍 Mekân Kafe · İl, İlçe, Mahalle"),
    "kişi"           : (dict(media=types.MessageMediaContact("900000", "Ayşe", "Örnek", "", 5)), "📇 Kişi kartı Ayşe Örnek"),
    "anket"          : (dict(media=types.MessageMediaPoll(ANKET, types.PollResults())), "📊 Anket Hangisi?"),
    "zar"            : (dict(media=types.MessageMediaDice(value=4, emoticon="🎲")), "🎲 Zar 🎲 4"),
    "tanınmayan"     : (dict(media=types.MessageMediaUnsupported()), "📦 Unsupported"),
}


class GirdiTesti(BotKurulumu):
    def kur(self, **kwargs):
        bot = self.bot(girdi_gunlugu=True, **kwargs)
        bot.yukle()
        bot.client._mb_entity_cache.set_self_user(1, True, 1)
        bot.client.send_message     = AsyncMock()
        bot.client.forward_messages = AsyncMock()
        self.konum                  = self.enterContext(patch("Kekik.telegram.gunluk.konum_adresi", AsyncMock(return_value="İl, İlçe, Mahalle")))
        self.yaz                    = self.enterContext(patch("Kekik.telegram.gunluk.konsol")).log

        return bot

    async def yolla(self, bot, no=1, tur=types.UpdateNewMessage, kisi=9, kisiler=None, **alanlar):
        """Telegram güncellemesi istemcinin kendi dağıtıcısından geçer: süzgeçler, sıra ve hata yutma gerçektir."""
        ileti                = types.Message(**{"id" : no, "peer_id" : types.PeerUser(kisi), "date" : AN, "message" : ""} | alanlar)
        guncelleme           = tur(ileti, 0, 0)
        guncelleme._entities = {9 : UYE} | (kisiler or {})
        await bot.client._dispatch_update(guncelleme)
        while bot._gunlukler:
            await asyncio.wait(bot._gunlukler)

    def satirlar(self):
        return [cagri.args[0] for cagri in self.yaz.call_args_list]

    async def test_her_tur_bir_kayit(self):
        for ad, (alanlar, metin) in GIRDILER.items():
            with self.subTest(ad):
                bot = self.kur()
                await self.yolla(bot, **alanlar)
                self.assertEqual(self.satirlar(), [metin])
                bot.client.send_message.assert_awaited_once()
                simge, _, icerik = metin.partition(" ") if "media" in alanlar and ad != "bağlantı" else ("📝", "", metin)
                self.assertTrue(bot.client.send_message.await_args.args[1].endswith(f"\n{simge} `{icerik}`"))
                self.assertEqual(bot.client.forward_messages.await_count, int(simge != "📝"))

    async def test_koordinat_gunluge_yazilmaz(self):
        bot = self.kur()
        self.konum.return_value = None  # Adres servisi yanıt vermedi: konum yine yazılır ve iletilir
        await self.yolla(bot, media=types.MessageMediaGeo(GEO))
        self.assertEqual(self.satirlar(), ["📍 Konum"])
        self.assertNotIn("41.0", str(self.yaz.call_args_list) + str(bot.client.send_message.await_args_list))
        bot.client.forward_messages.assert_awaited_once()

    async def test_kapanis_konum_kaydini_bekler(self):
        """Kapanış o an süren kayıtları bir kez bekler: konumun iletisi ve aslı aynı görevde gitmiş olmalı."""
        bot                  = self.kur()
        ileti                = types.Message(id=1, peer_id=types.PeerUser(9), date=AN, message="", media=types.MessageMediaGeo(GEO))
        guncelleme           = types.UpdateNewMessage(ileti, 0, 0)
        guncelleme._entities = {9 : UYE}
        await bot.client._dispatch_update(guncelleme)
        await asyncio.wait(set(bot._gunlukler))
        self.assertEqual((bot.client.send_message.await_count, bot.client.forward_messages.await_count), (1, 1))

    async def test_iletilen_mesajin_kaynagi(self):
        kanal = types.Channel(id=70, title="Örnek Kanal", photo=None, date=AN, username="ornek_kanal", access_hash=1)
        grup  = types.Channel(id=71, title="Örnek Grup", photo=None, date=AN, access_hash=1)
        kisi  = types.User(id=72, first_name="Ayşe", last_name="Örnek", access_hash=1)
        for ad, alanlar, kaynak in (
            ("kanal", {"from_id" : types.PeerChannel(70), "channel_post" : 12}, "t.me/ornek_kanal/12"),
            ("kapalı grup", {"from_id" : types.PeerChannel(71), "channel_post" : 3}, "Örnek Grup"),
            ("kişi", {"from_id" : types.PeerUser(72)}, "Ayşe Örnek"),
            ("gizli hesap", {"from_name" : "Gizli Kişi"}, "Gizli Kişi"),
            ("tanınmayan", {"from_id" : types.PeerChannel(99)}, "bilinmeyen kaynak"),
        ):
            for icerik, metin, ilk in (
                (GIRDILER["fotoğraf"][0], "📷 Fotoğraf · alt yazı", "📷 `Fotoğraf · alt yazı`"),
                ({"message" : "haber"}, "haber", "📝 `haber`"),
            ):
                with self.subTest(ad, metin=metin):
                    bot     = self.kur()
                    kisiler = {-1000000000070 : kanal, -1000000000071 : grup, 72 : kisi}
                    await self.yolla(bot, kisiler=kisiler, fwd_from=types.MessageFwdHeader(date=AN, **alanlar), **icerik)
                    self.assertEqual(self.satirlar(), [f"↪️ {kaynak} · {metin}"])
                    self.assertTrue(bot.client.send_message.await_args.args[1].endswith(f"\n↪️ {kaynak}\n{ilk}"))

    async def test_uzun_yazi_kaybolmaz(self):
        bot = self.kur()
        await self.yolla(bot, message="a" * 4096)
        self.assertEqual(self.satirlar(), ["a" * 4096])
        self.assertLess(len(bot.client.send_message.await_args.args[1]), 4096)
        self.assertEqual(bot.client.forward_messages.await_args.args[1].message, "a" * 4096)

    async def test_duzenleme(self):
        bot = self.kur()
        await self.yolla(bot, message="ilk")
        await self.yolla(bot, tur=types.UpdateEditMessage, message="son", edit_date=AN)
        self.assertEqual(self.satirlar(), ["ilk", "✏️ son"])
        # Bilerek yazılmaz: ilerleyen canlı konum saniyeler arayla düzenleme olarak gelir, tepki metni değiştirmez
        await self.yolla(bot, 2, types.UpdateEditMessage, media=types.MessageMediaGeoLive(geo=GEO, period=60), edit_date=AN)
        await self.yolla(bot, 3, types.UpdateEditMessage, message="tepkili", edit_date=AN, edit_hide=True)
        self.assertEqual(len(self.satirlar()), 2)

    async def test_eklentinin_yazdigi_mesaj_tek_kayit(self):
        """Komut ve genel mesaj eklentisi `log_yolla`yı kendisi de çağırır."""
        bot = self.kur()
        bot.client.add_event_handler(bot.log_yolla, events.NewMessage(incoming=True))
        await self.yolla(bot, 1, message="/selam")
        await self.yolla(bot, 2, message="", **{"media" : GIRDILER["fotoğraf"][0]["media"]})
        self.assertEqual(self.satirlar(), ["/selam", "📷 Fotoğraf"])
        self.assertEqual((bot.client.send_message.await_count, bot.client.forward_messages.await_count), (2, 1))

    async def test_album(self):
        bot = self.kur()
        for no in range(1, 4):
            await self.yolla(bot, no, media=GIRDILER["fotoğraf"][0]["media"], grouped_id=77)

        self.assertEqual(self.satirlar(), ["📷 Fotoğraf"] * 3)
        self.assertEqual((bot.client.send_message.await_count, bot.client.forward_messages.await_count), (1, 3))

    async def test_grup_kaydi_dusse_de_komut_calisir(self):
        """Kayıt gruba gidemez ya da takılırsa terminal satırı yazılmıştır, üyenin komutu koşar."""
        calisan, acik = [], asyncio.Event()

        async def komut(olay):
            calisan.append(olay.raw_text)

        async def takil(*_):
            await acik.wait()

        for ad, engel in (("hata", ConnectionError("sınır")), ("takılma", takil)):
            with self.subTest(ad):
                bot                                 = self.kur()
                bot.client.send_message.side_effect = engel
                calisan.clear()
                bot.client.add_event_handler(komut, events.NewMessage(incoming=True))
                guncelleme           = types.UpdateNewMessage(types.Message(id=1, peer_id=types.PeerUser(9), date=AN, message="/selam"), 0, 0)
                guncelleme._entities = {9 : UYE}
                async with asyncio.timeout(1):
                    await bot.client._dispatch_update(guncelleme)

                self.assertEqual(calisan, ["/selam"])
                self.assertEqual(self.satirlar()[0], "/selam")
                acik.set()
                await asyncio.wait(bot._gunlukler)

    async def test_girdi_olmayan(self):
        """Botun kendi iletisi, kendi satır içi sonucu ve grupta bota yazılmamış mesaj."""
        bot = self.kur()
        await self.yolla(bot, 1, message="yanıt", out=True)
        await self.yolla(bot, 2, message="sonuç", via_bot_id=1)
        await self.yolla(bot, 3, message="sohbet", peer_id=types.PeerChat(5), from_id=types.PeerUser(9))
        self.assertEqual(self.satirlar(), [])

    async def test_kapaliyken_yazilmaz_userbotta_acilmaz(self):
        bot = self.bot()
        bot.yukle()
        self.assertNotIn("log_yolla", self.isleyiciler(bot))
        oturum          = StringSession()
        oturum.set_dc(2, "127.0.0.1", 443)
        oturum.auth_key = AuthKey(bytes(256))
        Path("AYAR.yml").write_text(AYAR.replace('BOT_TOKEN     : "1:x"', f'STRING_SESSION : "{oturum.save()}"'), "utf-8")
        with self.assertRaises(ValueError):
            Bot(eklentiler="OrnekBot/Plugins", girdi_gunlugu=True)


if __name__ == "__main__":
    main()
