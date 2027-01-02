# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from .fold           import fold, lower
from .split          import joiner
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

    Dönen işlev adı ve `key` edilmiş hâlini alır; `key` hangi harflerin ayrı sayılacağını belirler. Aranan sözcükleri o harflerle taşımayan ad
    ötekilerin ardından, `fold` edilmiş hâlinin basamağıyla gelir (6 ve sonrası). Yalnız kesmesi ayrı yazıldığı için tutmayan ad ("kuran",
    "Kur an") kesmesiz hâlinin basamağıyla, en erken 1."""
    query               = " ".join(query.split())
    keyed               = key(query)
    plain, loose, typed = _stepper(keyed), _stepper(fold(keyed)), _stepper(lower(query))
    wanted              = keyed.split()
    joined, join        = joiner(query)
    bare                = _stepper(joined)

    def rank(name: str, folded: str) -> tuple[int, int]:
        if all(word in folded for word in wanted):
            step = plain(folded)
        elif key is fold:
            step = max(1, bare(join(folded)))
        else:
            step = 6 + loose(fold(folded))

        return step, typed(lower(name))

    return rank
