# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Python kaynağını satır satır okuyan ortak yardımcılar: metin ve yorum sınırı, parantez derinliği, devam satırlarının kayması."""

from itertools import groupby
import io, re, tokenize

# f-string ve t-string tek STRING token'ı değil, START…END arası parçalı gelir
STRING_STARTS = {tokenize.FSTRING_START, tokenize.TSTRING_START}
STRING_ENDS   = {tokenize.FSTRING_END, tokenize.TSTRING_END}
OPENERS       = ("(", "[", "{")
CLOSERS       = (")", "]", "}")
TRIPLES       = ('"""', "'''")
# Metnin önündeki harfler (`rb`, `f`); adın son harfi önek değildir
PREFIX = re.compile(r"(?:^|\W)([a-zA-Z]{1,2})$")
# Satır sınırı: hiza bu sütunu aşan satır üretmez
LIMIT  = 160


def _formatted(line, start):
    """`start`taki tırnağın önünde f-string ya da t-string öneki var mı?"""
    prefix = PREFIX.search(line[max(0, start - 3):start])
    return bool(prefix and set(prefix[1].lower()) & {"f", "t"})


def _string_end(line, start):
    """`start`taki tırnakla açılan metnin bittiği yer; satırda kapanmıyorsa satır sonu. Kaçışlı tırnak metni bitirmez."""
    formatted = _formatted(line, start)
    mark      = line[start:start + 3] if line.startswith(TRIPLES, start) else line[start]
    i         = start + len(mark)
    while i < len(line):
        if line.startswith(mark, i):
            return i + len(mark)

        if line[i] == "\\":
            # f-string'de ters bölüden sonraki süslü parantez yine yer tutucudur
            i += 1 if formatted and line.startswith(("{", "}"), i + 1) else 2
        elif formatted and line.startswith("{{", i):
            i += 2
        elif formatted and line[i] == "{":
            i = _field_end(line, i + 1)
        else:
            i += 1

    return len(line)


def _field_end(line, i):
    """f-string yer tutucusunun (`{değer:biçim}`) kapandığı yerin ardı. Değerdeki metin dıştakiyle aynı tırnağı taşıyabilir."""
    depth, spec = 0, False
    while i < len(line):
        ch = line[i]
        if ch in "\"'" and not spec:
            i = _string_end(line, i)
            continue

        if ch == "}" and not depth:
            return i + 1

        if spec and ch == "{":
            i = _field_end(line, i + 1)
            continue

        spec   = spec or (ch == ":" and not depth)
        depth += 0 if spec else (ch in OPENERS) - (ch in CLOSERS)
        i     += 1

    return len(line)


def scan(line):
    """Satırın metin dışında kalan karakterleri: (sıra, karakter). f-string'in yer tutucuları da metindir."""
    i = 0
    while i < len(line):
        if line[i] in "\"'":
            i = _string_end(line, i)
        else:
            yield i, line[i]
            i += 1


def split_comment(line):
    """Satırın (sağı kırpılmış kodu, yorumu)."""
    start = next((i for i, ch in scan(line) if ch == "#"), len(line))
    return line[:start].rstrip(), line[start:]


def code_of(line):
    return split_comment(line)[0]


def top_level(code, wanted):
    """`wanted` karakterinin parantez ve metin dışındaki yerleri."""
    depth = 0
    for i, ch in scan(code):
        depth += (ch in OPENERS) - (ch in CLOSERS)
        if ch == wanted and depth == 0:
            yield i


def bracket_delta(line):
    """Metin ve yorum dışındaki parantezlerin denge farkı."""
    return sum((ch in OPENERS) - (ch in CLOSERS) for _, ch in scan(code_of(line)))


