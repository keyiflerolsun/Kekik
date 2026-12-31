# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Sonuçsuz aramaya adlarda karşılığı olan yakın yazılış ("balsac" → "balzac"). Eşikler gevşetilirse ilgisiz öneri gelir."""

from .fold              import fold, lower, words
from collections        import Counter, defaultdict
from dataclasses        import dataclass
from rapidfuzz          import process
from rapidfuzz.distance import OSA
import re

MAX_WORDS = 8
MIN_WORD  = 4  # Bundan kısa sözcük ne düzeltilir ne önerilir: tek harf başka bir sözcük yapar.
BEAM      = 20  # Çok sözcüklü aramada her adımda sürdürülen en iyi birleşim
# Çoğul, iyelik ve hâl ekleri; işaretsiz yazılışa uygulanır.
SUFFIX    = re.compile(
    r"(?:l[ae]r)?(?:[iu]m|[iu]n|[iu]miz|[iu]niz|s[iu]|[iu]|lari|leri)?"
    r"(?:n?[iu]n|n?d[ae]n?|n?t[ae]n?|y?[iu]|n[iu]|y?[ae]|n[ae]|yl[ae]|l[ae])?"
)


@dataclass(frozen=True, slots=True)
class Suggestion:
    text : str
    cost : int  # Düzeltilen harf sayısı; yalnız harf işareti ya da noktalama ayrıysa 0


def _allowance(word: str) -> int:
    """Düzeltilebilecek harf sayısı."""
    return 0 if len(word) <= MIN_WORD or word.isdigit() else 1 if len(word) < 10 else 2


class Suggester:
    """`ignored`: aramada atlanan sözcükler, `fold` edilmiş ("indir"). `sensitive`: arayan kendisi yazmadıkça önerilmeyen sözcüklerin deseni;
    `lower` edilmiş sözcüğün başında aranır."""

    def __init__(self, names=(), *, ignored: frozenset[str] = frozenset(), sensitive: re.Pattern | None = None):
        self._ignored, self._sensitive             = ignored, sensitive
        self._names, self._owners, self._spellings = [], defaultdict(set), defaultdict(Counter)
        for name in names:
            self.add(name)

    def add(self, name: str) -> None:
        self._names.append(name)
        for word in words(name):
            key = fold(word)
            self._owners[key].add(len(self._names) - 1)
            self._spellings[key][lower(word)] += 1

    def remove(self, name: str) -> None:
        """Listeden çıkan adın yazılışı önerilmez."""
        parts = words(name)
        index = next((owner for owner in self._owners.get(fold(parts[0]), ()) if self._names[owner] == name), None) if parts else None
        if index is None:
            return

        for word in parts:
            self._spellings[fold(word)][lower(word)] -= 1

        for key in set(map(fold, parts)):
            self._owners[key].discard(index)
            if not self._owners[key]:  # Adlarda kalmayan sözcük var sayılırsa yakını aranmaz
                del self._owners[key], self._spellings[key]

    def _candidates(self, word: str, anchored: bool) -> list[tuple[str, int]]:
        """Sözcüğün adlardaki karşılıkları ve uzaklığı. İlk harf doğru sayılır; `anchored`: aramanın başka sözcüğü adlarda var, dört harflide de
        bir yanlış denenir."""
        if word in self._owners:
            return [(word, 0)]

        found, limit = {}, _allowance(word) or int(anchored and len(word) == MIN_WORD and not word.isdigit())
        if limit:
            near  = process.extract(word, self._owners.keys(), scorer=OSA.distance, score_cutoff=limit, limit=60)
            found = {key : int(cost) for key, cost, _ in near if len(key) >= MIN_WORD and key[0] == word[0]}
            best  = min(found.values(), default=0)
            found = {key : cost for key, cost in found.items() if cost == best}

        for end in range(len(word) - 1, MIN_WORD - 1, -1):
            if word[:end] in self._owners and SUFFIX.fullmatch(word[end:]):
                found[word[:end]] = 1
                break

        return sorted(found.items(), key=lambda pair: (pair[1], -len(self._owners[pair[0]])))[:12]

    def _spell(self, keys: tuple[str, ...], owners: set[int]) -> str:
        """Gösterilen yazılış. Sözcükler aynı addan alınır: ad "Cennetin Dogusu" ise başka addaki "doğuşu" yazılmaz."""
        if len(keys) == 1:
            return self._spellings[keys[0]].most_common(1)[0][0]

        found = Counter()
        for owner in sorted(owners):
            forms = {fold(word) : lower(word) for word in words(self._names[owner])}
            found[" ".join(forms[key] for key in keys)] += 1

        return found.most_common(1)[0][0]

    def _flagged(self, text: str) -> set[str]:
        return {word[:2] for word in words(lower(text)) if self._sensitive.match(word)} if self._sensitive else set()

    def suggest(self, query: str) -> list[Suggestion]:
        """Sözcüklerinin hepsi aynı adda geçen yakın yazılışlar; az düzeltilen ve çok adda geçen önce."""
        wanted = [fold(word) for word in words(query)][:MAX_WORDS]
        wanted = [word for word in wanted if word not in self._ignored] or wanted
        if not wanted:
            return []

        anchored = any(word in self._owners and len(word) > 2 for word in wanted)
        paths    = [((), 0, None)]
        for word in wanted:
            candidates = self._candidates(word, anchored)
            grown      = [
                ((*keys, key), cost + extra, shared) for keys, cost, owners in paths for key, extra in candidates
                if (shared := self._owners[key] if owners is None else owners & self._owners[key])
            ]
            paths      = sorted(grown, key=lambda path: (path[1], -len(path[2])))[:BEAM]

        # Kısa sözcüğün birden çok komşusu varsa hangisinin kastedildiği bilinemez.
        if len(paths) > 1 and any(len(word) < 6 and word not in self._owners for word in wanted):
            return []

        allowed = self._flagged(query)
        texts   = [Suggestion(self._spell(keys, owners), cost) for keys, cost, owners in paths]

        return [item for item in texts if item.text != lower(query).strip() and self._flagged(item.text) <= allowed]
