# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.telegram: AYAR okuması, üye tablosu (TinyDB ve Mongo sözleşmesi), bot adının sorgusu, olay yardımcıları. Ağ yok; botun
kendisi `test_telegram_bot.py`'de."""

from unittest          import IsolatedAsyncioTestCase, TestCase, main
from http.server       import BaseHTTPRequestHandler, HTTPServer
from threading         import Thread
from unittest.mock     import AsyncMock, patch
from Kekik.telegram    import ayar, Ayar, TinyUyeDB, MongoUyeDB, duz_metin, nick_ver, mansiyon, arama_mi, sayfa, AtomikJSON
from types             import SimpleNamespace
from tempfile          import TemporaryDirectory
from pathlib           import Path
from random            import Random
from tinydb            import TinyDB
from tinydb.operations import increment
import asyncio, json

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
            # Tek üyede de sözlük döner.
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


    async def test_eski_yolla_ayni_dosya(self):
        """Üç ayrı işlem yapan önceki kayıt yoluyla aynı olaylar aynı dosyayı bırakır; var olan üye tek yazmayla güncellenir."""
        async def eski_ekle(db, uye_id, uye_nick, uye_adi):
            if not await db.uye_ver(uye_id):
                db.db.insert({"uye_id" : uye_id, "uye_nick" : uye_nick, "uye_adi" : uye_adi, "komut_say" : 0})
                return

            db.db.update({"uye_nick" : uye_nick, "uye_adi" : uye_adi}, db.sorgu.uye_id == uye_id)
            db.db.update(increment("komut_say"), db.sorgu.uye_id == uye_id)

        rastgele = Random(7)
        with TemporaryDirectory() as klasor:
            eski, yeni = Path(klasor, "eski.json"), Path(klasor, "yeni.json")
            # Önceki sürümün yazdığı dosya olduğu gibi okunur ve aynı biçimde yazılır
            TinyDB(eski, encoding="utf-8", ensure_ascii=False, indent=2).table("OrnekRobotDB").insert(
                {"uye_id" : 1, "uye_nick" : None, "uye_adi" : "Şükrü", "komut_say" : 4}
            )
            yeni.write_bytes(eski.read_bytes())
            eski_db, yeni_db = TinyUyeDB(str(eski), "OrnekRobotDB"), TinyUyeDB(str(yeni), "OrnekRobotDB")
            eski_db.db.table("Baska").insert({"a" : 1})
            yeni_db.db.table("Baska").insert({"a" : 1})
            for _ in range(200):
                uye = rastgele.randint(1, 12), rastgele.choice([None, "@ali", "@ışık"]), rastgele.choice(["Ali", "Çağ 🐦", ""])
                await eski_ekle(eski_db, *uye)
                await yeni_db.ekle(*uye)

            self.assertEqual(eski.read_bytes(), yeni.read_bytes())

            with patch.object(yeni_db.db.storage, "write", wraps=yeni_db.db.storage.write) as yaz:
                await yeni_db.ekle(1, "@ali", "Ali")
                self.assertEqual(yaz.call_count, 1)

    async def test_yarida_kesilen_yazma_dosyayi_bozmaz(self):
        with TemporaryDirectory() as klasor:
            dosya = Path(klasor, "db.json")
            db    = TinyUyeDB(str(dosya), "OrnekRobotDB")
            await db.ekle(5, "@ali", "Ali")
            dosya.chmod(0o640)
            await db.ekle(5, "@ali", "Ali")
            self.assertEqual(dosya.stat().st_mode & 0o777, 0o640)

            onceki = dosya.read_bytes()
            for yer in ("Kekik.telegram.veri.json.dumps", "Kekik.telegram.veri.os.replace"):
                with self.subTest(yer), patch(yer, side_effect=OSError("disk doldu")), self.assertRaises(OSError):
                    await db.ekle(5, "@ali", "Ali")

                self.assertEqual(dosya.read_bytes(), onceki)
                self.assertEqual([yol.name for yol in Path(klasor).iterdir()], ["db.json"])   # yarım dosya kalmaz


