# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Üyenin mesajının yetkiliye iletilmesi ve yanıtın üyeye dönmesi."""

from telethon.errors import PeerIdInvalidError
from contextlib      import suppress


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
        return await self.db.ileten_ver(yetkili, kopya.id) or (kopya.forward.sender_id if kopya.forward else None)
