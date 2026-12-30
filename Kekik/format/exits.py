# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Üç dilin ortak kuralı: akışı bitiren deyim (`return`, `raise`, `continue`, `break`; shell'de `exit`), aynı blokta öncesinde en az iki
deyim varsa boş satırla ayrılır; bir deyim varsa bitişik kalır. Bir de uzun işlev uyarısı."""

FUNC_LIMIT = 150
MIN_BEFORE = 2


def indent_of(line):
    return line[:len(line) - len(line.lstrip())]


def separate_exits(lines, exits, comment):
    """`exits`: ayrılacak deyimlerin (önceki deyimin bittiği satır, kendi satırı) çiftleri, 1'den sayılır. Üstteki aynı girintili yorum
    deyimle kalır, boşluk onun üstüne girer; daha içerideki yorum biten bloğundur."""
    rows = set()
    for end, start in exits:
        row, indent = start - 1, indent_of(lines[start - 1])
        while row > end and (above := lines[row - 1]).lstrip().startswith(comment) and indent_of(above) == indent:
            row -= 1

        if lines[row - 1].strip():
            rows.add(row)

    return [part for k, line in enumerate(lines) for part in (("\n", line) if k in rows else (line,))]


def long_functions(functions):
    """(ad, ilk satır, son satır) üçlülerinden uyarı satırı; uzunu yoksa boş liste."""
    found = [f"{name} ({end - start} satır, satır {start})" for name, start, end in functions if end - start > FUNC_LIMIT]
    return [f"uzun fonksiyon (>{FUNC_LIMIT}) → aşamalarına böl → {', '.join(found)}"] if found else []
