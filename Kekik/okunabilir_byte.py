# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

BIRIMLER = ("B", "KB", "MB", "GB", "TB", "PB")


def okunabilir_byte(boyut: int | float | None) -> str:
    """Bayt sayısını okunabilir biçime çevirir (1024 tabanı): 512 → "512 B", 2048 → "2.00 KB", 141557760 → "135.00 MB".
    `None` boş metin döner."""
    if boyut is None:
        return ""

    deger, say = float(boyut), 0
    # Yazılacak değere bakılır: 1.048.575 bayt "1024.00 KB" değil "1.00 MB"dir
    while abs(round(deger, 2)) >= 1024 and say < len(BIRIMLER) - 1:
        deger /= 1024
        say   += 1

    return f"{int(deger)} B" if say == 0 else f"{deger:.2f} {BIRIMLER[say]}"
