# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.telegram.stats: gerçek işleyici akışından geçen olayların sayısı, dosyası ve yeniden açılışı."""

from datetime              import date
from Kekik.telegram        import stats
from Kekik.telegram.deneme import DenemeBotu, arama, dugme, mesaj
from pathlib               import Path
from telethon              import events
from tempfile              import TemporaryDirectory
from unittest              import IsolatedAsyncioTestCase, main
from unittest.mock         import AsyncMock, patch
import asyncio, json


class Gun(date):
    bugun = date(2027, 1, 1)

    @classmethod
    def today(cls):
        return cls.bugun


class StatsTesti(IsolatedAsyncioTestCase):
    def setUp(self):
        klasor = TemporaryDirectory()
        self.addCleanup(klasor.cleanup)
        self.klasor = Path(klasor.name)
        self.enterContext(patch.dict("os.environ", {"KEKIK_LOG_DIR" : klasor.name}))
        self.enterContext(patch.object(stats, "date", Gun))
        Gun.bugun = date(2027, 1, 1)
        self.bot  = self.kur()

    def kur(self):
        bot               = DenemeBotu("OrnekRobot", yetkili=(7,))
        bot._gunluge_ilet = AsyncMock()
        bot.stats.load()

        @bot.komut("ara", "bul")
        async def ara(event):
            if event.pattern_match[1] == "patla":
                raise ValueError("gizli sözcük")

            if event.pattern_match[1] == "yakala":
                await bot.hata_log(ValueError("gizli sözcük"), AsyncMock())

        @bot.komut("panel", yetkili=True)
        async def panel(event):
            pass

        @bot.dugme(desen="^sil:(.+)$")
        async def sil(event):
            pass

        @bot.olay(events.InlineQuery(), gunluk=True, yanitli=True)
        async def satir_ici(event):
            bot.sonuc(event, 0 if "yok" in event.text else 3)

        @bot.olay(events.NewMessage(incoming=True))
        async def izle(event):
            pass

        return bot

    @property
    def gun(self) -> dict:
        return self.bot.stats._data["days"][Gun.bugun.isoformat()]

    def sayilar(self) -> tuple:
        return tuple(self.gun[ad] for ad in ("commands", "failed", "searches", "empty", "people"))

    async def kos(self, *olaylar):
        for olay in olaylar:
            await self.bot.dagit(olay)

    async def test_komut_dugme_ve_kisi(self):
        """Yetkisizin komutu ve yanıt vermeyen izleyici sayılmaz; öteki ad komutun kendi adıyla sayılır."""
        await self.kos(mesaj("/ara x"), mesaj("/bul x"), mesaj("/panel"), mesaj("merhaba"), dugme("sil:gizli", uye=8))
        self.assertEqual(self.sayilar(), (3, 0, 0, 0, 2))
        self.assertEqual(self.gun["names"], {"/ara" : 2, "sil" : 1})
        self.assertEqual(sum(self.gun["durations"]), 3)

    async def test_dugme_ve_ileti_verilen_adla_sayilir(self):
        self.bot.dugme("rastgele", ad="rastgele düğmesi")(AsyncMock(__name__="rastgele_data"))
        self.bot.olay(events.NewMessage(incoming=True, pattern="sözcük"), yanitli=True, ad="özelden arama")(AsyncMock(__name__="ozelden_ara"))
        await self.kos(dugme("rastgele"), mesaj("sözcük"))
        self.assertEqual(self.gun["names"], {"rastgele düğmesi" : 1, "özelden arama" : 1})

    async def test_dusen_komut(self):
        """İşleyicinin kendi yakalayıp bildirdiği hata da düşen komuttur; son yanıtın saati ilerlemez."""
        await self.kos(mesaj("/ara patla"), mesaj("/ara yakala"))
        self.assertEqual(self.sayilar()[:2], (2, 2))
        self.assertEqual((self.bot.stats._data["recent"], self.bot.stats._data["last_reply"]), ([False, False], None))
        await self.kos(*[mesaj("/ara x")] * 6)
        self.assertEqual(self.bot.stats._data["recent"], [True] * 5)
        self.assertIsNotNone(self.bot.stats._data["last_reply"])

    async def test_tusa_basildikca_gelen_arama_tektir(self):
        """Yazılan son hâl sayılır; kutunun açılması ve sonuçların devamı sayılmaz. Ara verilirse yeni aramadır."""
        await self.kos(arama(""), arama("yok"), arama("yokla"), arama("kitap"), arama("kitap", offset="50"), arama("yok", uye=8))
        self.assertEqual(self.sayilar(), (2, 0, 2, 1, 2))
        with patch.object(stats, "TYPING", 0):
            await self.kos(arama("yok"))

        self.assertEqual(self.sayilar(), (3, 0, 3, 2, 2))
        self.assertEqual(self.gun["names"], {stats.INLINE : 3})

    async def test_bitenin_ardindan_gelen_sonuc_degistirmez(self):
        await self.kos(arama("yok"))
        self.bot.sonuc(arama("yok"), None)
        await self.kos(arama("kitap"))
        self.assertEqual(self.sayilar(), (1, 0, 1, 0, 1))

    async def test_yeniden_acilis_ve_gun_donumu(self):
        await self.kos(mesaj("/ara x"), mesaj("/ara x", uye=8))
        await self.bot.stats.save()
        self.bot = self.kur()
        await self.kos(mesaj("/ara x"), mesaj("/ara x", uye=10))
        self.assertEqual(self.sayilar(), (4, 0, 0, 0, 3))

        tuz       = self.bot.stats._people["salt"]
        Gun.bugun = date(2027, 1, 2)
        await self.kos(mesaj("/ara x"))
        self.assertEqual(self.sayilar(), (1, 0, 0, 0, 1))
        self.assertEqual(self.bot.stats._data["since"], "2027-01-01")
        self.assertNotEqual(self.bot.stats._people["salt"], tuz)
        self.assertEqual(len(self.bot.stats._seen), 1)

        for gun in range(3, 32):
            Gun.bugun = date(2027, 1, gun)
            await self.kos(mesaj("/ara x"))

        self.assertEqual((len(gunler := self.bot.stats._data["days"]), min(gunler)), (30, "2027-01-02"))

    async def test_dosyada_uyeden_iz_yok(self):
        await self.kos(mesaj("/ara gizlimetin", uye=123456789), mesaj("/ara patla", uye=123456789), dugme("sil:gizli"), arama("gizliarama"))
        await self.bot.stats.save()
        metin = (self.klasor / "stats.json").read_text()
        for iz in ("gizli", "123456789", self.bot.stats._people["salt"], *self.bot.stats._seen):
            self.assertNotIn(iz, metin)

        self.assertNotIn("123456789", (self.klasor / "stats-people.json").read_text())

    async def test_dosya_kusuru_botu_durdurmaz(self):
        (self.klasor / "stats.json").write_text("{yarım")
        self.bot = self.kur()
        with patch.object(stats, "dosya_yaz", side_effect=OSError("disk dolu")), patch.object(stats, "konsol") as konsol:
            await self.kos(mesaj("/ara x"))
            for _ in range(3):
                await self.bot.stats.save()

        konsol.log.assert_called_once()
        await self.bot.stats.save()
        self.assertEqual(json.loads((self.klasor / "stats.json").read_text())["days"]["2027-01-01"]["commands"], 1)

    async def test_yoklama(self):
        """Yanıt vermeyen Telegram'da saat ilerlemez, yazma sürer; 5 dakikadan sık sorulmaz."""
        for istemci, yanitli in ((AsyncMock(), True), (AsyncMock(side_effect=ConnectionError), False)):
            bot = self.kur()
            bot.stats._data["telegram"] = None
            with self.subTest(yanitli=yanitli), patch.object(stats, "SAVE_SECONDS", 0.01):
                surec = asyncio.create_task(bot.stats.run(istemci))
                await asyncio.sleep(0.1)
                surec.cancel()

            istemci.assert_awaited_once()
            self.assertEqual(bot.stats._data["telegram"] is not None, yanitli)

    async def test_klasorsuz_dosya_yazilmaz(self):
        with patch.dict("os.environ"):
            del stats.os.environ["KEKIK_LOG_DIR"]
            self.bot = self.kur()

        await self.kos(mesaj("/ara x"))
        await self.bot.stats.save()
        await self.bot.stats.run(AsyncMock())
        self.assertEqual(list(self.klasor.iterdir()), [])


if __name__ == "__main__":
    main()
