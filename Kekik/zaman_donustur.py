# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

def zaman_donustur(saniye: int | float) -> str:
    # Önce yuvarlanır: 59,7 saniye "60 saniye" değil "1 dakika"dır
    dakika, saniye = divmod(round(saniye), 60)
    saat, dakika   = divmod(dakika, 60)
    gun, saat      = divmod(saat, 24)

    return ", ".join(f"{sayi} {birim}" for sayi, birim in ((gun, "gün"), (saat, "saat"), (dakika, "dakika"), (saniye, "saniye")) if sayi)
