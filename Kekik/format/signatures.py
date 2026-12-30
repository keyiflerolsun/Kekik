# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Satır başına bir yazılmış fonksiyon parametrelerinin hizası (`ad : tip = değer`), atamalarla aynı kural."""

from .text       import LIMIT, carry, code_of, hanging, line_context, opener_of, split_comment, top_level
from collections import defaultdict
from typing      import NamedTuple
import re

SIGNATURE = re.compile(r"^\s*(?:async\s+)?def\s+\w+\s*(?:\[.*\])?\s*\($")
NAME      = re.compile(r"^(\s*)(\*{0,2}\w+)\s*$")


class Parameter(NamedTuple):
    indent  : str
    name    : str
    hint    : str
    value   : str
    comma   : str
    comment : str
    column  : int  # değerin, değeri yoksa tipin sütunu


def in_signature(lines, depths, k):
    """`k` satırı doğrudan `def ad(` parantezinin içinde mi?"""
    return depths[k] > 0 and SIGNATURE.match(code_of(lines[opener_of(depths, k)])) is not None


def _column(code, start):
    return start + len(code[start:]) - len(code[start:].lstrip())


def _parsed(line):
    """Satırın parametresi; tek başına ad (`self,`, `*,`) ya da değerin devam satırıysa None."""
    code, comment = split_comment(line.rstrip())
    comma         = "," if code.endswith(",") else ""
    code          = code.removesuffix(",").rstrip()
    equal         = next(top_level(code, "="), len(code))
    colon         = next(top_level(code[:equal], ":"), equal)
    match         = NAME.match(code[:colon])
    if not match or colon == len(code):
        return None

    hint, value = code[colon + 1:equal].strip(), code[equal + 1:].strip()

    return Parameter(match[1], match[2], hint, value, comma, comment.strip(), _column(code, (equal if value else colon) + 1))


def _aligned(rows):
    """Parametrelerin (yeni satır, değerin kayması) çiftleri. Tip sütununun genişliğini yalnız değeri olan satırlar belirler."""
    name_width = max(len(row.name) for row in rows)
    hint_width = max((len(row.hint) for row in rows if row.value), default=0)
    out        = []
    for row in rows:
        text = f"{row.indent}{row.name:<{name_width}}"
        if row.hint:
            text += f" : {row.hint:<{hint_width}}" if row.value else f" : {row.hint}"
        elif hint_width:
            text += " " * (hint_width + 3)  # tipi olmayan parametrenin değeri de aynı sütunda başlar

        if row.value:
            text += f" = {row.value}"

        column = len(text) - len(row.value or row.hint)
        out.append((f"{text}{row.comma}{f'  {row.comment}' if row.comment else ''}\n", column - row.column))

    return out


def align_signatures(lines):
    """Her imzanın parametreleri birlikte hizalanır; araya `self`, `*` ya da yorum girse de öbek bölünmez."""
    depths, in_string = line_context(lines)
    signatures        = defaultdict(list)
    for k, line in enumerate(lines):
        if not in_string[k] and in_signature(lines, depths, k) and hanging(lines, depths, k):
            signatures[opener_of(depths, k)].append(k)

    out, delta = list(lines), [0] * len(lines)
    for keys in signatures.values():
        # Bir satırda birden çok parametre yazarın bölmesidir, imza olduğu gibi kalır
        if any(next(top_level(code_of(lines[k]).removesuffix(","), ","), None) is not None for k in keys):
            continue

        rows = {k : row for k in keys if (row := _parsed(lines[k]))}
        if not rows:
            continue

        aligned = dict(zip(rows, _aligned(list(rows.values()))))
        # Hiza satırı sınırın dışına itecekse imza olduğu gibi kalır
        if any(len(text.rstrip("\n")) > LIMIT >= len(lines[k].rstrip("\n")) for k, (text, _) in aligned.items()):
            continue

        for k, (text, shift) in aligned.items():
            out[k], delta[k] = text, shift

    return carry(lines, out, delta, depths, in_string)
