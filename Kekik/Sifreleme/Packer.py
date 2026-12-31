# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from functools import lru_cache
import re

class Packer:
    """Dean Edwards'ın P.A.C.K.E.R. biçimindeki JavaScript'i çözer: gövdedeki her sözcük, sembol tablosundaki sırasının kodudur."""

    PACKED_PATTERN  = re.compile(
        r"\}\s*\(\s*['\"](.*?)['\"],\s*(\d+),\s*(\d+),\s*['\"](.*?)['\"]\.split\(['\"]\\?\|['\"]\)",
        re.IGNORECASE | re.DOTALL
    )
    # JS paketleyicisinin `\w`'si ASCII'dir, "ü1ç" içindeki `1` ayrı bir koddur
    REPLACE_PATTERN = re.compile(r"\b\w+\b", re.ASCII)
    ALPHABET        = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
    INDICATORS      = (".split('|')", '.split("|")', "function(p,a,c,k,e,", "function(p, a, c, k, e, ")

    @staticmethod
    def clean_escape_sequences(source: str) -> str:
        return source.replace("\\\\", "\\").replace("\\'", "'").replace('\\"', '"')

    @staticmethod
    def extract_arguments(source: str) -> tuple[str, list[str], int, int]:
        """(gövde, sembol tablosu, taban, sembol sayısı)"""
        if not (match := Packer.PACKED_PATTERN.search(source)):
            raise ValueError(f"P.A.C.K.E.R. biçimi bulunamadı: {source[:100]}")

        payload, radix, count, symbols = match.groups()

        return payload, symbols.split("|"), int(radix), int(count)

    @staticmethod
    def encode(index: int, radix: int) -> str:
        """Sembol sırasının paketleyicideki kodu."""
        code = ""
        while True:
            index, digit = divmod(index, radix)
            code          = Packer.ALPHABET[digit] + code
            if not index:
                return code

    @staticmethod
    @lru_cache(maxsize=64)
    def codes(radix: int, count: int) -> dict[str, int]:
        if not 2 <= radix <= len(Packer.ALPHABET):
            raise ValueError(f"Desteklenmeyen taban: {radix}")

        return {Packer.encode(index, radix) : index for index in range(count)}

    @staticmethod
    def lookup_symbol(match: re.Match, symtab: list[str], radix: int) -> str:
        """Kodun sembolü; tabloda olmayan ya da sembolü boş kod olduğu gibi kalır."""
        index = Packer.codes(radix, len(symtab)).get(match[0])
        return match[0] if index is None else symtab[index] or match[0]

    @staticmethod
    def unpack(source: str) -> str:
        payload, symbols, radix, _ = Packer.extract_arguments(Packer.clean_escape_sequences(source))
        return Packer.REPLACE_PATTERN.sub(lambda match: Packer.lookup_symbol(match, symbols, radix), payload)

    @staticmethod
    def detect_packed(source: str) -> bool:
        return any(mark in source for mark in Packer.INDICATORS) or bool(Packer.PACKED_PATTERN.search(source))
