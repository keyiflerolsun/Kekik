# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Reklam engelleyici listelerinin genel kozmetik kuralına (`##.ad`, `###ad`; alan adsız) düşen sınıf ve kimlik adları: eklenti ya
da tarayıcı (Brave bölge listesi) o öğeyi her sitede `display: none` ile gizler. Bu adlar şablonda, CSS'te ve JS'te geçmez. Listeler
depoya girmez; her ad, kuralın geçtiği liste ve sürümle yazılır."""

from .varlik import owned
from .depo   import text
import re

# Liste taraması (AdGuard Turkish, EasyList, EasyPrivacy, Fanboy Annoyance/Social, uBO listeleri, Brave Specific): kodda gerçek
# çakışma yalnız `footer-links`ti (alt bilgi bağlantıları Brave'de görünmüyordu, ad `footer-group` oldu). Ötekiler aynı
# listelerde tek başına kural olan, bileşen adı olarak seçilmeye yakın adlar.
BLOCKED = {
    "footer-links"  : "AdGuard Turkish 2.0.69.61, ##.footer-links",
    "top-banner"    : "AdGuard Turkish 2.0.69.61, ###top-banner",
    "go-to-top"     : "Fanboy Annoyance 202611062225, ##.go-to-top",
    "to-top-button" : "Fanboy Annoyance 202611062225, ###to-top-button",
    "cookie-banner" : "Fanboy Annoyance 202611062225, ###cookie-banner",
    "share-buttons" : "Fanboy Social 202611070717, ###share-buttons",
    "share-bar"     : "Fanboy Social 202611070717, ##.share-bar",
    "social-share"  : "Fanboy Social 202611070717, ##.social-share",
    "social-links"  : "Fanboy Social 202611070717, ###social-links",
}
NAMED   = re.compile(r"(?<![\w-])(" + "|".join(map(re.escape, BLOCKED)) + r")(?![\w-])")


def filtered_names():
    return {path for path in owned() if path.endswith((".j2", ".css", ".js")) and NAMED.search(text(path))}
