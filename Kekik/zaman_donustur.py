# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

# https://github.com/Skuzzy_xD/TelePyroBot

def sure2saniye(zaman: str) -> int:
    return sum(int(dilim) * 60 ** say for say, dilim in enumerate(reversed(zaman.split(":"))))

def zaman_donustur(saniye: int | float) -> str:
    # Önce yuvarlanır: 59,7 saniye "60 saniye" değil "1 dakika"dır
    dakika, saniye = divmod(round(saniye), 60)
    saat, dakika   = divmod(dakika, 60)
    gun, saat      = divmod(saat, 24)

    return ", ".join(f"{sayi} {birim}" for sayi, birim in ((gun, "gün"), (saat, "saat"), (dakika, "dakika"), (saniye, "saniye")) if sayi)
