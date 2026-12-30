# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Görsel girintiyle bölünmüş ya da satır sınırını aşan parantezin yeniden yazımı."""

from .text  import CLOSERS, LIMIT, OPENERS, STRING_ENDS, STRING_STARTS, hanging, line_context, shifted
from typing import NamedTuple
import io, re, tokenize

LAYOUT = (tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER, tokenize.COMMENT)
TAIL   = re.compile(r"[,)\]}]*(?:\s*->\s*.+)?:?")
ROUNDS = 64


class Source(NamedTuple):
    lines  : list
    code   : list  # yorum ve satır sonu dışındaki token'lar
    fixed  : set  # yorum ya da çok satırlı metin taşıyan satır numaraları: parantezi olduğu gibi kalır
    depths : list


def _read(lines):
    tokens = list(tokenize.generate_tokens(io.StringIO("".join(lines)).readline))
    fixed  = {tok.start[0] for tok in tokens if tok.type == tokenize.COMMENT}
    for tok in tokens:
        if tok.start[0] != tok.end[0] and tok.type != tokenize.NEWLINE:
            fixed.update(range(tok.start[0], tok.end[0] + 1))

    return Source(lines, [tok for tok in tokens if tok.type not in LAYOUT], fixed, line_context(lines)[0])


def _spans(source):
    """Yazımı değişebilecek parantezler, dıştan içe: görsel bölünmüş olan ve sınırı aşan tek satırdaki."""
    code, spans, stack, within = source.code, [], [], 0
    for i, tok in enumerate(code):
        within += (tok.type in STRING_STARTS) - (tok.type in STRING_ENDS)
        if within or tok.type != tokenize.OP:
            continue

        if tok.string in OPENERS:
            stack.append(i)
        elif tok.string in CLOSERS and stack:
            start  = stack.pop()
            row    = code[start].start[0]
            visual = tok.start[0] > row and start + 1 < i and code[start + 1].start[0] == row
            if visual or tok.start[0] == row and len(source.lines[row - 1].rstrip()) > LIMIT:
                spans.append((start, i))

    return sorted(spans, key=lambda span: code[span[0]].start)


def _items(code, start, end):
    """Parantezin öğeleri (ilk, son token) ve kavrayış mı. Kavrayışta öğe for/if yan tümcesidir: hedefteki virgül (`for a, b in`) öğe
    ayırmaz. İlk for'dan önceki if koşullu ifadedir, yan tümce değil."""
    items, depth, first, comprehension = [], 0, start + 1, False
    for i in range(start + 1, end + 1):
        tok = code[i]
        if i < end and tok.type == tokenize.OP:
            depth += (tok.string in OPENERS) - (tok.string in CLOSERS)

        clause = depth == 0 and i < end and tok.type == tokenize.NAME and (
            tok.string == "async" or tok.string == "for" and code[i - 1].string != "async" or comprehension and tok.string == "if"
        )
        comma  = depth == 0 and not comprehension and tok.type == tokenize.OP and tok.string == ","
        if not (clause or comma or i == end):
            continue

        if first < i:
            items.append((code[first], code[i - 1]))

        comprehension = comprehension or clause
        first         = i if clause else i + 1

    return items, comprehension


def _one_line(source, start, end):
    """Parantez tek satıra inince satırın tamamı; hiza boşluğu teke iner, f-string içi aynı kalır. Satırlar arası bitişik metin
    (`"a "` altında `"b"`) varsa None: tek satırda okunmaz."""
    lines, code = source.lines, source.code
    pairs       = list(zip(code[start:end], code[start + 1:end + 1]))
    begins      = (tokenize.STRING, *STRING_STARTS)
    ends        = (tokenize.STRING, *STRING_ENDS)
    if any(b.type in begins and a.type in ends and b.start[0] > a.end[0] for a, b in pairs):
        return None

    joined, within = lines[code[start].start[0] - 1][:code[start].end[1]], 0
    for a, b in pairs:
        within += (a.type in STRING_STARTS) - (a.type in STRING_ENDS)
        if b.start[0] > a.end[0]:
            joined += "" if a.string in OPENERS or b.string in CLOSERS else " "
        else:
            gap     = lines[a.end[0] - 1][a.end[1]:b.start[1]]
            joined += gap if within else re.sub(r" {2,}", " ", gap)

        joined += b.string

    return joined + lines[code[end].start[0] - 1][code[end].end[1]:].rstrip()


