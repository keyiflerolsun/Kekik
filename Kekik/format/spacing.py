# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Boş satır düzeni: satır ve dosya sonu, üst üste boşluk, biten bloğun ardı."""

import ast


def clean_whitespace(lines):
    """Satır ve dosya sonundaki boşluğu alır."""
    lines = [line.rstrip() + "\n" for line in lines]
    while lines and lines[-1] == "\n":
        lines.pop()

    return lines


def collapse_blank_lines(lines):
    """Üst üste ikiden çok boş satırı ikiye indirir."""
    return [line for k, line in enumerate(lines) if k < 2 or any(row.strip() for row in lines[k - 2:k + 1])]


def _block_ends(tree):
    """Ardından aynı düzeyde deyim gelen çok satırlı blokların (son satırı, girintisi) çiftleri."""
    for node in ast.walk(tree):
        for field in ("body", "orelse", "finalbody"):
            siblings = getattr(node, field, None)
            if not isinstance(siblings, list):  # `lambda` ve `a if b else c` tek ifade taşır
                continue

            for block in siblings[:-1]:
                if (hasattr(block, "body") or hasattr(block, "cases")) and block.end_lineno > block.lineno:
                    yield block.end_lineno, block.col_offset


def separate_blocks(lines):
    """Biten if, for, with, try … bloğu ile aynı düzeydeki sonraki deyim arasına boş satır koyar. Bloğun sonundaki girintili yorum
    bloğundur, sonraki deyimin yorumu deyimle kalır."""
    try:
        tree = ast.parse("".join(lines))
    except SyntaxError:
        return lines

    ends = set()
    for end, indent in _block_ends(tree):
        while (note := lines[end]).lstrip().startswith("#") and len(note) - len(note.lstrip()) > indent:
            end += 1

        if lines[end].strip():
            ends.add(end)

    return [row for k, line in enumerate(lines) for row in (("\n", line) if k in ends else (line,))]
