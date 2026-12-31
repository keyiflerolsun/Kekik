# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.telegram.sohbet: yanıt gerçek telethon dağıtımından geçer, ağ yok. `dosya_yaz` yarıda kesilen yazmada eski dosyayı korur."""

from Kekik.telegram    import dinle, dinleniyor_mu, dinleme_iptal, dosya_yaz
from pathlib           import Path
from telethon          import TelegramClient, events
from telethon.sessions import StringSession
from telethon.tl       import types
from tempfile          import TemporaryDirectory
from unittest          import IsolatedAsyncioTestCase, TestCase, main
from unittest.mock     import patch
import asyncio, os

UYE = 7


class DinleTesti(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = TelegramClient(StringSession(), 1, "x")
        self.client._mb_entity_cache.set_self_user(99, True, 1)
        self.goren = []

    async def bekle(self, sure=5):
        gorev = asyncio.create_task(dinle(self.client, UYE, sure))
        await asyncio.sleep(0)

        return gorev

    async def gelir(self, metin, kimden=UYE, grup=None):
        sohbet         = types.PeerChat(grup) if grup else types.PeerUser(kimden)
        olay           = types.UpdateNewMessage(types.Message(id=1, peer_id=sohbet, from_id=types.PeerUser(kimden), message=metin), 1, 1)
        olay._entities = {}
        await self.client._dispatch_update(olay)

    async def test_yalniz_uyenin_ozel_mesaji_yanittir(self):
        gorev = await self.bekle()
        await self.gelir("başkası", kimden=8)
        await self.gelir("grupta", grup=5)
        self.assertTrue(dinleniyor_mu(UYE))
        await self.gelir("yanıt")
        await self.gelir("sonraki")
        self.assertEqual((await gorev).message, "yanıt")
        self.assertFalse(dinleniyor_mu(UYE))
        self.assertEqual(self.client.list_event_handlers(), [])

    async def test_ayni_uye_iki_kez_dinlenmez(self):
        gorev = await self.bekle()
        self.assertIsNone(await dinle(self.client, UYE))
        await self.gelir("yanıt")
        self.assertEqual((await gorev).message, "yanıt")

    async def test_sure_dolunca_ve_iptalde_none(self):
        self.assertIsNone(await dinle(self.client, UYE, .01))
        gorev = await self.bekle()
        self.assertTrue(dinleme_iptal(UYE))
        self.assertFalse(dinleme_iptal(UYE))
        self.assertIsNone(await gorev)
        self.assertFalse(dinleme_iptal(UYE))
        self.assertEqual((dinleniyor_mu(UYE), self.client.list_event_handlers()), (False, []))

    async def test_yaniti_isteyen_eklenti_gorur_isteyen_suzer(self):
        async def gorur(event):
            self.goren.append(("görür", event.raw_text))

        async def suzer(event):
            self.goren.append(("süzer", event.raw_text))

        self.client.add_event_handler(gorur, events.NewMessage())
        self.client.add_event_handler(suzer, events.NewMessage(func=lambda event: not dinleniyor_mu(event.sender_id)))
        gorev = await self.bekle()
        await self.gelir("yanıt")
        await gorev
        await self.gelir("sonraki")
        self.assertEqual(self.goren, [("görür", "yanıt"), ("görür", "sonraki"), ("süzer", "sonraki")])


class DosyaYazTesti(TestCase):
    def test_yarida_kesilen_yazma_eskiyi_korur(self):
        with TemporaryDirectory() as klasor:
            dosya, bag = Path(klasor, "ayar.yml"), Path(klasor, "bag.yml")
            dosya_yaz(dosya, "eski")
            dosya.chmod(0o640)
            bag.symlink_to(dosya)
            with patch("Kekik.telegram.veri.os.fsync", side_effect=OSError("disk doldu")), self.assertRaises(OSError):
                dosya_yaz(bag, "yarım")

            self.assertEqual((dosya.read_text("utf-8"), sorted(os.listdir(klasor))), ("eski", ["ayar.yml", "bag.yml"]))

            dosya_yaz(bag, "yeni ğ")
            self.assertEqual((dosya.read_text("utf-8"), dosya.stat().st_mode & 0o777, bag.is_symlink()), ("yeni ğ", 0o640, True))


if __name__ == "__main__":
    main()
