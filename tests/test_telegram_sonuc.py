# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.telegram.Bot'un arama satırı: sonuç sayısı ve süre bildirilen aramaya yazılır, bildirilmeyen satır beklemez."""

from unittest                import main
from unittest.mock           import AsyncMock, MagicMock, patch
from telethon                import events
from telethon.tl             import types
from time                    import monotonic
from tests.test_telegram_bot import GunlukKurulumu, mesaj
import asyncio


class SonucTesti(GunlukKurulumu):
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
        # Yüklü makinede asyncio'nun "yavaş görev" uyarısı da aynı konsola düşer; onun ölçümü yoktur
        olcumler = {cagri.args[0] : cagri.kwargs["note"] for cagri in yaz.call_args_list if "note" in cagri.kwargs}
        self.assertRegex(olcumler["🔍 kitap"], r"^0 sonuç · \d")
        self.assertRegex(olcumler["masa"], r"^12 sonuç · \d")
        self.assertIsNone(olcumler["🔍 kit"])

    async def test_konumun_sonucu(self):
        """Eklenti sonucu konumun adresi günlüğe gelmeden bildirse de satıra girer; bildirmezse satır işleyiciler bitince sonuçsuz yazılır."""
        for sayi, adres, beklenen in (
            (3, AsyncMock(return_value="Tokat, Merkez"), [(3, True)]), (None, AsyncMock(return_value="Tokat, Merkez"), [(None, False)]),
            (None, AsyncMock(side_effect=OSError("yok")), []),
        ):
            with self.subTest(sayi), patch("Kekik.telegram.gunluk.konum_adresi", adres), patch("Kekik.telegram.gunluk.konsol.log") as yaz:
                bot, self.istemci = self.bot(girdi_gunlugu=True, sonuc_gunlugu=True), MagicMock(send_message=AsyncMock())
                bot.yukle()
                isleyici, suzgec  = [(isleyici, olay) for isleyici, olay in bot.client.list_event_handlers() if type(olay) is events.NewMessage][-1]
                konum             = mesaj("")
                konum.chat_id, konum.id, konum.__class__ = 9, 1, events.NewMessage.Event
                konum.message.geo = types.GeoPoint(long=36.5, lat=40.3, access_hash=0)
                basla             = monotonic()
                await bot.log_yolla(konum)
                if sayi:
                    bot.sonuc(konum, sayi)

                self.assertEqual(suzgec.func(konum), not sayi)
                await isleyici(konum)
                while bot._gunlukler:
                    await asyncio.wait(bot._gunlukler)

                self.assertLess(monotonic() - basla, 2)
                self.assertEqual([tuple(sonuc) for _, *sonuc in self._satirlar(yaz)], beklenen)
                for metin, *_ in self._satirlar(yaz):
                    self.assertIn("Tokat, Merkez", metin)
                    self.assertNotIn("40.3", metin)

                self.assertEqual(bot._sonuclar, {})

    async def test_sonucsuz_isleyicisi_en_sonda(self):
        """Eklentilerden ve tanımsız komut yanıtından sonra; `sonuc_gunlugu` kapalıysa hiç bağlanmaz."""
        for acik in (True, False):
            bot = self.bot(tanimsiz_yanit=True, sonuc_gunlugu=acik)
            bot.yukle()
            adlar = [isleyici.__name__ for isleyici, _ in bot.client.list_event_handlers()]
            self.assertEqual(adlar.count("_sonucsuz"), 3 * acik)
            self.assertEqual(adlar[-3:] == ["_sonucsuz"] * 3, acik)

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


if __name__ == "__main__":
    main()
