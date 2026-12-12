# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.telegram: AYAR okuması, üye tablosu (TinyDB ve Mongo sözleşmesi), eklenti yükleme, komut listesi, olay yardımcıları. Ağ yok:
istemci bağlanmaz, olaylar sahte nesnedir."""

from unittest          import IsolatedAsyncioTestCase, TestCase, main
from unittest.mock     import AsyncMock, MagicMock, patch
from Kekik.telegram    import ayar as ayar_mod
from Kekik.telegram    import Ayar, Bot, TinyUyeDB, MongoUyeDB, nick_ver, mansiyon
from telethon.errors   import UserNotParticipantError
from telethon          import events
from telethon.sessions import StringSession
from telethon.crypto   import AuthKey
from types             import SimpleNamespace
from tempfile          import TemporaryDirectory
from pathlib           import Path
import io, json, os, sys

AYAR = """
Telegram:
    API_ID        : 12345
    API_HASH      : "abc"
    BOT_TOKEN     : "1:x"
    ZORUNLU_KANAL : "KekikKanal"
    LOG_ID        : -100123
    YETKILI       :
        - 7
Ozel:
    anahtar : 1
"""


class AyarOku(TestCase):
    def test_alanlar_ve_eksik(self):
        with TemporaryDirectory() as klasor:
            yol = Path(klasor, "AYAR.yml")
            yol.write_text(AYAR, "utf-8")
            ayar = Ayar.oku(yol)
            self.assertEqual((ayar.api_id, ayar.yetkili, ayar.log_id), (12345, (7,), -100123))
            self.assertEqual((ayar.zorunlu_kanal, ayar.mongo_db, ayar.ham["Ozel"]), ("KekikKanal", None, {"anahtar" : 1}))

            yol.write_text('Telegram:\n    API_ID : 1\n    API_HASH : "gizli-deger"\n', "utf-8")
            with self.assertRaises(ValueError) as hata:
                Ayar.oku(yol)
            self.assertIn("BOT_TOKEN ya da STRING_SESSION gerekir", str(hata.exception))
            self.assertNotIn("gizli-deger", str(hata.exception))

            yol.write_text('Telegram:\n    API_HASH : "x"\n    BOT_TOKEN : "1:x"\n', "utf-8")
            with self.assertRaises(ValueError) as hata:
                Ayar.oku(yol)
            self.assertIn("eksik anahtar: API_ID", str(hata.exception))


class Tiny(IsolatedAsyncioTestCase):
    async def test_sema_ve_sayac(self):
        with TemporaryDirectory() as klasor:
            dosya = Path(klasor, "db.json")
            db    = TinyUyeDB(str(dosya), "OrnekRobotDB")
            self.assertEqual((await db.tum_uyeler(), await db.kullanici_idleri()), ({}, []))

            await db.ekle(5, "@ali", "Ali")
            # Tek üyede de sözlük döner (eski `ara` tek kayıtta kaydın alanlarını döndürüyordu).
            self.assertEqual(await db.tum_uyeler(), {5 : {"uye_nick" : "@ali", "uye_adi" : "Ali", "komut_say" : 0}})
            await db.ekle(5, "@ali2", "Ali V")
            await db.ekle(6, None, "Veli")
            self.assertEqual((await db.uye_ver(5))["komut_say"], 1)
            self.assertEqual((await db.uye_ver(5))["uye_nick"], "@ali2")
            self.assertEqual(await db.kullanici_idleri(), [5, 6])

            self.assertTrue(await db.sil(6))
            self.assertFalse(await db.sil(6))
            db.db.close()
            # Var olan dosyanın biçimi: tablo adı eski sınıf adı.
            self.assertEqual(list(json.loads(dosya.read_text("utf-8"))), ["OrnekRobotDB"])


class SahteKoleksiyon:
    """MongoUyeDB'nin kullandığı sorgu biçimleri: uye_id $in, $exists; $set ve $inc."""

    def __init__(self):
        self.kayitlar = []

    def _uyar(self, sorgu):
        kosul = sorgu["uye_id"]
        return [k for k in self.kayitlar if ("$in" in kosul and k["uye_id"] in kosul["$in"]) or kosul.get("$exists")]

    async def find_one(self, sorgu, projeksiyon):
        return dict(bulunan[0]) if (bulunan := self._uyar(sorgu)) else None

    async def insert_one(self, kayit):
        self.kayitlar.append(dict(kayit))

    async def update_one(self, sorgu, islem):
        for kayit in self._uyar(sorgu)[:1]:
            kayit.update(islem.get("$set", {}))
            for alan, artis in islem.get("$inc", {}).items():
                kayit[alan] += artis

    async def delete_one(self, sorgu):
        bulunan = self._uyar(sorgu)[:1]
        for kayit in bulunan:
            self.kayitlar.remove(kayit)
        return SimpleNamespace(deleted_count=len(bulunan))

    def find(self, sorgu, projeksiyon):
        return SimpleNamespace(to_list=AsyncMock(return_value=[dict(k) for k in self._uyar(sorgu)]))


