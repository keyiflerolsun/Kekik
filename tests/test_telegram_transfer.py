# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.telegram.transfer: gerçek telethon istemcisi koşar, sahte yalnız Telegram'a giden bağlantı. Yanıtlar karışık sırayla gelir."""

from Kekik.telegram               import fast_download, fast_upload
from telethon                     import TelegramClient
from telethon.errors              import FileReferenceExpiredError, FloodWaitError
from telethon.sessions            import StringSession
from telethon.tl.functions        import InvokeWithLayerRequest
from telethon.tl.functions.auth   import ExportAuthorizationRequest
from telethon.tl.functions.help   import GetConfigRequest
from telethon.tl.functions.upload import GetFileRequest
from telethon.tl.types            import DcOption, Document, InputFile, InputFileBig, Message, MessageMediaDocument, PeerUser
from telethon.tl.types.auth       import ExportedAuthorization
from telethon.tl.types.storage    import FileUnknown
from telethon.tl.types.upload     import File
from datetime                     import datetime, timezone
from pathlib                      import Path
from random                       import Random
from tempfile                     import TemporaryDirectory
from types                        import SimpleNamespace
from unittest                     import IsolatedAsyncioTestCase, main
from unittest.mock                import MagicMock, patch
import asyncio, time

PART = 512 * 1024
NOW  = datetime(2027, 1, 1, tzinfo=timezone.utc)
real = asyncio.sleep

# Başka merkeze ilk bağlantının kuruluşunda sorulanlar
SETUP = {
    GetConfigRequest           : SimpleNamespace(dc_options=[DcOption(1, "127.0.0.1", 443)]),
    ExportAuthorizationRequest : ExportedAuthorization(1, b""),
    InvokeWithLayerRequest     : None,
}


class Telegram:
    """Dosyayı tutan sunucu; yanıtı rastgele geciktirir. `errors[sıra]` o sıradaki isteğin yanıtıdır."""

    def __init__(self, content=b"", errors=None, broken=None):
        self.content, self.errors, self.broken, self.parts = content, errors or {}, broken or {}, {}
        self.count  = self.flying = self.most = 0
        self.random = Random(7)

    def send(self, request, ordered=False):
        if type(request) in SETUP:
            return asyncio.ensure_future(real(0, SETUP[type(request)]))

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


class Sender:
    """Başka merkeze açılan bağlantı. `telegram.broken[sıra]` onun kaçıncı parçada koptuğudur, 0 hiç açılmadığı."""

    def __init__(self, telegram, auth_key, number: int):
        self.telegram, self.auth_key, self.number = telegram, auth_key or object(), number
        self.open, self.parts = False, 0

    async def connect(self, _):
        if self.telegram.broken.get(self.number) == 0:
            raise ConnectionError("Connection to Telegram failed 5 time(s)")

        self.open = True

    async def disconnect(self):
        self.open = False

    def is_connected(self) -> bool:
        return self.open

    def send(self, request, ordered=False):
        if isinstance(request, GetFileRequest):
            self.parts += 1
            if self.parts == self.telegram.broken.get(self.number):
                self.open = False

            if not self.open:
                raise ConnectionError("Cannot send requests while disconnected")

        return self.telegram.send(request)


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

        # Telethon beklemenin bitişini saatle tutar: sahte uyku saati de ilerletir, yoksa parça sonsuza dek yeniden istenir
        clock = time.time

        waits = patch.multiple("asyncio", sleep=sleep), patch.multiple("time", time=lambda: clock() + sum(self.slept))

        with waits[0], waits[1], patch.object(client, "_sender", MagicMock(send=telegram.send)), patch.object(client, "_loop", None):
            try:
                return await work(client)
            finally:
                self.borrowed = [state._n for state, _ in client._borrowed_senders.values()]

    async def download(self, telegram, size=None, dc_id=2) -> Path:
        document = Document(1, 1, b"", NOW, "video/mp4", len(telegram.content) if size is None else size, dc_id, [])
        message  = Message(5, PeerUser(1), NOW, "", media=MessageMediaDocument(document=document))

        return await self.run_with(telegram, lambda client: fast_download(client, message, self.folder / "film.mp4", self.note))

    async def download_far(self, telegram) -> tuple[Path, list]:
        """Dosya başka merkezde: açılan bağlantılar da döner, sonuncusu hariç hepsi `fast_download`ın."""
        senders = []

        def connect(auth_key, **options):
            if "updates_queue" in options:  # İstemcinin kendi merkezine bağlantısı
                return MagicMock()

            senders.append(Sender(telegram, auth_key, len(senders)))

            return senders[-1]

        with patch("telethon.client.telegrambaseclient.MTProtoSender", connect), patch("Kekik.telegram.transfer.MTProtoSender", connect):
            try:
                return await self.download(telegram, dc_id=1), senders
            finally:
                self.assertEqual([sender.open for sender in senders[1:]], [False] * (len(senders) - 1))
                self.assertEqual(self.borrowed, [0])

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
                telegram         = Telegram(self.content(9 * PART), {4: error})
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

    async def test_uzak_merkezden_parcalar_ayri_baglantilardan_gelir(self):
        for size, count in ((1, 1), (3 * PART, 3), (40 * PART + 12345, 4)):
            with self.subTest(size=size):
                telegram      = Telegram(self.content(size))
                path, senders = await self.download_far(telegram)
                self.assertEqual(path.read_bytes(), telegram.content)
                self.assertEqual(len(senders), count)
                self.assertEqual(len({sender.auth_key for sender in senders}), 1)
                self.assertTrue(all(sender.parts for sender in senders))
                self.assertLessEqual(telegram.most, 4)
                self.assertEqual(sum(sender.parts for sender in senders), -(-size // PART))

    async def test_kopan_ek_baglantinin_parcasi_yeniden_istenir(self):
        for broken in ({2 : 3}, {1 : 1, 2 : 2, 3 : 5}, {1 : 0}, {1 : 0, 2 : 0, 3 : 0}):
            with self.subTest(broken=broken):
                telegram = Telegram(self.content(40 * PART + 12345), {7 : FloodWaitError(None, capture=900)}, broken)
                path, _  = await self.download_far(telegram)
                self.assertEqual(path.read_bytes(), telegram.content)
                self.assertEqual(telegram.count, 41 + 1)

    async def test_uzak_merkezde_hata_baglantilari_acik_birakmaz(self):
        for telegram in (Telegram(self.content(40 * PART), {9 : RuntimeError("koptu")}), Telegram(self.content(40 * PART), broken={0 : 4})):
            with self.subTest(broken=telegram.broken), self.assertRaises((RuntimeError, ConnectionError)):
                await self.download_far(telegram)

            self.assertEqual((list(self.folder.iterdir()), telegram.flying), ([], 0))

    async def test_iptal_edilen_indirme_baglanti_ve_dosya_birakmaz(self):
        telegram = Telegram(self.content(40 * PART))
        task     = asyncio.create_task(self.download_far(telegram))
        while telegram.count < 10:
            await real(0)

        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task

        self.assertLess(telegram.count, 40)
        self.assertEqual((list(self.folder.iterdir()), telegram.flying), ([], 0))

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
