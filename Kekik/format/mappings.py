# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Anahtar ile değerin hizası: sözlük anahtarları, tek satırlık sözlükler ve çağrının adlı argümanları."""

from .signatures import in_signature
from .text       import CLOSERS, LIMIT, OPENERS, carry, hanging, line_context, opener_of, rewrite_runs, scan, split_comment
from collections import defaultdict
from itertools   import groupby
import re

KEY     = re.compile(r'^(\s*)(f?"[^"]*"|f?\'[^\']*\')\s*:\s*(.+)$')
WRAPPER = re.compile(r'^(\s*)\{\s*("[^"]*"|\'[^\']*\')\s*:\s*(.*?)\s*\}(,?)\s*$')
KEYWORD = re.compile(r"^(\s+)(\w+)\s*=(?!=)\s*(\S.*)$")


def align_dictionaries(lines):
    """Sözlük anahtarlarını hizalar. Hiza grubu aynı parantezin anahtarlarıdır: iç sözlük kendi hizasındadır, araya iç sözlük ya da
    yorum girse de dış sözlüğün anahtarları birlikte hizalanır."""
    depths, in_string = line_context(lines)
    parsed, groups    = {}, defaultdict(list)
    for k, line in enumerate(lines):
        if in_string[k] or depths[k] == 0:
            continue

        code, comment = split_comment(line.rstrip())
        if match := KEY.match(code):
            parsed[k] = (match, comment)
            groups[opener_of(depths, k)].append(k)

    out, delta = list(lines), [0] * len(lines)
    for keys in groups.values():
        if len(keys) < 2:
            continue

        width   = max(len(parsed[k][0][2]) for k in keys)
        aligned = {}
        for k in keys:
            match, comment = parsed[k]
            aligned[k]     = f"{match[1]}{match[2]:<{width}} : {match[3].strip()}{f'  {comment.strip()}' if comment else ''}\n"

        # Hiza satırı sınırın dışına itecekse grup olduğu gibi kalır
        if any(len(aligned[k].rstrip("\n")) > LIMIT >= len(lines[k].rstrip("\n")) for k in keys):
            continue

        for k in keys:
            match    = parsed[k][0]
            out[k]   = aligned[k]
            delta[k] = len(match[1]) + width + 3 - match.start(3)

    return carry(lines, out, delta, depths, in_string)


def _spaced(code):
    """İç içe yapı taşıyan tek satırlık sözlükte `:` çevresine boşluk koyar; düz `{"x": y}`, dilim ve biçim belirteci aynı kalır."""
    stack, nested, colons = [], False, []
    for i, ch in scan(code):
        if ch in OPENERS:
            nested = nested or "{" in stack
            stack.append(ch)
        elif ch in CLOSERS:
            stack = stack[:-1]
        elif ch == ":" and stack[-1:] == ["{"] and code[i + 1:i + 2] != "=":
            colons.append(i)

    if not nested or not colons:
        return code

    parts = [code[start:end] for start, end in zip([0, *(i + 1 for i in colons)], [*colons, len(code)])]
    parts = [part if n == 0 else part.lstrip(" ") for n, part in enumerate(parts)]

    return " : ".join([*(part.rstrip(" ") for part in parts[:-1]), parts[-1]])


def space_inline_dict_colons(lines):
    out, quote = [], None
    for line in lines:
        text  = line.rstrip("\n")
        start = next((i for i, ch in scan(text) if ch == "#"), len(text))
        code  = text[:start]
        if quote:
            quote = None if quote in code else quote
        else:
            quote  = next((mark for mark in ('"""', "'''") if code.count(mark) % 2), None)
            spaced = code if quote else _spaced(code)
            if spaced != code:
                note = text[start:].strip()
                line = f"{spaced.rstrip()}{f'  {note}' if note else ''}\n"

        out.append(line)

    return out


def _aligned_wrappers(block):
    rows = [WRAPPER.match(line.rstrip()).groups() for line in block]
    # Yalnız değeri iç içe yapı olan satırlar hizalanır; düz {"a": 1} aynı kalır
    if len(rows) < 2 or len({row[0] for row in rows}) > 1 or not any("{" in row[2] or "[" in row[2] for row in rows):
        return block

    width = max(len(row[1]) for row in rows)

    return [f"{indent}{{{key:<{width}} : {value}}}{comma}\n" for indent, key, value, comma in rows]


def align_wrapper_dicts(lines):
    """Ardışık tek anahtarlı sözlük satırlarını (`{"ad" : {...}},`) hizalar."""
    _, in_string = line_context(lines)
    return rewrite_runs(lines, lambda k, line: not in_string[k] and WRAPPER.match(line.rstrip()), _aligned_wrappers)


def _aligned_keywords(block):
    """Aynı girintideki ardışık argümanlar kendi içinde hizalanır; aradaki yorum satırı öbeği bölmez."""
    rows   = [KEYWORD.match(line.rstrip()) for line in block]
    widths = {}
    for _, run in groupby([k for k, row in enumerate(rows) if row], key=lambda k: rows[k][1]):
        run     = list(run)
        widths |= dict.fromkeys(run, max(len(rows[k][2]) for k in run))

    return [f"{row[1]}{row[2]:<{widths[k]}} = {row[3]}\n" if row else line for k, (line, row) in enumerate(zip(block, rows))]


def align_kwargs(lines):
    """Asılı girintili çağrının satır başına bir yazılmış adlı argümanlarını hizalar. Görsel girintide (`f(a, b=1,` ardından parantez
    hizasında `c=2)`) devam satırı hizalanırsa aynı çağrıda iki yazım olur, orada kalır. İmzanın parametreleri `align_signatures`ındır."""
    depths, in_string = line_context(lines)

    def belongs(k, line):
        if depths[k] == 0 or in_string[k] or not (line.strip().startswith("#") or KEYWORD.match(line)):
            return False

        return hanging(lines, depths, k) and not in_signature(lines, depths, k)

    out   = rewrite_runs(lines, belongs, _aligned_keywords)
    value = re.compile(r"^\s*\w+\s*=\s*")
    # Değeri sonraki satırlara süren argümanın devam satırı değerle kayar
    delta = [len(value.match(new)[0]) - len(value.match(old)[0]) if new != old and value.match(old) else 0 for old, new in zip(lines, out)]

    return carry(lines, out, delta, depths, in_string)
