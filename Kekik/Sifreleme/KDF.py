# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from cryptography.hazmat.primitives          import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from hashlib                                 import pbkdf2_hmac, scrypt
from .Cipher                                 import to_bytes

class KDF:
    """Paroladan ya da ortak sırdan anahtar türetir (tek yönlü). `digest`: "md5", "sha1", "sha256", "sha384", "sha512"."""

    @staticmethod
    def hkdf(secret: str | bytes, salt: str | bytes = b"", info: str | bytes = b"", length: int = 32, digest: str = "sha256") -> bytes:
        return HKDF(getattr(hashes, digest.upper())(), length, to_bytes(salt), to_bytes(info)).derive(to_bytes(secret))

    @staticmethod
    def pbkdf2(password: str | bytes, salt: str | bytes, iterations: int, length: int = 32, digest: str = "sha256") -> bytes:
        return pbkdf2_hmac(digest, to_bytes(password), to_bytes(salt), iterations, length)

    @staticmethod
    def scrypt(password: str | bytes, salt: str | bytes, n: int, r: int = 8, p: int = 1, length: int = 32) -> bytes:
        # Varsayılan bellek sınırı (32 MB) büyük n'de hata verir: sınır işlemin kendi gereksinimidir
        return scrypt(to_bytes(password), salt=to_bytes(salt), n=n, r=r, p=p, maxmem=128 * r * (n + p + 2), dklen=length)
