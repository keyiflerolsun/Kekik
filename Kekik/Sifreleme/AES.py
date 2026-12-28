# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from cryptography.exceptions                     import InvalidTag
from cryptography.hazmat.decrepit.ciphers.modes  import CFB, CFB8, OFB
from cryptography.hazmat.primitives.ciphers      import modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM as Context
from .Cipher                                     import Cipher, to_bytes

class AESECB(Cipher):
    """AES/ECB/PKCS7; IV almaz."""

    PADDED = True

class AESCBC(Cipher):
    """AES/CBC/PKCS7."""

    MODE   = modes.CBC
    PADDED = True

class AESCFB(Cipher):
    """AES/CFB, 128 bitlik parçayla (OpenSSL ve CryptoJS'in varsayılanı)."""

    MODE = CFB

class AESCFB8(Cipher):
    """AES/CFB, 8 bitlik parçayla."""

    MODE = CFB8

class AESOFB(Cipher):
    """AES/OFB."""

    MODE = OFB

class AESCTR(Cipher):
    """AES/CTR; IV 16 baytlık başlangıç sayacıdır."""

    MODE = modes.CTR

class AESGCM:
    """AES/GCM; şifreli veri `şifreli metin + 16 baytlık etiket` biçimindedir, etiket tutmazsa `ValueError`.
    `aad` şifrelenmeyen ama doğrulanan ek veridir. Sıra `(data, key, nonce, aad)`."""

    @staticmethod
    def encrypt(data: bytes, key: str | bytes, nonce: str | bytes, aad: bytes = b"") -> bytes:
        return Context(to_bytes(key)).encrypt(to_bytes(nonce), data, aad)

    @staticmethod
    def decrypt(data: bytes, key: str | bytes, nonce: str | bytes, aad: bytes = b"") -> bytes:
        try:
            return Context(to_bytes(key)).decrypt(to_bytes(nonce), data, aad)
        except InvalidTag:
            raise ValueError("GCM etiketi tutmadı") from None
