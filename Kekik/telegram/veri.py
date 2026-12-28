# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Üye tablosu: {uye_id, uye_nick, uye_adi, komut_say}. TinyDB ve MongoDB arkaları aynı şemayı ve yöntemleri taşır; kendi tablosu olan
bot sınıfı genişletir (`self.db` TinyDB, `self.collection` Mongo koleksiyonu). Yeni üye `komut_say` 0 ile girer, sonraki her
olayda bir artar."""

from pymongo            import AsyncMongoClient
from pymongo.collection import Collection
from tinydb             import TinyDB, Query
from tinydb.storages    import Storage
from functools          import cached_property
from tempfile           import NamedTemporaryFile
from pathlib            import Path
import asyncio, json, os, shutil


class UyeDB:
    async def uye_ver(self, uye_id) -> dict | None:
        raise NotImplementedError

    async def ekle(self, uye_id, uye_nick, uye_adi) -> None:
        raise NotImplementedError

    async def sil(self, uye_id) -> bool:
        raise NotImplementedError

    async def tum_uyeler(self) -> dict[int, dict]:
        """{uye_id: {uye_nick, uye_adi, komut_say}}; üye yoksa boş sözlük."""
        raise NotImplementedError

    async def ileti_ekle(self, yetkili: int, ileti_id: int, uye_id: int) -> None:
        """Yetkiliye giden kopyanın hangi üyeden geldiği."""
        raise NotImplementedError

    async def ileten_ver(self, yetkili: int, ileti_id: int) -> int | None:
        raise NotImplementedError

    async def kullanici_idleri(self) -> list[int]:
        return list(await self.tum_uyeler())


def _uye_satiri(kayit: dict) -> dict:
    return {"uye_nick" : kayit["uye_nick"], "uye_adi" : kayit["uye_adi"], "komut_say" : kayit["komut_say"]}


def dosya_yaz(yol: str | Path, metin: str) -> None:
    """Dosyayı bütün olarak değiştirir: yazma yarıda kesilirse önceki hâli kalır, izinleri korunur."""
    yol = Path(yol).resolve()
    # Geçici dosya aynı klasördedir: `replace` yalnız aynı dosya sisteminde bölünmez
    with NamedTemporaryFile("w", encoding="utf-8", dir=yol.parent, prefix=f"{yol.name}.", suffix=".tmp", delete=False) as gecici:
        try:
            gecici.write(metin)
            gecici.flush()
            os.fsync(gecici.fileno())
            gecici.close()
            if yol.exists():
                shutil.copymode(yol, gecici.name)

            os.replace(gecici.name, yol)
        except BaseException:
            os.unlink(gecici.name)
            raise


class AtomikJSON(Storage):
    """`TinyDB(dosya, storage=AtomikJSON)`: dosya bütün olarak değişir, yazma yarıda kesilirse önceki hâli kalır. `indent` okunur ama daha
    yavaş yazılan bir dosya verir."""

    def __init__(self, dosya: str | Path, indent: int | None = None):
        self.dosya  = Path(dosya).resolve()
        self.indent = indent

    def read(self) -> dict | None:
        try:
            return json.loads(self.dosya.read_text("utf-8") or "null")
        except FileNotFoundError:
            return None

    def write(self, data: dict) -> None:
        dosya_yaz(self.dosya, json.dumps(data, ensure_ascii=False, indent=self.indent))


class TinyUyeDB(UyeDB):
    """`@<ad>_DB.json`; tablo adı eski sınıf adıdır (`<Bot>DB`), var olan dosyalar olduğu gibi okunur."""

    def __init__(self, dosya: str, tablo: str):
        self.db                    = TinyDB(dosya, storage=AtomikJSON, indent=2)
        self.db.default_table_name = tablo
        self.sorgu                 = Query()

    async def uye_ver(self, uye_id) -> dict | None:
        return self.db.get(self.sorgu.uye_id == uye_id)

    async def ekle(self, uye_id, uye_nick, uye_adi) -> None:
        def isle(kayit):
            kayit |= {"uye_nick" : uye_nick, "uye_adi" : uye_adi, "komut_say" : kayit["komut_say"] + 1}

        # Her işlem dosyayı baştan okuyup yazar: var olan üye tek işlemde güncellenir, yalnız ilk gelişinde ikinci işlem gerekir
        if not self.db.update(isle, self.sorgu.uye_id == uye_id):
            self.db.insert({"uye_id" : uye_id, "uye_nick" : uye_nick, "uye_adi" : uye_adi, "komut_say" : 0})

    async def sil(self, uye_id) -> bool:
        return bool(self.db.remove(self.sorgu.uye_id == uye_id))

    async def tum_uyeler(self) -> dict[int, dict]:
        return {kayit["uye_id"] : _uye_satiri(kayit) for kayit in self.db.search(self.sorgu.uye_id.exists())}

    async def ileti_ekle(self, yetkili: int, ileti_id: int, uye_id: int) -> None:
        self.db.table("iletiler").insert({"yetkili" : yetkili, "ileti_id" : ileti_id, "uye_id" : uye_id})

    async def ileten_ver(self, yetkili: int, ileti_id: int) -> int | None:
        kayit = self.db.table("iletiler").get((self.sorgu.yetkili == yetkili) & (self.sorgu.ileti_id == ileti_id))
        return kayit["uye_id"] if kayit else None


class MongoUyeDB(UyeDB):
    """`Telegram` veritabanında botun adıyla koleksiyon. Eski kayıtlarda uye_id metin olabilir: sorgu iki türü de arar.
    Üyede başka alan tutan bot sınıfı genişletip yeni kaydın ek alanlarını `YENI_UYE`'ye yazar."""

    YENI_UYE : dict = {}

    def __init__(self, uri: str, koleksiyon: str, veritabani: str = "Telegram"):
        self.client                  = AsyncMongoClient(uri)
        self.collection : Collection = self.client[veritabani][koleksiyon]
        self.iletiler   : Collection = self.client[veritabani][f"{koleksiyon}_iletiler"]

    @cached_property
    def _ekleme(self) -> asyncio.Lock:
        return asyncio.Lock()

    @staticmethod
    def _kimlik(uye_id) -> dict:
        return {"uye_id" : {"$in" : [str(uye_id), int(uye_id)]}}

    async def uye_ver(self, uye_id) -> dict | None:
        return await self.collection.find_one(self._kimlik(uye_id), {"_id" : 0})

    async def ekle(self, uye_id, uye_nick, uye_adi) -> None:
        degisen = {"$set" : {"uye_nick" : uye_nick, "uye_adi" : uye_adi}, "$inc" : {"komut_say" : 1}}
        if (await self.collection.update_one(self._kimlik(uye_id), degisen)).matched_count:
            return

        # Yeni üyenin art arda gelen iki iletisi iki kayıt açmasın: ekleme sırayla, kaydın hâlâ olmadığı görülerek yapılır
        async with self._ekleme:
            if not (await self.collection.update_one(self._kimlik(uye_id), degisen)).matched_count:
                await self.collection.insert_one({"uye_id" : uye_id, "uye_nick" : uye_nick, "uye_adi" : uye_adi, "komut_say" : 0, **self.YENI_UYE})

    async def sil(self, uye_id) -> bool:
        return (await self.collection.delete_one(self._kimlik(uye_id))).deleted_count > 0

    async def tum_uyeler(self) -> dict[int, dict]:
        kayitlar = await self.collection.find({"uye_id" : {"$exists" : True}}, {"_id" : 0}).to_list(length=None)
        return {kayit["uye_id"] : _uye_satiri(kayit) for kayit in kayitlar}

    async def ileti_ekle(self, yetkili: int, ileti_id: int, uye_id: int) -> None:
        await self.iletiler.insert_one({"yetkili" : yetkili, "ileti_id" : ileti_id, "uye_id" : uye_id})

    async def ileten_ver(self, yetkili: int, ileti_id: int) -> int | None:
        kayit = await self.iletiler.find_one({"yetkili" : yetkili, "ileti_id" : ileti_id}, {"_id" : 0})
        return kayit["uye_id"] if kayit else None
