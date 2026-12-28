# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

class HexCodec:
    """Metin ↔ kaçışlı hex dizisi ("\\x41\\x42")."""

    @staticmethod
    def encode(utf8_string: str) -> str:
        return "".join(f"\\x{byte:02x}" for byte in utf8_string.encode("utf-8"))

    @staticmethod
    def decode(escaped_hex: str) -> str:
        """Kaçışlı hex olmayan metin çözülmez, ASCII dışı harfleri kaçışlı yazılıp döner."""
        text = escaped_hex.strip().replace("\\X", "\\x")
        if not text.startswith("\\x"):
            return text.encode("unicode_escape").decode("ascii")

        return bytes.fromhex(text.replace("\\x", "")).decode("utf-8")
