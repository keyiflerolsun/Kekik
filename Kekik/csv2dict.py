# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from csv import reader

def csv2dict(dosya_adi: str) -> list[dict[str, str]]:
    # utf-8-sig: Excel'in başa yazdığı BOM ilk başlığın adına karışmaz
    with open(dosya_adi, encoding="utf-8-sig", newline="") as dosya:
        satirlar = list(reader(dosya))

    if not satirlar:
        return []

    basliklar, *icerik = satirlar
    return [dict(zip(basliklar, satir)) for satir in icerik]
