# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.telegram: AYAR okuması, üye tablosu (TinyDB ve Mongo sözleşmesi), bot adının sorgusu, olay yardımcıları. Ağ yok; botun
kendisi `test_telegram_bot.py`'de."""

from unittest       import IsolatedAsyncioTestCase, TestCase, main
from unittest.mock  import AsyncMock, MagicMock, patch
from Kekik.telegram import ayar, Ayar, TinyUyeDB, MongoUyeDB, nick_ver, mansiyon
from types          import SimpleNamespace
from tempfile       import TemporaryDirectory
from pathlib        import Path
import io, json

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
            okunan = Ayar.oku(yol)
            self.assertEqual((okunan.api_id, okunan.yetkili, okunan.log_id), (12345, (7,), -100123))
            self.assertEqual((okunan.zorunlu_kanal, okunan.mongo_db, okunan.ham["Ozel"]), ("KekikKanal", None, {"anahtar" : 1}))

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


class GetMe(TestCase):
    def test_ad_tokendan_ve_hata_tokensiz(self):
        yanit                        = MagicMock()
        yanit.__enter__.return_value = io.BytesIO(b'{"ok": true, "result": {"username": "keyifRobot"}}')
        with patch.object(ayar.urllib.request, "urlopen", return_value=yanit) as acik:
            self.assertEqual(ayar.kullanici_adi("123:gizli"), "keyifRobot")
            self.assertIn("bot123:gizli/getMe", acik.call_args.args[0])
        with patch.object(ayar.urllib.request, "urlopen", side_effect=OSError("https://api.telegram.org/bot123:gizli/getMe")):
            with self.assertRaises(RuntimeError) as hata:
                ayar.kullanici_adi("123:gizli")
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
