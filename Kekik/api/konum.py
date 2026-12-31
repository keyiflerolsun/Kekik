# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""IP konumu: üç dış sağlayıcıdan sırayla ülke, il, ilçe, isp, şirket ve ağ; başarılı sonuç süreçte bir saat tutulur. İstek satırının
konum metni (`location_parts`) ve ağ numarası (`asn_of`) da buradan."""

from ipaddress import ip_address
from time      import monotonic
from .gorev    import prune_bounded_cache, cache_miss_protection
from ..http    import HttpClient

LOCATION_TTL     = 60 * 60
LOCATION_LIMIT   = 10_000
# 3 sağlayıcı sırayla denenir; en kötü durumda kayıt ~4,5 sn gecikir (arka planda).
LOCATION_TIMEOUT = 1.5


# Sırayla denenir: ip-api dakikada 45 istekle sınırlı, aşınca öteki sağlayıcılara düşülür. Sağlayıcı başına ad, adres, "kayıt yok"
# yanıtı ve alanların (`_FIELDS` sırasıyla) yanıttaki adı.
_FIELDS                                              = ("ulke", "il", "ilce", "isp", "sirket", "host")
_PROVIDERS                                           = (
    (
        "ip-api.com",
        "http://ip-api.com/json/{ip}?fields=status,country,regionName,city,isp,org,as",
        lambda veri: veri.get("status") == "fail",
        ("country", "regionName", "city", "isp", "org", "as"),
    ),
    ("ipapi.co", "https://ipapi.co/{ip}/json/", lambda veri: bool(veri.get("error")), ("country_name", "region", "city", "org", "org", "asn")),
    ("ipinfo.io", "https://ipinfo.io/{ip}/json", lambda veri: "bogon" in veri or not veri.get("country"), ("country", "region", "city", "org", "org", "org")),
)
_LOCATIONS : dict[str, tuple[float, dict[str, str]]] = {}


@cache_miss_protection
async def _locate(ip: str) -> dict[str, str]:
    # Sağlayıcı hatası yutulmaz: hepsi düşerse nedenleri istek satırının konum alanına yazılır.
    nedenler = []
    async with HttpClient("Kekik", timeout=LOCATION_TIMEOUT) as istemci:
        for ad, adres, kayit_yok, alanlar in _PROVIDERS:
            try:
                veri = (await istemci.get(adres.format(ip=ip))).json()
            except Exception as hata:
                nedenler.append(f"{ad}: {type(hata).__name__}")
                continue

            if kayit_yok(veri):
                nedenler.append(f"{ad}: kayıt yok")
                continue

            return {alan : veri.get(kaynak) or "" for alan, kaynak in zip(_FIELDS, alanlar, strict=True)}

    return {"hata" : "Konum bulunamadı (" + "; ".join(nedenler) + ")"}


async def ip_location(ip: str) -> dict[str, str]:
    """IP'nin ülke, il, ilçe, isp, şirket ve ağ (host) bilgisi; bulunamazsa nedeniyle `{"hata": ...}` (`Yerel IP`, `Geçersiz IP`,
    `Konum bulunamadı (<sağlayıcı>: <neden>; …)`). Başarılı sonuç süreçte bir saat tutulur; başarısız sonuç tutulmaz (tek bir geçici
    sağlayıcı hatası IP'yi bir saat konumsuz bırakmasın). Aynı IP'nin eş zamanlı soruları tek dış sorguda birleşir. Yerel ya da
    geçersiz IP dışarı sorulmaz: ip-api boş IP'de sunucunun kendi konumunu döner."""
    if (kayit := _LOCATIONS.get(ip)) and kayit[0] > monotonic():
        return kayit[1]

    try:
        if not ip_address(ip).is_global:
            return {"hata" : "Yerel IP"}
    except ValueError:
        return {"hata" : "Geçersiz IP"}

    veri = await _locate(ip)
    if "hata" not in veri:
        _LOCATIONS.pop(ip, None)
        _LOCATIONS[ip] = (monotonic() + LOCATION_TTL, veri)
        prune_bounded_cache(_LOCATIONS, LOCATION_LIMIT)

    return veri


def location_parts(detay: dict[str, str]) -> tuple[str, ...]:
    if "hata" in detay or not detay.get("ulke"):
        return ()

    il   = detay["il"].replace(" Province", "")
    ilce = detay["ilce"]

    return (detay["ulke"], il, *([ilce] if il != ilce else []), " ".join(detay["host"].split()[1:4]))


def asn_of(detay: dict[str, str]) -> str | None:
    # Üç sağlayıcının ağ alanı da "AS<numara> <ad>" ile başlar; konum metni adı yazar, numarayı ayrı alan taşır.
    ilk = (detay.get("host") or "").split()[:1]
    return ilk[0] if ilk and ilk[0][:2] == "AS" and ilk[0][2:].isdigit() else None
