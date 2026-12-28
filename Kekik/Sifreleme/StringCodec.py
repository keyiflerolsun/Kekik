# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from base64 import b64decode, b64encode, urlsafe_b64encode
import codecs

class StringCodec:
    """Base64 ve ROT13 kodlama."""

    @staticmethod
    def atob(encoded_string: str) -> str:
        return b64decode(encoded_string).decode("utf-8")

    @staticmethod
    def btoa(plain_text: str) -> str:
        return b64encode(plain_text.encode("utf-8")).decode("ascii")

    @staticmethod
    def b64url_encode(data: bytes) -> str:
        """URL uyumlu, dolgusuz Base64."""
        return urlsafe_b64encode(data).rstrip(b"=").decode("ascii")

    @staticmethod
    def b64url_decode(text: str) -> bytes:
        """URL uyumlu ya da standart harfli Base64; eksik dolgu tamamlanır."""
        return b64decode(text.replace("-", "+").replace("_", "/") + "=" * (-len(text) % 4))

    @staticmethod
    def rtt(input_string: str) -> str:
        """ROT13: uygulayan ve çözen aynı işlemdir."""
        return codecs.encode(input_string, "rot13")

    @staticmethod
    def decode(encoded_string: str) -> str:
        """Önce ROT13, ardından Base64 çözer."""
        return StringCodec.atob(StringCodec.rtt(encoded_string))

    @staticmethod
    def encode(plain_text: str) -> str:
        """Önce Base64 kodlar, ardından ROT13 uygular."""
        return StringCodec.rtt(StringCodec.btoa(plain_text))