def _opened(source, start, end, items, comprehension):
    """Asılı girinti: her öğe kendi satırında, sahibinin girintisi +4; çok satırlı öğenin devam satırları öğeyle birlikte kayar."""
    lines, brace, close = source.lines, source.code[start], source.code[end]
    indent              = re.match(r"\s*", lines[brace.start[0] - 1]).group()
    trailing            = source.code[end - 1].string == ","
    pad                 = " " * (len(indent) + 4)
    out                 = [lines[brace.start[0] - 1][:brace.end[1]]]
    for n, (a, b) in enumerate(items):
        rows     = lines[a.start[0] - 1:b.end[0]]
        rows[-1] = rows[-1][:b.end[1]]
        out     += [pad + rows[0][a.start[1]:], *(shifted(row, len(pad) - a.start[1]) for row in rows[1:])]
        if not comprehension and (n < len(items) - 1 or trailing):
            out[-1] += ","

    out.append(indent + close.string + lines[close.start[0] - 1][close.end[1]:])

    return [row.rstrip() + "\n" for row in out]


def _rewritten(source, start, end):
    """Parantezin yeni satırları; sığıyorsa tek satır, sığmıyorsa asılı girinti, dokunulmayacaksa None."""
    lines, code = source.lines, source.code
    row, last   = code[start].start[0], code[end].start[0]
    tail        = lines[last - 1][code[end].end[1]:].rstrip()
    # İçinde asılı yazılmış yapı yazarın bölmesidir: birleşirse hiza boşlukları tek satıra taşınır, açılırsa girintisi kayar
    authored    = any(source.depths[k] > 0 and hanging(lines, source.depths, k) for k in range(row, last))
    if authored or not TAIL.fullmatch(tail) or not source.fixed.isdisjoint(range(row, last + 1)):
        return None

    items, comprehension = _items(code, start, end)
    if last > row:
        joined = _one_line(source, start, end)
        if joined is None:
            return None

        # Tek satırda son virgül gereksizdir; tek öğeli demetin `(a,)` virgülü demeti kurar, kalır
        if code[end - 1].string == "," and not (code[start].string == "(" and len(items) == 1):
            close  = len(joined) - len(tail) - 1
            joined = joined[:close].rstrip()[:-1] + joined[close:]

        if len(joined) <= LIMIT:
            return [joined + "\n"]

    return _opened(source, start, end, items, comprehension) if len(items) > 1 else None


def explode_visual_brackets(lines):
    """Görsel girintiyle bölünmüş parantezi (`f(a, b=1,` altında parantez hizasında `c=2)`) sığıyorsa tek satıra birleştirir, sığmıyorsa
    asılı girintiye açar; sınırı aşan tek satırın dış parantezi de açılır. İç içe yapı dıştan içe, değişiklik kalmayana dek tur tur
    açılır. Yorum ya da çok satırlı metin taşıyan, tek öğeli ya da kapanışından sonra kod kalan parantez olduğu gibi kalır."""
    for _ in range(ROUNDS):
        try:
            source = _read(lines)
        except (tokenize.TokenError, SyntaxError):
            return lines

        edits, taken = [], 0
        for start, end in _spans(source):
            row, last = source.code[start].start[0], source.code[end].start[0]
            if row > taken and (new := _rewritten(source, start, end)) is not None:
                edits.append((row, last, new))
                taken = last

        if not edits:
            return lines

        for row, last, new in reversed(edits):
            lines[row - 1:last] = new

    return lines
