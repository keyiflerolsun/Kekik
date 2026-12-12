# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Türkçe sayı ayracı: konsol ve uygulama aynı biçimi okur (binlik ayracın tek yeri)."""

# Türkçe sayı ayraçları: binlik ".", ondalık "," (Python biçimindeki "," ve "." yer değiştirir).
SEPARATORS = str.maketrans(",.", ".,")


def thousands(value):
    """Türkçe binlik ayraçlı sayı (12.345)."""
    return f"{value:,}".translate(SEPARATORS)