class Mongo(IsolatedAsyncioTestCase):
    async def test_ayni_sozlesme(self):
        db            = MongoUyeDB("mongodb://127.0.0.1:1", "OrnekRobot")
        db.collection = SahteKoleksiyon()
        await db.ekle(5, "@ali", "Ali")
        await db.ekle(5, "@ali", "Ali")
        db.collection.kayitlar.append({"uye_id" : "6", "uye_nick" : None, "uye_adi" : "Eski", "komut_say" : 3})
        self.assertEqual((await db.uye_ver(5))["komut_say"], 1)
        self.assertEqual((await db.uye_ver(6))["uye_adi"], "Eski")
        self.assertEqual(await db.kullanici_idleri(), [5, "6"])
        self.assertTrue(await db.sil(6))
        self.assertEqual(list(await db.tum_uyeler()), [5])


def mesaj(metin="", gonderen=9, ozel=True):
    olay            = MagicMock(raw_text=metin, sender_id=gonderen, is_private=ozel, data=None)
    olay.get_sender = AsyncMock(return_value=SimpleNamespace(id=gonderen, username="kisi", first_name="Kişi", last_name=None, bot=False, is_self=False))
    olay.get_chat   = AsyncMock(return_value=None)
    olay.reply      = AsyncMock()
    olay.client     = MagicMock(send_message=AsyncMock(), get_permissions=AsyncMock())
    return olay