def line_context(lines):
    """Her satır için (satır başındaki parantez derinliği, satır bir metnin içinde mi başlıyor) listeleri.

    Satır satır regex çok satırlı metnin içini koddan ayıramaz: docstring'deki `a=b` atama, metindeki `(` açık parantez sanılır.
    Ayrıştırılamayan (yarım) kaynakta üçlü tırnak sayımına düşülür."""
    deltas, inside, starts, first = [0] * (len(lines) + 2), [False] * len(lines), 0, 0
    try:
        for tok in tokenize.generate_tokens(io.StringIO("".join(lines)).readline):
            if tok.type in STRING_STARTS:
                first   = first if starts else tok.start[0]
                starts += 1
            elif tok.type in STRING_ENDS:
                starts -= 1
                if not starts:
                    inside[first:tok.end[0]] = [True] * (tok.end[0] - first)
            elif starts:
                continue  # f-string içindeki { } yer tutucuları kod parantezi değildir
            elif tok.type == tokenize.STRING:
                inside[tok.start[0]:tok.end[0]] = [True] * (tok.end[0] - tok.start[0])
            elif tok.type == tokenize.OP:
                deltas[tok.start[0]] += (tok.string in OPENERS) - (tok.string in CLOSERS)
    except (tokenize.TokenError, SyntaxError):
        return _rough_context(lines)

    depths = [0] * len(lines)
    for k in range(1, len(lines)):
        depths[k] = depths[k - 1] + deltas[k]

    return depths, inside


def _rough_context(lines):
    depths, inside, depth, within = [], [], 0, False
    for line in lines:
        depths.append(depth)
        inside.append(within)
        if not within:
            depth += bracket_delta(line)

        if (line.count('"""') + line.count("'''")) % 2:
            within = not within

    return depths, inside


def opener_of(depths, k):
    """`k` satırını içine alan en içteki parantezin açıldığı satır."""
    return max(j for j in range(k) if depths[j] < depths[k])


def hanging(lines, depths, k):
    """`k` satırını içine alan en içteki parantez kendi satırının sonunda mı açıldı (asılı girinti)? Değilse satır görsel
    girintili devam satırıdır: argümanlar parantezin açıldığı satırda başlamış, bu satır onların hizasındadır."""
    return code_of(lines[opener_of(depths, k)]).endswith(OPENERS)


def shifted(text, shift):
    """Satırı sağa kaydırır; eksi kayma girintiden fazlasını yemez."""
    return " " * shift + text if shift >= 0 else text[min(-shift, len(text) - len(text.lstrip(" "))):]


def carry(lines, out, delta, depths, in_string):
    """Hizası değişen satırın değerine bağlı devam satırlarını kaydırır (`delta`: satırın değer sütununun kayması). Devam satırı
    sahibinin değeriyle kayar: aynı derinlikte bitmemiş değerin (`"a" : "x "` altında `"y",`) ya da görsel parantezin satırı.
    Asılı parantezin satırı yalnız sahibinin girinti kaymasını alır."""
    shift, previous = [0] * len(lines), {}
    for k, line in enumerate(lines):
        stripped = line.strip()
        if depths[k] == 0 or in_string[k] or not stripped or stripped.startswith("#"):
            continue

        before = previous.get(depths[k])
        if before is not None and not stripped.startswith(CLOSERS) and not code_of(lines[before]).endswith((",", *OPENERS)):
            shift[k] = shift[before] + delta[before]
        else:
            owner    = opener_of(depths, k)
            shift[k] = shift[owner] + (0 if hanging(lines, depths, k) else delta[owner])

        previous = {depth : row for depth, row in previous.items() if depth < depths[k]} | {depths[k] : k}
        out[k]   = shifted(out[k], shift[k])

    return out


def rewrite_runs(lines, belongs, rewrite):
    """`belongs(sıra, satır)` diyen ardışık satırları öbek öbek `rewrite`tan geçirir, ötekiler yerinde kalır."""
    out = []
    for member, run in groupby(enumerate(lines), key=lambda item: bool(belongs(*item))):
        block = [line for _, line in run]
        out  += rewrite(block) if member else block

    return out
