# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.telegram.Bot: eklenti yükleme, komut listesi, log kanalı, yetki ve zorunlu kanal, açılış ve kapanış. Ağ yok: istemci
bağlanmaz, olaylar sahte nesnedir."""

from unittest          import IsolatedAsyncioTestCase, main
from unittest.mock     import AsyncMock, MagicMock, patch
from Kekik.telegram    import ayar, Bot, TinyUyeDB
from telethon.errors   import FileReferenceExpiredError
from telethon          import events
from telethon.sessions import StringSession
from telethon.crypto   import AuthKey
from telethon.tl.types import User, Username
from types             import SimpleNamespace
from functools         import partial
from tempfile          import TemporaryDirectory
from pathlib           import Path
import importlib, os, sys
from tests.test_telegram import AYAR

KAYIT = "from OrnekBot import bot\n\n"


def mesaj(metin="", gonderen=9, ozel=True):
    olay            = MagicMock(raw_text=metin, sender_id=gonderen, is_private=ozel, data=None)
    olay.message    = SimpleNamespace(id=1, message=metin, media=None, geo=None, edit_date=None)
    olay.get_sender = AsyncMock(return_value=SimpleNamespace(id=gonderen, username="kisi", first_name="Kişi", last_name=None, bot=False, is_self=False))
    olay.get_chat   = AsyncMock(return_value=None)
    olay.reply      = AsyncMock()
    olay.client     = MagicMock(send_message=AsyncMock(), get_permissions=AsyncMock())

    return olay


class BotKurulumu(IsolatedAsyncioTestCase):
    """Geçici dizinde ayar dosyası ve eklentileri olan örnek bot."""

    def setUp(self):
        self.klasor = TemporaryDirectory()
        self.eski   = os.getcwd()
        os.chdir(self.klasor.name)
        Path("AYAR.yml").write_text(AYAR, "utf-8")
        for yol, icerik in {
            "OrnekBot/__init__.py"               : "bot = None\n",
            "OrnekBot/Plugins/Command/selam.py"  : f"{KAYIT}@bot.komut('selam')\nasync def selam(event):\n    pass\n",
            "OrnekBot/Plugins/Command/_start.py" : f"{KAYIT}@bot.komut('start')\nasync def start(event):\n    pass\n\n"
                                                   "async def yardimci(event):\n    pass\n",
            "OrnekBot/Plugins/Callback/buton.py" : f"{KAYIT}@bot.dugme('buton')\nasync def buton(event):\n    pass\n",
            "OrnekBot/Plugins/Admin/kapat.py"    : f"{KAYIT}@bot.komut('kapat', yetkili=True)\nasync def kapat(event):\n    pass\n",
        }.items():
            Path(yol).parent.mkdir(parents=True, exist_ok=True)
            Path(yol).write_text(icerik, "utf-8")

        sys.path.insert(0, self.klasor.name)
        self.botlar = []

    def tearDown(self):
        for bot in self.botlar:
            bot.client.session.close()

        sys.path.remove(self.klasor.name)
        for modul in [ad for ad in sys.modules if ad.startswith("OrnekBot")]:
            del sys.modules[modul]

        os.chdir(self.eski)
        self.klasor.cleanup()

    def bot(self, **kwargs):
        db  = MagicMock(ekle=AsyncMock())
        bot = Bot("OrnekRobot", eklentiler="OrnekBot/Plugins", db=db, **kwargs)
        self.botlar.append(bot)
        # Gerçek botta `Robot/__init__.py` botu kurar, eklentiler onu oradan alır
        for modul in [ad for ad in sys.modules if ad.startswith("OrnekBot")]:
            del sys.modules[modul]

        importlib.import_module("OrnekBot").bot = bot

        return bot

    def isleyiciler(self, bot):
        return {fonk.__name__ for fonk, _ in bot.client.list_event_handlers()}


class GunlukKurulumu(BotKurulumu):
    """Çalışan sahte bot ve satır içi arama olayı."""

    def _calisan_bot(self, kapat):
        """Bağlantısı sahte bot: `kapat` çalışırken beklenir, dönünce bot kapanır."""
        bot, sira                         = self.bot(), []
        bot.client.start                  = AsyncMock()
        bot.client.get_me                 = AsyncMock(return_value=SimpleNamespace(id=3, username="ornek_bot"))
        bot.client.disconnect             = AsyncMock(side_effect=lambda: sira.append("kopar"))
        bot.client.run_until_disconnected = AsyncMock(wraps=partial(kapat, bot, sira))

        return bot, sira

    def _arama(self, metin="kitap", uye=9, tur=None, offset=""):
        olay            = MagicMock(spec=events.InlineQuery.Event, text=metin, offset=offset, sender_id=uye, is_private=True)
        olay.query      = SimpleNamespace(peer_type=tur)
        olay.get_sender = AsyncMock(return_value=SimpleNamespace(id=uye, username="kisi", first_name="Kişi", last_name=None, bot=False, is_self=False))
        olay.get_chat   = AsyncMock(return_value=None)
        olay.client     = self.istemci

        return olay


class BotTesti(BotKurulumu):
    def test_yukleme_ve_komutlar(self):
        bot = self.bot()
        bot.yukle()
        # `yardimci` işaretsiz: bağlanmaz. Yetkilinin komutu bilinir ama üyenin listesinde yoktur.
        self.assertEqual(self.isleyiciler(bot), {"selam", "start", "buton", "kapat"})
        self.assertEqual(bot.komutlar, ["selam", "start"])
        self.assertTrue(bot.komut_mu("!kapat"))
        self.assertTrue(bot.tanimsiz_mi(mesaj("/kapat")))
        bot = self.bot(tanimsiz_yanit=True)
        bot.yukle()
        self.assertIn("_tanimsiz_komut", self.isleyiciler(bot))

    async def test_yetki_ve_kanal(self):
        bot = self.bot()
        self.assertTrue(await bot.yetkili_mi(mesaj(gonderen=7)))
        self.assertFalse(await bot.yetkili_mi(mesaj(gonderen=9)))

        olay = mesaj()
        with patch("Kekik.telegram.bot.kanal_uyesi_mi", AsyncMock(return_value=False)):
            self.assertFalse(await bot.grup_kontrol(olay))

        self.assertEqual(
            olay.reply.await_args.args[0],
            "💬 __Bu komutu kullanabilmek için__ **@KekikKanal** __kanalına katılmanız gerekiyor.. Katıldıktan sonra komutu yeniden gönderin.__"
        )

    async def test_baslayinca_ve_kapaninca(self):
        bot, sira = self.bot(), []
        bot.client.start                 = AsyncMock(side_effect=lambda bot_token: sira.append(("start", bot_token)))
        bot.client.get_me                = AsyncMock(return_value=SimpleNamespace(id=3, username="ornek_bot"))
        bot.client.disconnect            = AsyncMock(side_effect=lambda: sira.append("kopar"))
        bot.client.run_until_disconnected = AsyncMock(side_effect=lambda: sira.append("dinle"))

        @bot.baslayinca
        async def zamanlayici():
            sira.append("kanca")

        @bot.kapaninca
        async def dusen():
            raise RuntimeError("kapanış")

        @bot.kapaninca
        async def kapat():
            sira.append("kapat")

        await bot._calis()
        self.assertEqual(sira, [("start", "1:x"), "kanca", "dinle", "kapat", "kopar"])


    def userbot(self, hesap):
        """STRING_SESSION'la giren, ağa çıkmayan bot; `hesap` girişte dönen kullanıcıdır."""
        oturum          = StringSession()
        oturum.set_dc(2, "149.154.167.51", 443)
        oturum.auth_key = AuthKey(bytes(256))
        Path("AYAR.yml").write_text(AYAR.replace('BOT_TOKEN     : "1:x"', f'STRING_SESSION : "{oturum.save()}"'), "utf-8")
        bot = Bot(eklentiler="OrnekBot/Plugins")
        self.botlar.append(bot)
        bot.client.connect                = AsyncMock()
        bot.client.disconnect             = AsyncMock()
        bot.client.is_user_authorized     = AsyncMock(return_value=True)
        bot.client.get_me                 = AsyncMock(return_value=hesap)
        bot.client.run_until_disconnected = AsyncMock()
        bot.client.start                  = AsyncMock()

        return bot

    async def test_userbot_adi_giriste(self):
        # Koleksiyon adlı hesapta `username` boş gelir, adlar `usernames`'tedir; pasif ad kullanılmaz.
        adlar = [Username("eski_ad", active=False), Username("koleksiyon", active=True)]
        for hesap, ad in (
            (User(id=5, username="kisi_hesap"), "kisi_hesap"),
            (User(id=5, usernames=adlar), "koleksiyon"),
            (User(id=5), "5"),
        ):
            with self.subTest(ad=ad):
                bot = self.userbot(hesap)
                self.assertEqual((bot.ad, bot.db, bot.ayar.bot_token), (None, None, None))
                self.assertIsInstance(bot.client.session, StringSession)
                await bot._calis()
                bot.client.start.assert_not_awaited()
                self.assertEqual((bot.ad, bot.db.db.default_table_name), (ad, f"{ad}DB"))
                self.assertIsInstance(bot.db, TinyUyeDB)
                bot.db.db.close()

    async def test_yetkisiz_userbot_telefon_sormaz(self):
        bot                           = self.userbot(None)
        bot.client.is_user_authorized = AsyncMock(return_value=False)
        with self.assertRaises(RuntimeError):
            await bot._calis()

        bot.client.disconnect.assert_awaited_once()

    async def test_gorsel_bir_kez_yuklenir(self):
        bot                    = self.bot()
        olay                   = mesaj("/start")
        olay.reply.side_effect = [
            SimpleNamespace(photo="kopya1"),
            SimpleNamespace(photo="kopya1"),
            FileReferenceExpiredError(request=None),
            SimpleNamespace(photo="kopya2"),
            SimpleNamespace(photo="kopya2"),
        ]
        for _ in range(4):
            await bot.gorsel_yolla(olay, "kapak.png", "Merhaba")

        self.assertEqual([cagri.kwargs["file"] for cagri in olay.reply.await_args_list], ["kapak.png", "kopya1", "kopya1", "kapak.png", "kopya2"])

    async def test_gorsel_gitmezse_metin_gider(self):
        bot                    = self.bot()
        olay                   = mesaj("/start")
        olay.reply.side_effect = [ValueError("dosya"), None]
        await bot.gorsel_yolla(olay, "kapak.png", "Merhaba", buttons=["dugme"])
        son = olay.reply.await_args
        self.assertEqual((son.args, son.kwargs), (("Merhaba",), {"buttons" : ["dugme"], "link_preview" : False}))


if __name__ == "__main__":
    main()
