# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Koordinatın adresi: ülke, il, ilçe ve mahalle; `str(adres)` "İstanbul, Beyoğlu, Gümüşsuyu" verir."""

from Kekik.konsol   import konsol
from collections    import OrderedDict
from typing         import NamedTuple
from urllib.parse   import urlencode
from urllib.request import Request, urlopen
import asyncio, json, time

ZAMAN_ASIMI = 5
ARALIK      = 1  # Servisler saniyede tek istek ister.
_sira       = asyncio.Lock()
_son_istek  = 0.0
_sorgular   = OrderedDict()  # yuvarlanmış koordinat → görev: aynı konumu günlük ve eklenti ayrı ayrı sorsa da servise bir istek gider


class Adres(NamedTuple):
    ulke    : str | None
    il      : str | None
    ilce    : str | None  # Türkiye'de merkez ilçe "Merkez"dir.
    mahalle : str | None
    turkiye : bool

    def __str__(self) -> str:
        parcalar = (None if self.turkiye else self.ulke, self.il, self.ilce, self.mahalle)
        return ", ".join(dict.fromkeys(filter(None, parcalar)))


def _nominatim(yanit: dict) -> dict:
    return yanit.get("address") or {}


def _photon(yanit: dict) -> dict:
    return next((yer["properties"] for yer in yanit.get("features") or ()), {})


# Sırayla sorulur; sonraki yalnız önceki yanıt vermeyince ya da ilçeyi bulamayınca denenir. İkisi de anahtarsızdır. Photon köylerde çoğu
# kez boş döner, bu yüzden yedektir. (adres, sorgu, adresin yeri, ülke kodu alanı, il alanları, ilçe alanları, mahalle alanları)
SERVISLER = (
    (
        "https://nominatim.openstreetmap.org/reverse", {"format" : "jsonv2", "accept-language" : "tr"}, _nominatim,
        "country_code", ("province", "state"), ("town", "county", "city", "district"), ("suburb", "neighbourhood", "quarter", "village", "hamlet"),
    ),
    ("https://photon.komoot.io/reverse", {}, _photon, "countrycode", ("state",), ("city", "county"), ("district", "locality")),
)


def _sor(servis: tuple, enlem: float, boylam: float) -> Adres | None:
    adres, sorgu, yer, ulke_kodu, *alanlar = servis
    istek                                  = Request(f"{adres}?{urlencode(sorgu | {'lat' : enlem, 'lon' : boylam})}", headers={"User-Agent" : "Kekik"})
    with urlopen(istek, timeout=ZAMAN_ASIMI) as yanit:
        veri = yer(json.load(yanit))

    if not veri:  # Adresi olmayan nokta (açık deniz)
        return None

    il, ilce, mahalle = (next((veri[alan] for alan in adlar if veri.get(alan)), None) for adlar in alanlar)
    turkiye           = str(veri.get(ulke_kodu)).lower() == "tr"
    if turkiye and il and ilce in (il, f"{il} Merkez"):  # Merkez ilçe "Tokat Merkez" ya da yalnız "Tokat" diye gelir.
        ilce = "Merkez"

    return Adres(veri.get("country"), il, ilce, mahalle, turkiye)


async def _adres_bul(enlem: float, boylam: float) -> Adres | None:
    global _son_istek
    bulunan = None
    for servis in SERVISLER:
        try:
            async with _sira:
                await asyncio.sleep(max(0, _son_istek + ARALIK - time.monotonic()))
                _son_istek = time.monotonic()
                adres      = await asyncio.to_thread(_sor, servis, enlem, boylam)
        except Exception as hata:
            konsol.log("Konum servisi yanıt vermedi", {"servis" : servis[0].split("/")[2], "hata" : f"{type(hata).__name__}: {hata}"}, "uyari")
            continue

        if adres and (adres.ilce or not adres.turkiye):
            return adres

        bulunan = bulunan or adres

    return bulunan


async def konum_adresi(enlem: float, boylam: float) -> Adres | None:
    """Noktanın adresi; servisler yanıt vermezse ya da noktanın adresi yoksa None. Servise ~100 m'ye yuvarlanmış nokta gider."""
    nokta = (round(enlem, 3), round(boylam, 3))
    if (gorev := _sorgular.get(nokta)) is None or gorev.cancelled() or (gorev.done() and gorev.result() is None):
        gorev = _sorgular[nokta] = asyncio.create_task(_adres_bul(*nokta))
        while len(_sorgular) > 64:
            _sorgular.popitem(last=False)

    # Bekleyenlerden biri vazgeçerse öteki yanıtsız kalmasın.
    return await asyncio.shield(gorev)
