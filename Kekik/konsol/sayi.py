# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Türkçe sayı ayracı: konsol ve uygulama aynı biçimi okur (binlik ayracın tek yeri)."""

# Türkçe sayı ayraçları: binlik ".", ondalık "," (Python biçimindeki "," ve "." yer değiştirir).
SEPARATORS = str.maketrans(",.", ".,")


def thousands(value, precision: int | None = None):
    """Türkçe binlik ayraçlı sayı (12.345); `precision` verilince ondalık hanesi sabittir (2 → 1.234,50)."""
    return f"{value:,}".translate(SEPARATORS) if precision is None else f"{value:,.{precision}f}".translate(SEPARATORS)
