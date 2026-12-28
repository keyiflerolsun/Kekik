# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from Crypto.Cipher import ARC4
from .Cipher       import to_bytes

class RC4:
    """RC4 akış şifresi; şifreleyen ve çözen aynı işlemdir. Sıra `(data, key)`, anahtar 1-256 bayttır."""

    @staticmethod
    def encrypt(data: bytes, key: str | bytes) -> bytes:
        return ARC4.new(to_bytes(key)).encrypt(data)

    decrypt = encrypt
