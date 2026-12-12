# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Üye tablosu: {uye_id, uye_nick, uye_adi, komut_say}. TinyDB ve MongoDB arkaları aynı şemayı ve yöntemleri taşır; kendi tablosu olan
bot sınıfı genişletir (`self.db` TinyDB, `self.collection` Mongo koleksiyonu). Yeni üye `komut_say` 0 ile girer, sonraki her
olayda bir artar."""

from pymongo            import AsyncMongoClient
from pymongo.collection import Collection
from tinydb             import TinyDB, Query
from tinydb.operations  import increment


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

    async def kullanici_idleri(self) -> list[int]:
        return list(await self.tum_uyeler())


def _uye_satiri(kayit: dict) -> dict:
    return {"uye_nick" : kayit["uye_nick"], "uye_adi" : kayit["uye_adi"], "komut_say" : kayit["komut_say"]}


class TinyUyeDB(UyeDB):
    """`@<ad>_DB.json`; tablo adı eski sınıf adıdır (`<Bot>DB`), var olan dosyalar olduğu gibi okunur."""

    def __init__(self, dosya: str, tablo: str):
        self.db                    = TinyDB(dosya, encoding="utf-8", ensure_ascii=False, indent=2, sort_keys=False)
        self.db.default_table_name = tablo
        self.sorgu                 = Query()

    async def uye_ver(self, uye_id) -> dict | None:
        return self.db.get(self.sorgu.uye_id == uye_id)

    async def ekle(self, uye_id, uye_nick, uye_adi) -> None:
        if not await self.uye_ver(uye_id):
            self.db.insert({"uye_id" : uye_id, "uye_nick" : uye_nick, "uye_adi" : uye_adi, "komut_say" : 0})
            return

        self.db.update({"uye_nick" : uye_nick, "uye_adi" : uye_adi}, self.sorgu.uye_id == uye_id)
        self.db.update(increment("komut_say"), self.sorgu.uye_id == uye_id)

    async def sil(self, uye_id) -> bool:
        return bool(self.db.remove(self.sorgu.uye_id == uye_id))

    async def tum_uyeler(self) -> dict[int, dict]:
        return {kayit["uye_id"] : _uye_satiri(kayit) for kayit in self.db.search(self.sorgu.uye_id.exists())}


class MongoUyeDB(UyeDB):
    """`Telegram` veritabanında botun adıyla koleksiyon. Eski kayıtlarda uye_id metin olabilir: sorgu iki türü de arar."""

    def __init__(self, uri: str, koleksiyon: str, veritabani: str = "Telegram"):
        self.client                  = AsyncMongoClient(uri)
        self.collection : Collection = self.client[veritabani][koleksiyon]

    @staticmethod
    def _kimlik(uye_id) -> dict:
        return {"uye_id" : {"$in" : [str(uye_id), int(uye_id)]}}

    async def uye_ver(self, uye_id) -> dict | None:
        return await self.collection.find_one(self._kimlik(uye_id), {"_id" : 0})

    async def ekle(self, uye_id, uye_nick, uye_adi) -> None:
        if not await self.uye_ver(uye_id):
            await self.collection.insert_one({"uye_id" : uye_id, "uye_nick" : uye_nick, "uye_adi" : uye_adi, "komut_say" : 0})
            return

        await self.collection.update_one(
            self._kimlik(uye_id),
            {"$set" : {"uye_nick" : uye_nick, "uye_adi" : uye_adi}, "$inc" : {"komut_say" : 1}},
        )

    async def sil(self, uye_id) -> bool:
        return (await self.collection.delete_one(self._kimlik(uye_id))).deleted_count > 0

    async def tum_uyeler(self) -> dict[int, dict]:
        kayitlar = await self.collection.find({"uye_id" : {"$exists" : True}}, {"_id" : 0}).to_list(length=None)
        return {kayit["uye_id"] : _uye_satiri(kayit) for kayit in kayitlar}
