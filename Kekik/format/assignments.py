# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Ardışık atamaların hizası (`ad : tip = değer`). `=` aynı sütundadır, `+=` gibi işleçler ona bitişik yazılır. Öbeğin satırı
(satır, devam mı) çiftidir: çok satırlı atamanın devam satırı öbeği bitirmez, sahibinin değeriyle birlikte kayar."""

from .text  import LIMIT, OPENERS, code_of, line_context, shifted, split_comment
from typing import NamedTuple
import re

ASSIGNMENT = re.compile(r"^(\s*)([\w\d_\.]+)\s*(?::\s*([^=]+?))?\s*(?:(//|\*\*|<<|>>|[-+*/%&|^@])?=\s*(.+))?$")
STATEMENTS = (
    "def ", "class ", "async ", "if ", "elif ", "else:", "else :", "while ", "for ", "return ", "yield ", "try:", "try :", "except", "finally", "with ",
    "case ", "raise ", "@", "#",
)


class Row(NamedTuple):
    indent  : str
    name    : str
    hint    : str
    sign    : str  # artırmalı atamanın işleci (`+=` için `+`)
    value   : str
    comment : str
    column  : int | None


def _is_comment(line):
    return line.strip().startswith("#")


def _parsed(line):
    code, comment = split_comment(line.rstrip())
    match         = ASSIGNMENT.match(code)
    # Tip kısmında tırnak varsa yakalanan `=` metnin içinde olabilir (Literal["a=b"])
    if not match or re.search("[\"']", match[3] or ""):
        return None

    hint, value = (match[3] or "").strip(), (match[5] or "").strip()

    return Row(match[1], match[2], hint, match[4] or "", value, comment, match.start(5) if value else match.start(3) if hint else None)


def _aligned(block):
    """Öbeğin ortak hizalı satırları; bir satırı bile atama diye okunmuyorsa öbek olduğu gibi kalır."""
    plain = [line for line, _ in block]
    rows  = {k : _parsed(line) for k, (line, continued) in enumerate(block) if not continued and not _is_comment(line)}
    if len(rows) < 2 or None in rows.values():
        return plain

    name_width, hint_width = (max(len(row[field]) for row in rows.values()) for field in (1, 2))
    # Tipi olmayan satırın değeri de aynı sütunda başlar
    typed = name_width + (hint_width + 3 if hint_width else 0)
    equal = 1 + max(typed, *(len(row.name) + len(row.sign) for row in rows.values()))

    out, shift = [], 0
    for k, (line, continued) in enumerate(block):
        if k not in rows:
            out.append(shifted(line, shift) if continued else line)
            continue

        row, shift = rows[k], 0
        left       = f"{row.name:<{name_width}} : {row.hint}" if row.hint else row.name
        text       = f"{row.indent}{left:<{equal - len(row.sign)}}{row.sign}= {row.value}" if row.value else f"{row.indent}{left}"
        # Asılı girintili atamanın (`x = f(` ile biten) devam satırları kendi girintisindedir, hizayla kaymaz
        if row.column is not None and not row.value.endswith(OPENERS):
            shift = text.rfind(row.value or row.hint) - row.column

        if row.comment:
            text = f"{text.rstrip()}  {row.comment.strip()}"

        out.append(text.rstrip() + "\n")

    return out


def _fits(block):
    plain = {line for line, _ in block}
    return all(len(line.rstrip("\n")) <= LIMIT or line in plain for line in _aligned(block))


def _segments(block):
    """Her atama, devam satırları ve önündeki yorumla ayrı parçadır."""
    segments = []
    for line, continued in block:
        if segments and (continued or _is_comment(segments[-1][-1][0]) and not segments[-1][-1][1]):
            segments[-1].append((line, continued))
        else:
            segments.append([(line, continued)])

    return segments


def _packed(block):
    """Öbek ortak hizada satır sınırını aşarsa sığdığı yere kadar birleşir, kalanı kendi hizasını kurar."""
    out, group = [], []
    for segment in _segments(block):
        if group and not _fits(group + segment):
            out  += _aligned(group)
            group = []

        group += segment

    return out + _aligned(group)


def align_assignments_and_types(lines):
    """Ardışık `ad : tip = değer` satırlarını hizalar."""
    out, block        = [], []
    depths, in_string = line_context(lines)
    for k, line in enumerate(lines):
        stripped = line.strip()
        # Üç tırnağı açan ve kapatan satır da metindir: "söylenir : …" tip ipucu sanılıp öbeğin hizasını bozuyordu
        textual  = in_string[k] or '"""' in stripped or "'''" in stripped
        if block and (depths[k] == 0 and _is_comment(line) and not textual or depths[k] > 0 and not in_string[k]):
            block.append((line, depths[k] > 0))
            continue

        code = code_of(line)
        if textual or depths[k] or stripped.startswith(STATEMENTS) or not ("=" in code or ":" in code):
            out  += [*_packed(block), line]
            block = []

            continue

        if block and _indent(block[0][0]) != _indent(line):
            out  += _packed(block)
            block = []

        block.append((line, False))

    return out + _packed(block)


def _indent(line):
    return len(line) - len(line.lstrip())
