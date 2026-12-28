# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from cryptography.hazmat.decrepit.ciphers.algorithms import TripleDES
from cryptography.hazmat.primitives.ciphers.modes    import CBC
from .Cipher                                         import Cipher

class DES3ECB(Cipher):
    """3DES/ECB/PKCS7; anahtar 16 ya da 24 bayttır, IV almaz."""

    ALGORITHM = TripleDES
    PADDED    = True

    @staticmethod
    def expand_key(key: bytes) -> bytes:
        return key + key[:8] if len(key) == 16 else key

class DES3CBC(DES3ECB):
    """3DES/CBC/PKCS7; anahtar 16 ya da 24, IV 8 bayttır."""

    MODE = CBC

class DESECB(DES3ECB):
    """DES/ECB/PKCS7; anahtar 8 bayttır, IV almaz."""

    @staticmethod
    def expand_key(key: bytes) -> bytes:
        # Üç anahtarı aynı olan 3DES, DES'in kendisidir
        return key * 3

class DESCBC(DESECB):
    """DES/CBC/PKCS7; anahtar ve IV 8 bayttır."""

    MODE = CBC
