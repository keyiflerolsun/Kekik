# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from cryptography.hazmat.primitives         import ciphers
from cryptography.hazmat.primitives.ciphers import algorithms, modes

def to_bytes(value: str | bytes) -> bytes:
    """Metin UTF-8 sayılır; başka kodlamadaki anahtar bayt olarak verilir."""
    return value.encode("utf-8") if isinstance(value, str) else value

def pad(data: bytes, size: int) -> bytes:
    """PKCS7 dolgusu."""
    count = size - len(data) % size
    return data + bytes((count,)) * count

def unpad(data: bytes, size: int) -> bytes:
    count = data[-1] if data else 0
    if not 1 <= count <= size or not data.endswith(bytes((count,)) * count):
        raise ValueError("PKCS7 dolgusu bozuk")

    return data[:-count]

class Cipher:
    """Hazır anahtarla şifrelemenin ortak gövdesi: alt sınıf algoritmasını, kipini ve dolguyu söyler.
    Veri ve sonuç bayttır; bozuk dolgu, yanlış anahtar ya da IV boyu `ValueError` verir.
    Sıra `(data, key, iv)`: paroladan anahtar türeten CryptoJS'te parola önce gelir."""

    ALGORITHM = algorithms.AES
    MODE      = modes.ECB
    PADDED    = False

    @staticmethod
    def expand_key(key: bytes) -> bytes:
        return key

    @classmethod
    def create(cls, key: str | bytes, iv: str | bytes | None) -> ciphers.Cipher:
        if (iv is None) != (cls.MODE is modes.ECB):
            raise ValueError(f"{cls.__name__} IV {'ister' if iv is None else 'almaz'}")

        mode = cls.MODE() if iv is None else cls.MODE(to_bytes(iv))

        return ciphers.Cipher(cls.ALGORITHM(cls.expand_key(to_bytes(key))), mode)

    @classmethod
    def encrypt(cls, data: bytes, key: str | bytes, iv: str | bytes | None = None) -> bytes:
        if cls.PADDED:
            data = pad(data, cls.ALGORITHM.block_size // 8)

        context = cls.create(key, iv).encryptor()

        return context.update(data) + context.finalize()

    @classmethod
    def decrypt(cls, data: bytes, key: str | bytes, iv: str | bytes | None = None) -> bytes:
        context = cls.create(key, iv).decryptor()
        data    = context.update(data) + context.finalize()

        return unpad(data, cls.ALGORITHM.block_size // 8) if cls.PADDED else data
