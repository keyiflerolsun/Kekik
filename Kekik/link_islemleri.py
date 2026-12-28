# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

import re

# Parantez dışındaki harfler tek tek ilerler: iç içe tekrar, sonu eşleşmeyen uzun metinde üstel süre tutar
LINK    = re.compile(
    r"\b(?:https?://|www\d{0,3}[.]|[a-z0-9.\-]+[.][a-z]{2,}/)"
    r"(?:[^\s()<>]|\((?:[^\s()<>]|\([^\s()<>]+\))*\))*"
    r"(?:\((?:[^\s()<>]|\([^\s()<>]+\))*\)|[^\s`!()\[\]{};:'\".,<>?«»“”‘’])",
    re.IGNORECASE,
)
YOUTUBE = re.compile(
    r"https?://(?:(?:www|m|music)\.)?"
    r"(?:youtu\.be/|youtube(?:-nocookie)?\.com/(?:watch\?(?:[^\s#]*&)?v=|shorts/|live/|embed/))[\w-]+"
)

def link_ayikla(link: str) -> list[str]:
    """Metindeki linkleri liste halinde verir."""
    return LINK.findall(link)

def youtube_link_mi(link: str) -> bool:
    return bool(YOUTUBE.match(link))
