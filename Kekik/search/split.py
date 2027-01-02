# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kesme işaretinin üç yazılışı: "Kur'an", "Kur an", "Kuran"."""

from .fold           import fold
from collections.abc import Callable
import re

# Tek başına sözcük olmayan, `fold` edilmiş ekler ve takılar: "Laura nın", "Fususu l-Hikem", "Don t". "da", "de", "tur" gibi sözcükler ve çoğu kez
# ad kısaltması olan harfler ("Judith R") burada yoktur.
TAILS = frozenset("nin nun un yi yu ye den dan ten tan deki daki teki taki yle lar ler lari leri larin lerin dir tir nci l t s".split())
PAIRS = frozenset({"kur an", "vak asi"})  # kesmesi sözcüğün içinde olanlar


def spaced(word: str) -> set[str]:
    """Sözcüğün adda boşlukla bölünmüş olabilecek hâlleri; yazılan kesmenin yeri listede aranmaz."""
    bare  = word.replace("'", "")
    parts = ((bare[:index], bare[index:]) for index in range(1, len(bare)))
    found = {f"{stem} {tail}" for stem, tail in parts if tail in TAILS and len(stem) > 2 or f"{stem} {tail}" in PAIRS}

    return found | {word.replace("'", " ").strip()} if "'" in word.strip("'") else found


def joiner(query: str) -> tuple[str, Callable[[str], str]]:
    """Aramanın kesmesiz hâli ve `fold` edilmiş adı aynı yazılışa getiren işlev."""
    words  = fold(query).split()
    joined = {form : word.replace("'", "") for word in words for form in spaced(word)}
    split  = re.compile(rf"(?<!\w)(?:{'|'.join(map(re.escape, joined))})(?!\w)")

    def join(folded: str) -> str:
        if any(form in folded for form in joined):
            folded = split.sub(lambda found: joined[found[0]], folded)

        return folded.replace("'", "")

    return " ".join(words).replace("'", ""), join
