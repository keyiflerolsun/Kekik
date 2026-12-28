# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.telegram.transfer: gerçek telethon istemcisi koşar, sahte yalnız Telegram'a giden bağlantı. Yanıtlar karışık sırayla gelir."""

from Kekik.telegram               import fast_download, fast_upload
from telethon                     import TelegramClient
from telethon.errors              import FileReferenceExpiredError, FloodWaitError
from telethon.sessions            import StringSession
from telethon.tl.functions.upload import GetFileRequest
from telethon.tl.types            import Document, InputFile, InputFileBig, Message, MessageMediaDocument, PeerUser
from telethon.tl.types.storage    import FileUnknown
from telethon.tl.types.upload     import File
from datetime                     import datetime, timezone
from pathlib                      import Path
from random                       import Random
from tempfile                     import TemporaryDirectory
from unittest                     import IsolatedAsyncioTestCase, main
from unittest.mock                import MagicMock, patch
import asyncio

PART = 512 * 1024
NOW  = datetime(2027, 1, 1, tzinfo=timezone.utc)
real = asyncio.sleep


class Telegram:
    """Dosyayı tutan sunucu; yanıtı rastgele geciktirir. `errors[sıra]` o sıradaki isteğin yanıtıdır."""

    def __init__(self, content=b"", errors=None):
        self.content, self.errors, self.parts = content, errors or {}, {}
        self.count  = self.flying = self.most = 0
        self.random = Random(7)

    def send(self, request, ordered=False):
        self.count += 1
        return asyncio.ensure_future(self.answer(request, self.errors.get(self.count)))

    async def answer(self, request, error):
        self.flying += 1
        self.most    = max(self.most, self.flying)
        try:
            await real(self.random.random() / 200)
        finally:
            self.flying -= 1
        if isinstance(error, Exception):
            raise error
        if isinstance(request, GetFileRequest):
            return File(FileUnknown(), 0, self.content[request.offset:request.offset + request.limit] if error is None else error)
        if error is None:
            self.parts[request.file_part] = request.bytes
        return error is None


class TransferTest(IsolatedAsyncioTestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder, self.progress, self.slept = Path(folder.name), [], []

    def content(self, size: int) -> bytes:
        return Random(size).randbytes(size)

    async def run_with(self, telegram, work):
        client = TelegramClient(StringSession(), 1, "x")
        client.session.set_dc(2, "127.0.0.1", 443)

        async def sleep(seconds, *_):
            self.slept.append(seconds)
            await real(0)

        with patch.object(client, "_sender", MagicMock(send=telegram.send)), patch.object(client, "_loop", None), patch("asyncio.sleep", sleep):
            return await work(client)

    async def download(self, telegram, size=None) -> Path:
        document = Document(1, 1, b"", NOW, "video/mp4", len(telegram.content) if size is None else size, 2, [])
        message  = Message(5, PeerUser(1), NOW, "", media=MessageMediaDocument(document=document))
        return await self.run_with(telegram, lambda client: fast_download(client, message, self.folder / "film.mp4", self.note))

    def note(self, done, total):
        self.progress.append((done, total))

    async def test_karisik_gelen_parcalar_dogru_yere_yazilir(self):
        for size in (0, 1, PART, PART + 1, 9 * PART, 9 * PART + 12345):
            with self.subTest(size=size):
                telegram, self.progress = Telegram(self.content(size)), []
                path = await self.download(telegram)
                self.assertEqual(path.read_bytes(), telegram.content)
                self.assertEqual([item.name for item in self.folder.iterdir()], ["film.mp4"])
                self.assertEqual(telegram.count, -(-size // PART))
                self.assertLessEqual(telegram.most, 4)
                self.assertEqual(self.progress, sorted(self.progress))
                self.assertEqual(self.progress[-1:], [(size, size)] if size else [])

    async def test_yarim_kalan_indirme_dosya_birakmaz(self):
        (self.folder / "film.mp4").write_bytes("eski".encode())
        for error in (RuntimeError("koptu"), FileReferenceExpiredError(None), b"kisa"):
            with self.subTest(error=error), self.assertRaises(OSError if isinstance(error, bytes) else type(error)):
                telegram = Telegram(self.content(9 * PART), {4: error})
                telegram.errors |= {number : error for number in range(5, 40)} if isinstance(error, FileReferenceExpiredError) else {}
                await self.download(telegram)
            self.assertEqual([(item.name, item.read_bytes()) for item in self.folder.iterdir()], [("film.mp4", "eski".encode())])

    async def test_bekletmede_yalniz_o_parca_yeniden_istenir(self):
        telegram = Telegram(
            self.content(9 * PART),
            {3 : FloodWaitError(None, capture=900), **{number : FloodWaitError(None, capture=1) for number in range(5, 25)}}
        )
        path     = await self.download(telegram)
        self.assertEqual(path.read_bytes(), telegram.content)
        self.assertEqual(telegram.count, 9 + 21)
        self.assertGreaterEqual(max(self.slept), 890)

    async def upload(self, telegram, size: int):
        path = self.folder / "film.mp4"
        path.write_bytes(self.content(size))
        return await self.run_with(telegram, lambda client: fast_upload(client, path, self.note))

    async def test_buyuk_dosya_parcalariyla_yuklenir(self):
        size     = 21 * PART + 12345
        telegram = Telegram()
        file     = await self.upload(telegram, size)
        self.assertIsInstance(file, InputFileBig)
        self.assertEqual((file.parts, file.name), (22, "film.mp4"))
        self.assertEqual(b"".join(telegram.parts[number] for number in range(22)), self.content(size))
        self.assertEqual(telegram.most, 4)
        self.assertEqual((self.progress, self.progress[-1]), (sorted(self.progress), (size, size)))

    async def test_kucuk_dosya_telethonun_yolundan_gider(self):
        for size in (1, 20 * PART):
            telegram = Telegram()
            file     = await self.upload(telegram, size)
            self.assertIsInstance(file, InputFile)
            self.assertEqual(b"".join(telegram.parts[number] for number in sorted(telegram.parts)), self.content(size))
            self.assertEqual(telegram.most, 1)

    async def test_kabul_edilmeyen_parca_yuklemeyi_durdurur(self):
        telegram = Telegram(errors={6: False})
        with self.assertRaisesRegex(RuntimeError, "Failed to upload file part"):
            await self.upload(telegram, 40 * PART)
        self.assertLess(telegram.count, 15)
        self.assertEqual(telegram.flying, 0)


if __name__ == "__main__":
    main()