class BotTesti(IsolatedAsyncioTestCase):
    def setUp(self):
        self.klasor = TemporaryDirectory()
        self.eski   = os.getcwd()
        os.chdir(self.klasor.name)
        Path("AYAR.yml").write_text(AYAR, "utf-8")
        for yol, icerik in {
            "OrnekBot/__init__.py"               : "",
            "OrnekBot/Plugins/Command/selam.py"  : "from telethon import events\n\n@events.register(events.NewMessage(pattern='^/selam$'))\nasync def selam(event):\n    pass\n",
            "OrnekBot/Plugins/Command/_start.py" : "from telethon import events\n\n@events.register(events.NewMessage(pattern='^/start'))\nasync def start(event):\n    pass\n\nasync def yardimci(event):\n    pass\n",
            "OrnekBot/Plugins/Callback/buton.py" : "from telethon import events\n\n@events.register(events.CallbackQuery())\nasync def buton(event):\n    pass\n",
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
        return bot

    def isleyiciler(self, bot):
        return {fonk.__name__ for fonk, _ in bot.client.list_event_handlers()}

    def test_yukleme_ve_komutlar(self):
        bot = self.bot()
        self.assertEqual(bot.komutlar, ["selam", "start"])
        bot.yukle()
        # `yardimci` işaretsiz: bağlanmaz.
        self.assertEqual(self.isleyiciler(bot), {"selam", "start", "buton"})

    async def test_log_yolla(self):
        bot  = self.bot()
        olay = mesaj("/selam")
        await bot.log_yolla(olay)
        bot.db.ekle.assert_awaited_once_with(9, "@kisi", "Kişi")
        hedef, metin = olay.client.send_message.await_args.args
        self.assertEqual(hedef, -100123)
        self.assertIn("**Komut :** `/selam`", metin)

    async def test_inline_yalniz_konsola(self):
        bot             = self.bot()
        olay            = MagicMock(spec=events.InlineQuery.Event, text="kitap", sender_id=9, is_private=True)
        olay.get_sender = AsyncMock(return_value=SimpleNamespace(id=9, username="kisi", first_name="Kişi", last_name=None, bot=False, is_self=False))
        olay.get_chat   = AsyncMock(return_value=None)
        olay.client     = MagicMock(send_message=AsyncMock())
        await bot.log_yolla(olay)
        bot.db.ekle.assert_not_awaited()
        olay.client.send_message.assert_not_awaited()

    async def test_yetki_ve_kanal(self):
        bot = self.bot()
        self.assertTrue(await bot.yetkili_mi(mesaj(gonderen=7)))
        self.assertFalse(await bot.yetkili_mi(mesaj(gonderen=9)))

        olay                                    = mesaj()
        olay.client.get_permissions.side_effect = UserNotParticipantError(request=None)
        self.assertFalse(await bot.grup_kontrol(olay))
        self.assertIn("@KekikKanal", olay.reply.await_args.args[0])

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


    async def test_userbot_adi_giriste(self):
        oturum          = StringSession()
        oturum.set_dc(2, "149.154.167.51", 443)
        oturum.auth_key = AuthKey(bytes(256))
        Path("AYAR.yml").write_text(AYAR.replace('BOT_TOKEN     : "1:x"', f'STRING_SESSION : "{oturum.save()}"'), "utf-8")
        bot = Bot(eklentiler="OrnekBot/Plugins")
        self.botlar.append(bot)
        self.assertEqual((bot.ad, bot.db, bot.ayar.bot_token), (None, None, None))
        self.assertIsInstance(bot.client.session, StringSession)

        bot.client.connect                = AsyncMock()
        bot.client.disconnect             = AsyncMock()
        bot.client.is_user_authorized     = AsyncMock(return_value=True)
        bot.client.get_me                 = AsyncMock(return_value=SimpleNamespace(id=5, username="kisi_hesap"))
        bot.client.run_until_disconnected = AsyncMock()
        bot.client.start                  = AsyncMock()
        await bot._calis()
        bot.client.start.assert_not_awaited()
        self.assertEqual((bot.ad, bot.tablo), ("kisi_hesap", "kisi_hesapDB"))
        self.assertIsInstance(bot.db, TinyUyeDB)
        bot.db.db.close()

        # Yetkisiz oturum telefon sormaz, açıkça düşer ve bağlantı kapanır.
        bot.client.is_user_authorized = AsyncMock(return_value=False)
        bot.client.disconnect.reset_mock()
        with self.assertRaises(RuntimeError):
            await bot._calis()
        bot.client.disconnect.assert_awaited_once()


class GetMe(TestCase):
    def test_ad_tokendan_ve_hata_tokensiz(self):
        yanit                        = MagicMock()
        yanit.__enter__.return_value = io.BytesIO(b'{"ok": true, "result": {"username": "keyifRobot"}}')
        with patch.object(ayar_mod.urllib.request, "urlopen", return_value=yanit) as acik:
            self.assertEqual(ayar_mod.kullanici_adi("123:gizli"), "keyifRobot")
            self.assertIn("bot123:gizli/getMe", acik.call_args.args[0])
        with patch.object(ayar_mod.urllib.request, "urlopen", side_effect=OSError("https://api.telegram.org/bot123:gizli/getMe")):
            with self.assertRaises(RuntimeError) as hata:
                ayar_mod.kullanici_adi("123:gizli")
            self.assertNotIn("gizli", str(hata.exception))


class Uye(TestCase):
    def test_nick_ve_mansiyon(self):
        self.assertEqual(
            nick_ver(SimpleNamespace(username=None, usernames=[SimpleNamespace(username="a", active=False), SimpleNamespace(username="b", active=True)])),
            "@b"
        )
        self.assertEqual(mansiyon(SimpleNamespace(id=3, username=None, first_name="Ali", last_name="V")), "[Ali V](tg://user?id=3)")


if __name__ == "__main__":
    main()
