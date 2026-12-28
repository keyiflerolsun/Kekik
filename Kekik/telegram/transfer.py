# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Büyük dosyanın Telegram'dan hızlı inmesi ve yüklenmesi: telethon parçaları sırayla ister, burada aynı bağlantıda birkaç parça birden yoldadır."""

from telethon.errors              import FloodPremiumWaitError, FloodWaitError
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
                async with client.iter_download(message, offset=offset, limit=1, request_size=PART) as chunks:
                    data = b"".join([chunk async for chunk in chunks])
                if len(data) != min(PART, size - offset):
                    raise OSError(f"dosya eksik indi: {offset}. bayttan sonra {len(data)} bayt geldi")
                file.seek(offset)
                file.write(data)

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
