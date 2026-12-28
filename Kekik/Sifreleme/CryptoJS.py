# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from base64        import b64decode, b64encode
from Crypto.Cipher import AES
from hashlib       import md5
from os            import urandom

class CryptoJS:
    """CryptoJS'in parolayla AES çıktısı (AES/CBC/PKCS7): `Salted__` + tuz + şifreli metin, Base64.
    ! » https://gist.github.com/thackerronak/554c985c3001b16810af5fc0eb5c358f"""

    @staticmethod
    def evp_kdf(password: bytes, salt: bytes, key_size: int = 32, iv_size: int = 16) -> tuple[bytes, bytes]:
        """Paroladan anahtar ve IV türetir (OpenSSL EVP_BytesToKey, MD5)."""
        derived = block = b""
        while len(derived) < key_size + iv_size:
            block       = md5(block + password + salt).digest()
            derived += block

        return derived[:key_size], derived[key_size:key_size + iv_size]

    @staticmethod
    def seal(password: str, plain_text: str, salt: bytes) -> tuple[bytes, bytes]:
        """(şifreli metin, IV)"""
        key, iv = CryptoJS.evp_kdf(password.encode("utf-8"), salt)
        text   = plain_text.encode("utf-8")
        padding   = AES.block_size - len(text) % AES.block_size

        return AES.new(key, AES.MODE_CBC, iv).encrypt(text + bytes([padding]) * padding), iv

    @staticmethod
    def open(password: str, cipher_text: bytes, salt: bytes) -> str:
        key, iv = CryptoJS.evp_kdf(password.encode("utf-8"), salt)
        text   = AES.new(key, AES.MODE_CBC, iv).decrypt(cipher_text)

        return text[:-text[-1]].decode("utf-8")

    @staticmethod
    def encrypt(password: str, plain_text: str) -> str:
        salt = urandom(8)
        return b64encode(b"Salted__" + salt + CryptoJS.seal(password, plain_text, salt)[0]).decode("ascii")

    @staticmethod
    def decrypt(password: str, cipher_text: str) -> str:
        data = b64decode(cipher_text)
        return CryptoJS.open(password, data[16:], data[8:16])
