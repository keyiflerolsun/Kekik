# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Ekran kırılımı: `@media` genişlikleri tek listeden (`breakpoints`) ve tek sözdizimiyle, düzen em, yazı boyu piksel sorgusunda."""

from .depo import text, setting
from .css  import DECLARED, block_end, sheets, plain
import re

LISTED  = re.compile(r"export const BREAKPOINTS = \[([\d.,\s]+)\]")
MEDIA   = re.compile(r"@media([^{;]*)\{")
WIDTH   = re.compile(r"\(([^()]*\bwidth\b[^()]*)\)")
RANGE   = re.compile(r"width < ([\d.]+)em|width >= ([\d.]+)em|([\d.]+)em <= width < ([\d.]+)em")
MIN_MAX = re.compile(r"(?:min|max)-width:\s*([\d.]+)em")
# Kırılımın piksel karşılığı: `width < 45em` ile `width < 720px` 16 px tabanda aynı eşiktir.
IN_PX   = re.compile(r"([\d.]+)px\b")
IN_EM   = re.compile(r"[\d.]em\b")
ROOT_PX = 16


def scale():
    return setting("breakpoints")


def breakpoints():
    """Kırılım listesi breakpoints.js'teki `BREAKPOINTS` dizisinden okunur: CSS ve JS aynı listeye bağlanır."""
    return {float(value) for value in LISTED.search(text(scale()))[1].split(",")} if scale() else set()


def width_conditions(query):
    """Sorgudaki genişlik koşulları; her biri listedeki değerle ve tek sözdizimiyle yazılır: aralık (alt sınır `>=`, üst sınır `<`),
    `min_max_width` ayarını açan projede `min-width` ve `max-width`."""
    syntax = MIN_MAX if setting("min_max_width") else RANGE
    return [syntax.fullmatch(condition.strip()) for condition in WIDTH.findall(query)]


def off_scale(query, scale):
    return any(not found or not {float(value) for value in found.groups() if value} <= scale for found in width_conditions(query))


def media_blocks(css):
    """`@media` sorguları ve içleri; içteki `@media` ayrıca döner."""
    for found in MEDIA.finditer(css):
        yield found[1], css[found.end():block_end(css, found.end()) - 1]


def broken_width(query, body, scale, strict):
    """Genişlik em sorgusuyla yazılır; yalnız `font-size` taşıyan sorgu pikselle de yazılabilir, eşiği listedeki bir kırılımın 16
    katıdır. em sorgusu yazısını büyüten okurda daha geniş ekranda açılır; yazıyı da o küçültürse büyütülen yazı geri küçülür:
    `strict` em sorgusunda yazı boyu bırakmaz. `font-size: 0` metni gizler, düzendir."""
    conditions = WIDTH.findall(query)
    pairs      = DECLARED.findall(body)
    sizes      = [name == "font-size" and value.strip() != "0" for name, value in pairs]
    if conditions and sizes and all(sizes) and not any(IN_EM.search(condition) for condition in conditions):
        return off_scale(IN_PX.sub(lambda px: f"{float(px[1]) / ROOT_PX:g}em", query), scale)

    return off_scale(query, scale) or strict and bool(conditions) and any(sizes)


def media_breakpoints():
    """Ekran genişliği `@media` sorguları kırılım listesinde (`@container` bileşen genişliğidir, kapsam dışı). Yazı boyunun em
    sorgusunda kalmaması `min_max_width` ayarını açan projede aranır."""
    scale, strict = breakpoints(), setting("min_max_width")
    return {path for path in sheets() if any(broken_width(query, body, scale, strict) for query, body in media_blocks(plain(path)))}
