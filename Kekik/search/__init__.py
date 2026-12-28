# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Ad listesinde arama.

Paket yapısı:
    fold.py    : harfi ve işareti ayırmayan yazılış, Türkçe küçük harf, sözcükler
    match.py   : aranan sözcüklerin hepsini taşıyan adlar, veritabanında arayanın deseni
    rank.py    : bulunan adların sırası
    suggest.py : sonuçsuz aramaya yakın yazılış (`Kekik[search]` ister)

Kullanım:
    >>> from Kekik.search import fold, matcher, ranker
    >>>
    >>> matches, rank = matcher("kurk"), ranker("kurk")
    >>> sorted((name for name in names if matches(fold(name))), key=lambda name: rank(name, fold(name)))
"""

from .fold  import fold, lower, words
from .match import matcher, pattern
from .rank  import ranker
