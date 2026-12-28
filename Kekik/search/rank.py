# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from .fold           import fold, lower
from collections.abc import Callable
import re


def _stepper(query: str) -> Callable[[str], int]:
    word = re.compile(rf"(?<!\w){re.escape(query)}(?!\w)")

    def step(text: str) -> int:
        if query not in text:
            return 5
        if text == query:
            return 0
        if text.startswith(query):
            return 1 if word.match(text) else 2
        return 3 if word.search(text) else 4

    return step


def ranker(query: str, key: Callable[[str], str] = fold) -> Callable[[str, str], tuple[int, int]]:
    """Adın sıralama anahtarı: aranan söz adın kendisi (0), adın ilk sözü (1), adın başındaki harfler (2), içinde söz (3), içinde harf (4),
    sözcükleri dağınık (5). Eşitlikte aynı ölçü aramanın yazıldığı hâliyle: "as" arayana "As", "Aş"tan önce gelir.

    Dönen işlev adı ve `key` edilmiş hâlini alır; `key` hangi harflerin ayrı sayılacağını belirler."""
    query        = " ".join(query.split())
    plain, typed = _stepper(key(query)), _stepper(lower(query))
    return lambda name, folded: (plain(folded), typed(lower(name)))