class Depo(TestCase):
    def test_tinydb_deposu(self):
        with TemporaryDirectory() as klasor:
            dosya = Path(klasor, "veri.json")
            TinyDB(dosya, storage=AtomikJSON).insert({"ad" : "Çağ"})
            self.assertEqual(dosya.read_text("utf-8"), '{"_default": {"1": {"ad": "Çağ"}}}')
            dosya.write_text("")   # elle boşaltılmış dosya boş depodur
            self.assertEqual(TinyDB(dosya, storage=AtomikJSON).all(), [])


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
        await asyncio.sleep(0)  # ağ beklemesi: eşzamanlı çağrılar araya girer
        self.kayitlar.append(dict(kayit))

    async def update_one(self, sorgu, islem):
        for kayit in self._uyar(sorgu)[:1]:
            kayit.update(islem.get("$set", {}))
            for alan, artis in islem.get("$inc", {}).items():
                kayit[alan] += artis

        await asyncio.sleep(0)

        return SimpleNamespace(matched_count=len(self._uyar(sorgu)[:1]))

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

    async def test_yeni_uyenin_ek_alanlari(self):
        class VipDB(MongoUyeDB):
            YENI_UYE = {"uye_vip" : {"durum" : False}}

        db            = VipDB("mongodb://127.0.0.1:1", "OrnekRobot")
        db.collection = SahteKoleksiyon()
        await db.ekle(5, "@ali", "Ali")
        db.collection.kayitlar[0]["uye_vip"] = {"durum" : True}
        await db.ekle(5, "@ali", "Ali")
        await db.ekle(6, "@can", "Can")
        # Ek alan yalnız yeni kayda yazılır, var olan üyeninki ezilmez
        self.assertEqual([(kayit["komut_say"], kayit["uye_vip"]["durum"]) for kayit in db.collection.kayitlar], [(1, True), (0, False)])

    async def test_ayni_anda_gelen_iletiler_tek_kayit(self):
        db            = MongoUyeDB("mongodb://127.0.0.1:1", "OrnekRobot")
        db.collection = SahteKoleksiyon()
        await asyncio.gather(*(db.ekle(5, "@ali", "Ali") for _ in range(4)))
        self.assertEqual([(kayit["uye_id"], kayit["komut_say"]) for kayit in db.collection.kayitlar], [(5, 3)])


class GetMe(TestCase):
    def test_ad_tokendan_ve_hata_tokensiz(self):
        istenen = []

        class Ucu(BaseHTTPRequestHandler):
            def do_GET(self):
                istenen.append(self.path)
                self.send_response(200 if "dogru" in self.path else 401)
                self.end_headers()
                self.wfile.write(b'{"ok": true, "result": {"username": "keyifRobot"}}')

            def log_message(self, *_):
                pass

        with HTTPServer(("127.0.0.1", 0), Ucu) as sunucu:
            Thread(target=sunucu.serve_forever, daemon=True).start()
            with patch.object(ayar, "GET_ME", f"http://127.0.0.1:{sunucu.server_port}/bot{{token}}/getMe"):
                self.assertEqual(ayar.kullanici_adi("123:dogru"), "keyifRobot")
                with self.assertRaises(RuntimeError) as red:
                    ayar.kullanici_adi("123:gizli")

                sunucu.shutdown()
                sunucu.socket.close()
                with self.assertRaises(RuntimeError) as kapali:
                    ayar.kullanici_adi("123:gizli")

        self.assertEqual(istenen, ["/bot123:dogru/getMe", "/bot123:gizli/getMe"])
        self.assertNotIn("gizli", f"{red.exception}{kapali.exception}")


class Uye(TestCase):
    def test_nick_ve_mansiyon(self):
        self.assertEqual(
            nick_ver(SimpleNamespace(username=None, usernames=[SimpleNamespace(username="a", active=False), SimpleNamespace(username="b", active=True)])),
            "@b"
        )
        self.assertEqual(mansiyon(SimpleNamespace(id=3, username=None, first_name="Ali", last_name="V")), "[Ali V](tg://user?id=3)")

    def test_duz_metin(self):
        for metin, beklenen in (("Ayşe", "Ayşe"), ("**Ay_şe**", "Ayşe"), ("[ev](tg://x) `kod`", "ev(tg://x) kod"), ("__", ""), (None, "")):
            self.assertEqual(duz_metin(metin), beklenen)

    def test_sayfa(self):
        ondan = list(range(10))
        for adet, sayfalar in ((0, [[]]), (7, [ondan[:7]]), (10, [ondan]), (11, [ondan, [10]]), (20, [ondan, list(range(10, 20))])):
            with self.subTest(adet):
                liste, bas, gelen = list(range(adet)), 0, []
                while True:
                    dilim, bas = sayfa(liste, bas)
                    gelen.append(dilim)
                    if not bas:
                        break

                self.assertEqual(gelen, sayfalar)   # tam dolan son sayfadan sonra boş sayfa istenmez

    def test_arama_mi(self):
        def uyar(metin="ev", ozel=True, yanit=False, **alanlar):
            ileti = SimpleNamespace(**{"media" : None, "via_bot_id" : None, "fwd_from" : None, **alanlar})
            return arama_mi(SimpleNamespace(raw_text=metin, is_private=ozel, is_reply=yanit, message=ileti))

        self.assertTrue(uyar())
        self.assertTrue(uyar("yüzüklerin efendisi"))
        for degil in (
            uyar("/start"), uyar("a"), uyar(""), uyar(None), uyar("x" * 65), uyar("iki\nsatır"), uyar(ozel=False), uyar(yanit=True),
            uyar(media=1), uyar(via_bot_id=1), uyar(fwd_from=1),
        ):
            self.assertFalse(degil)


if __name__ == "__main__":
    main()
