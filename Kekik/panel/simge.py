# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Font Awesome alt kümesi: panelin kaynaklarında geçen `fa-*` simgelerini yerel yazı tipine ve CSS'e çevirir.

Tam paket (CSS ~57 KB, yazı tipi ~110 KB) panele girmez: ürün kendi kaynak dosyalarını verir, yalnız kullandığı glifler
yazı tipine ve CSS'e girer; üretim `simge_uret.uret`. `eksik` ürünün testi içindir: kaynakta olup CSS'te olmayan simge boş kare
çizer."""

from pathlib         import Path
from collections.abc import Iterable
import re

SURUM  = "7.0.0"
KAYNAK = f"https://cdnjs.cloudflare.com/ajax/libs/font-awesome/{SURUM}"
SINIF  = {"fa-solid"}  # Glif değil, ortak sınıf
AD_RE  = re.compile(r"\bfa-[a-z0-9-]+")


def kullanilan(kaynaklar: Iterable[Path]) -> list[str]:
    "Kaynak dosyalarda geçen simge adları (sunucu tabloları da simge adı taşıyabilir: hava kodu → simge)."
    adlar = set()
    for yol in kaynaklar:
        adlar |= set(AD_RE.findall(Path(yol).read_text()))

    return sorted(adlar - SINIF)


def eksik(kaynaklar: Iterable[Path], css: Path) -> list[str]:
    "Kaynakta geçip alt kümede olmayan simgeler; boş değilse `simge_uret.uret` yeniden koşmalı."
    metin = Path(css).read_text()
    return [ad for ad in kullanilan(kaynaklar) if not re.search(rf"^\.{re.escape(ad)} \{{ --fa:", metin, re.M)]
