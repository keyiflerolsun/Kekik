# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from .fold           import fold
from .split          import joiner, spaced
from collections.abc import Callable
from string          import ascii_lowercase
import re

# `fold`un aynı karaktere indirdiği yazımlar: "s" → "sŚśŜŝŞşŠšȘș"
SPELLINGS = {char : char + "".join(other for other in map(chr, range(0xC0, 0x250)) if fold(other) == char) for char in ascii_lowercase} | {"'" : "'’‘"}


def matcher(query: str) -> Callable[[str], bool]:
    """Aranan sözcüklerin hepsi, sırasına bakılmadan, `fold` edilmiş adda geçiyor mu; boş arama hiçbir adı bulmaz. Kesmeli, boşluklu ve
    bitişik yazılış birbirini bulur ("Kur'an", "Kur an", "Kuran")."""
    wanted       = fold(query).split()
    joined, join = joiner(query)
    parts        = [(word, re.compile(rf"(?<!\w){re.escape(word)}")) for word in joined.split()]
    forms        = [(word.replace("'", ""), *spaced(word)) for word in wanted]

    def matches(folded: str) -> bool:
        for word in wanted:
            if word not in folded:
                break
        else:
            return bool(wanted)

        # Adların çoğu burada elenir: birleştirme her adda yapılsa 89 bin adlık arama üç kat uzuyordu
        if "'" not in folded:
            for word in forms:
                for form in word:
                    if form in folded:
                        break
                else:
                    return False

        name = join(folded)

        # Kesmesi atılan ad sözcüğün başından tutar: "kini" arayana "Güntekin'in" gelmez
        return bool(parts) and all(word in folded or start.search(name) for word, start in parts)

    return matches


def pattern(text: str) -> str:
    """Adı `fold` etmeden, veritabanında arayan için: metnin işaretli ve işaretsiz yazımlarını tutan regex. Büyük harf için `i` seçeneği ister."""
    return "".join(f"[{SPELLINGS[folded]}]" if (folded := fold(char)) in SPELLINGS else re.escape(char) for char in text)
