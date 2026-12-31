# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from base64    import b64decode, b64encode
from json      import dumps, loads
from os        import urandom
from .CryptoJS import CryptoJS

class AESManager:
    """CryptoJS şifrelemesinin JSON biçimi: `{"ct": şifreli metin, "iv": hex, "s": tuz (hex)}`."""

    @staticmethod
    def encrypt(plain_text: str, password: str) -> str:
        salt   = urandom(8)
        ct, iv = CryptoJS.seal(password, plain_text, salt)

        return dumps({"ct" : b64encode(ct).decode("ascii"), "iv" : iv.hex(), "s" : salt.hex()})

    @staticmethod
    def decrypt(crypted_data: str, password: str) -> str:
        data = loads(crypted_data)
        return CryptoJS.open(password, b64decode(data["ct"]), bytes.fromhex(data["s"]))
