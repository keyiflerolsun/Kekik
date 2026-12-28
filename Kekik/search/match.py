# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from .fold           import fold
from collections.abc import Callable


def matcher(query: str) -> Callable[[str], bool]:
    """Aranan sözcüklerin hepsi, sırasına bakılmadan, `fold` edilmiş adda geçiyor mu; boş arama hiçbir adı bulmaz."""
    wanted = fold(query).split()
    return lambda folded: bool(wanted) and all(word in folded for word in wanted)
