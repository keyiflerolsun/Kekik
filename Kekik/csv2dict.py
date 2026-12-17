# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from csv import reader

def csv2dict(dosya_adi:str) -> list[dict[str, str]]:
    with open(dosya_adi, "r", encoding="utf-8") as dosya:
        csv_veri = reader(dosya)

        basliklar = next(csv_veri)
        icerik    = list(csv_veri)

    return [dict(zip(basliklar, satir)) for satir in icerik]
