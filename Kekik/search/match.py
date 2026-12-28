# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from .fold           import fold
from collections.abc import Callable
from string          import ascii_lowercase
import re

# `fold`un aynı karaktere indirdiği yazımlar: "s" → "sŚśŜŝŞşŠšȘș"
SPELLINGS = {char : char + "".join(other for other in map(chr, range(0xC0, 0x250)) if fold(other) == char) for char in ascii_lowercase} | {"'" : "'’‘"}


def matcher(query: str) -> Callable[[str], bool]:
    """Aranan sözcüklerin hepsi, sırasına bakılmadan, `fold` edilmiş adda geçiyor mu; boş arama hiçbir adı bulmaz."""
    wanted = fold(query).split()
    return lambda folded: bool(wanted) and all(word in folded for word in wanted)


def pattern(text: str) -> str:
    """Adı `fold` etmeden, veritabanında arayan için: metnin işaretli ve işaretsiz yazımlarını tutan regex. Büyük harf için `i` seçeneği ister."""
    return "".join(f"[{SPELLINGS[folded]}]" if (folded := fold(char)) in SPELLINGS else re.escape(char) for char in text)
