# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Üyenin mesajının yetkiliye iletilmesi, yanıtın üyeye dönmesi ve bir mesajın bütün üyelere yollanması."""

from telethon.errors import ChannelPrivateError, ForbiddenError, InputUserDeactivatedError, PeerIdInvalidError, RPCError, UserIdInvalidError, UserIsBlockedError, UserIsBotError
from Kekik.konsol    import konsol
from asyncio         import Semaphore, gather, sleep
from collections.abc import Awaitable, Callable, Iterable
from contextlib      import suppress
from typing          import NamedTuple

AYNI_ANDA  = 30  # Telegram'ın bot başına saniyelik sınırı; dolunca bir saniye beklenir
OLU_HESAP  = (InputUserDeactivatedError, PeerIdInvalidError, UserIdInvalidError)
KAPALI     = (UserIsBlockedError, ChannelPrivateError, ForbiddenError)  # ForbiddenError: yazmaya ya da iletinin türüne (fotoğraf, video) kapalı
KAPALI_RPC = ("TOPIC_CLOSED", "REPLY_TO_MONOFORUM_PEER_INVALID")  # Telethon'da kendi sınıfı olmayan aynı durum


class Gonderim(NamedTuple):
    giden    : int
    gitmeyen : int
    silinen  : int  # hesabı kapandığı için veritabanından düşen üye


def kapali_mi(hata: Exception) -> bool:
    """Alıcı botu engellemiş, gruptan çıkarmış ya da yazmaya kapatmış: gönderilemez, ama hata değildir."""
    return isinstance(hata, KAPALI) or (isinstance(hata, RPCError) and hata.message in KAPALI_RPC)


def yabanci_mi(hata: Exception) -> bool:
    """Alıcı bot hesabı ya da botun hiç görmediği biri (Telethon ikincisini yalnız iletisiyle ayırır): gönderilemez, ama hata değildir."""
    return isinstance(hata, UserIsBotError) or (isinstance(hata, ValueError) and "input entity" in str(hata))


class Iletim:
    """`Bot`'un yetkiliye iletme kuralı. Kopyada gönderen yerine mesajın ilk sahibi görünür: üye kanal gönderisi ya da başkasının mesajını
    ilettiyse veya hesabını gizlediyse kopyanın kimden geldiği üye veritabanına yazılır."""

    async def yetkiliye_ilet(self, event) -> None:
        for yetkili in self.ayar.yetkili:
            with suppress(PeerIdInvalidError, ValueError):
                kopya = await event.client.forward_messages(yetkili, event.message)
                if not kopya.forward or kopya.forward.sender_id != event.sender_id:
                    await self.db.ileti_ekle(yetkili, kopya.id, event.sender_id)

    async def ileten_uye(self, yetkili: int, kopya) -> int | None:
        """Yetkilideki kopyayı yollayan üye; kayıt yoksa kopyada görünen kişi, o da yoksa None."""
        if uye_id := await self.db.ileten_ver(yetkili, kopya.id):
            return uye_id

        return kopya.forward.sender_id if kopya.forward else None

    async def uyelere_yolla(self, uyeler: Iterable[int], yolla: Callable[[int], Awaitable]) -> Gonderim:
        """`yolla(uye_id)` her üye için koşar. Kapanmış hesap veritabanından silinir, tanınmayan alıcı bilgi, beklenmeyen hata
        hata olarak günlüğe yazılır, gönderim sürer."""
        sira = Semaphore(AYNI_ANDA)

        async def gonder(uye_id: int) -> tuple[bool, bool]:
            async with sira:
                if sira.locked():
                    await sleep(1)

                try:
                    await yolla(uye_id)
                    return True, False
                except OLU_HESAP:
                    return False, await self.db.sil(uye_id)
                except Exception as hata:
                    if yabanci_mi(hata):
                        konsol.log("Üyeye ulaşılamıyor", {"id" : str(uye_id), "tür" : type(hata).__name__})
                    elif not kapali_mi(hata):
                        konsol.log("Üyeye gönderilemedi", {"id" : str(uye_id), "tür" : type(hata).__name__, "hata" : str(hata)}, "hata")

                    return False, False

        sonuclar = await gather(*map(gonder, uyeler))
        giden    = sum(gitti for gitti, _ in sonuclar)

        return Gonderim(giden, len(sonuclar) - giden, sum(silindi for _, silindi in sonuclar))
