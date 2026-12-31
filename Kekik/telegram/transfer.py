# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Büyük dosyanın Telegram'dan hızlı inmesi ve yüklenmesi: telethon parçaları sırayla ister, burada birkaç parça birden yoldadır. Başka veri
merkezindeki dosyada her parça ayrı bağlantıdan gelir."""

from telethon                     import TelegramClient
from telethon.errors              import FloodPremiumWaitError, FloodWaitError
from telethon.network             import MTProtoSender
from telethon.tl.functions.upload import SaveBigFilePartRequest
from telethon.tl.types            import InputFileBig
from inspect                      import isawaitable
from pathlib                      import Path
from secrets                      import randbits
import asyncio

PART     = 512 * 1024  # Telegram'ın kabul ettiği en büyük parça
PARALLEL = 4  # fazlası hızlandırmaz, Telegram'ı bekletmeye iter
BIG      = 10 * 1024 * 1024  # buna kadar olan dosya parçaların sıralı özetini ister, telethon'un kendi yolundan yüklenir
RETRIES  = 20


async def fast_download(client, message, path, progress=None) -> Path:
    """Mesajın dosyasını `path`e indirir. Dosya bitene dek yanında `.part` adıyla durur, yarıda kalırsa silinir. `progress(inen, toplam)`
    telethon'un `progress_callback`i gibi çağrılır. Fotoğraf telethon'un kendi yolundan iner."""
    path = Path(path)
    if not message.document:
        return Path(await client.download_media(message, file=str(path), progress_callback=progress))

    size, partial = message.document.size, path.with_name(f"{path.name}.part")
    try:
        with open(partial, "wb") as file:

            async def fetch(offset: int) -> None:
                async with source.iter_download(message, offset=offset, limit=1, request_size=PART) as chunks:
                    data = b"".join([chunk async for chunk in chunks])

                if len(data) != min(PART, size - offset):
                    raise OSError(f"dosya eksik indi: {offset}. bayttan sonra {len(data)} bayt geldi")

                file.seek(offset)
                file.write(data)

            if message.document.dc_id == client.session.dc_id:
                source = client
                await in_parts(size, fetch, progress)
            else:
                async with Connections(client, message.document.dc_id, min(PARALLEL, -(-size // PART))) as source:
                    await in_parts(size, fetch, progress)

        return partial.replace(path)
    finally:
        partial.unlink(missing_ok=True)


async def fast_upload(client, path, progress=None):
    """Dosyayı yükler; dönen değer `send_file`a ya da `InputMediaUploadedDocument`a dosya yolunun yerine verilir."""
    path = Path(path)
    size = path.stat().st_size
    if size <= BIG:
        return await client.upload_file(str(path), progress_callback=progress)

    file_id, count = randbits(63), -(-size // PART)
    with open(path, "rb") as file:

        async def send(offset: int) -> None:
            file.seek(offset)
            if not await client(SaveBigFilePartRequest(file_id, offset // PART, count, file.read(PART))):
                raise RuntimeError(f"Failed to upload file part {offset // PART}.")

        await in_parts(size, send, progress)

    return InputFileBig(file_id, count, path.name)


class Connections:
    """Başka veri merkezine aynı anda birkaç bağlantı. İndirmeyi telethon'un kendi kodu yürütür, bu sınıf istemcinin yerine geçip her parçaya
    boştaki bağlantıyı verir. telethon o merkeze tek bağlantı açar; paket kaybeden uzak yolda birkaç bağlantı tekinden çok hızlıdır,
    dörtten fazlası kazanç getirmez. İlk bağlantı telethon'undur, ötekiler onun anahtarını kullanır ve iş bitince kapanır."""

    def __init__(self, client, dc_id: int, count: int):
        self.client, self.dc_id, self.count = client, dc_id, count
        self.extra = []
        self.free  = asyncio.Queue()

    def __getattr__(self, name):
        return getattr(self.client, name)

    async def __aenter__(self):
        self.main = await self.client._borrow_exported_sender(self.dc_id)
        self.free.put_nowait(self.main)
        try:
            await asyncio.gather(*(self._open() for _ in range(self.count - 1)))
        except BaseException:
            await self.__aexit__()
            raise

        return self

    async def __aexit__(self, *_):
        try:
            await asyncio.gather(*(sender.disconnect() for sender in self.extra), return_exceptions=True)
        finally:
            await self.client._return_exported_sender(self.main)

    async def _open(self) -> None:
        client, dc = self.client, await self.client._get_dc(self.dc_id)
        sender     = MTProtoSender(self.main.auth_key, loggers=client._log)
        self.extra.append(sender)
        try:
            await sender.connect(client._connection(dc.ip_address, dc.port, dc.id, loggers=client._log, proxy=client._proxy, local_addr=client._local_addr))
        except Exception:  # Ek bağlantı açılmazsa dosya kalanlarla iner
            return

        self.free.put_nowait(sender)

    def iter_download(self, *args, **kwargs):
        return TelegramClient.iter_download(self, *args, **kwargs)

    def _iter_download(self, *args, **kwargs):
        return TelegramClient._iter_download(self, *args, **kwargs)

    async def _borrow_exported_sender(self, dc_id: int):
        return await (self.free.get() if dc_id == self.dc_id else self.client._borrow_exported_sender(dc_id))

    async def _return_exported_sender(self, sender) -> None:
        if sender is not self.main and sender not in self.extra:
            await self.client._return_exported_sender(sender)
        elif sender is self.main or sender.is_connected():
            self.free.put_nowait(sender)

    async def _call(self, sender, request):
        try:
            return await self.client._call(sender, request)
        except Exception:
            if sender not in self.extra or sender.is_connected():
                raise

            return await self.client._call(self.main, request)  # Ek bağlantı koptu: parçası telethon'un bağlantısından yeniden istenir


async def in_parts(size: int, work, progress) -> None:
    """`work(offset)` her parça için bir kez koşar, aynı anda en çok `PARALLEL` tanesi. Biri düşerse ötekiler durdurulur, hata çağırana döner."""
    offsets, done = iter(range(0, size, PART)), 0

    async def worker() -> None:
        nonlocal done
        for offset in offsets:
            await patient(work, offset)
            done += min(PART, size - offset)
            if progress and isawaitable(result := progress(done, size)):
                await result

    tasks = [asyncio.create_task(worker()) for _ in range(PARALLEL)]
    try:
        await asyncio.gather(*tasks)
    finally:
        for task in tasks:
            task.cancel()

        await asyncio.gather(*tasks, return_exceptions=True)


async def patient(work, offset: int) -> None:
    """Telegram bekle derse süre dolunca yalnız o parça yeniden istenir. Telethon kısa beklemeyi kendisi uyur, üst üste gelince pes edip
    `ValueError` verir."""
    left = RETRIES
    while True:
        try:
            return await work(offset)
        except (FloodWaitError, FloodPremiumWaitError) as error:
            await asyncio.sleep(error.seconds)
        except ValueError as error:
            left -= 1
            if not left or not str(error).startswith("Request was unsuccessful"):
                raise
