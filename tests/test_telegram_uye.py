# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.telegram.uye: zorunlu kanal üyeliği, buton matrisi, mesaj sınırı ve satır içi sonucun resmi."""

from datetime          import datetime, timezone
from Kekik.telegram    import data_buttons, kanal_uyesi_mi, kapak, kisalt
from telethon          import TelegramClient
from telethon.errors   import FloodWaitError, UserNotParticipantError
from telethon.sessions import StringSession
from telethon.tl       import types
from unittest          import IsolatedAsyncioTestCase, main
from unittest.mock     import MagicMock, patch
import asyncio


class UyelikTesti(IsolatedAsyncioTestCase):
    async def test_kanal_adi_bir_kez_sorulur(self):
        """Gerçek telethon istek yolu; sahte yalnız Telegram'a giden bağlantı."""
        istemci, giden = TelegramClient(StringSession(), 1, "x"), []
        uye            = types.channels.ChannelParticipant(types.ChannelParticipant(9, datetime.now(timezone.utc)), chats=[], users=[])
        kanal          = types.Channel(5, "Kanal", types.ChatPhotoEmpty(), datetime.now(timezone.utc), access_hash=1, username="KekikKanal")
        yanitlar       = {
            "ResolveUsernameRequest" : types.contacts.ResolvedPeer(types.PeerChannel(5), [kanal], []),
            "GetUsersRequest"        : [types.User(9, access_hash=1)],
            "GetParticipantRequest"  : uye
        }

        def yolla(istek, ordered=False):
            giden.append(ad := type(istek).__name__)
            sonuc = asyncio.get_running_loop().create_future()
            sonuc.set_exception(yanitlar[ad]) if isinstance(yanitlar[ad], Exception) else sonuc.set_result(yanitlar[ad])

            return sonuc

        with patch.object(istemci, "_sender", MagicMock(send=yolla)), patch.object(istemci, "_loop", None), patch("Kekik.telegram.uye.konsol") as konsol:
            for _ in range(3):
                self.assertTrue(await kanal_uyesi_mi(istemci, "KekikKanal", 9))

            self.assertEqual((giden.count("ResolveUsernameRequest"), giden.count("GetParticipantRequest")), (1, 3))

            yanitlar["GetParticipantRequest"] = UserNotParticipantError(request=None)
            self.assertFalse(await kanal_uyesi_mi(istemci, "KekikKanal", 9))
            konsol.log.assert_not_called()

            yanitlar["GetParticipantRequest"] = FloodWaitError(request=None, capture=900)
            self.assertTrue(await kanal_uyesi_mi(istemci, "KekikKanal", 9))
            konsol.log.assert_called_once()

    def test_veri_butonlari(self):
        self.assertEqual(data_buttons({}), [])
        rows = data_buttons({"Bir" : 1, "İki" : "iki", "Üç" : "ü"})
        self.assertEqual([[(button.text, button.type.data) for button in row] for row in rows], [[("Bir", b"1"), ("İki", b"iki")], [("Üç", "ü".encode())]])

    def test_kisalt(self):
        self.assertEqual(kisalt("a" * 4095), "a" * 4095)
        self.assertEqual(kisalt("a" * 4096), "a" * 4090 + "…………")
        self.assertEqual(kisalt("ab cd ef gh", 10), "ab c…………")

    def test_kapak(self):
        resim = kapak("https://ornek.com/a.jpg")
        self.assertEqual((resim.url, resim.mime_type, resim.size, resim.attributes), ("https://ornek.com/a.jpg", "image/jpeg", 0, []))
        self.assertTrue(bytes(resim))


if __name__ == "__main__":
    main()
