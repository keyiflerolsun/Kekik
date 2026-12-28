# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

import re

HARFLER = re.compile(r"[^\W\d_]+")
BUYUK   = str.maketrans("ıi", "Iİ")
KUCUK   = str.maketrans("Iİ", "ıi")

class unicode_tr(str):
    """Büyük ve küçük harf çevirisi Türkçe olan metin: "i" ↔ "İ", "ı" ↔ "I"."""

    def lower(self):
        return unicode_tr(str.lower(self.translate(KUCUK)))

    def upper(self):
        return unicode_tr(str.upper(self.translate(BUYUK)))

    def replace(self, *args, **kwargs):
        return unicode_tr(str.replace(self, *args, **kwargs))

    def capitalize(self):
        return unicode_tr(unicode_tr(self[:1]).upper() + unicode_tr(self[1:]).lower())

    def title(self):
        # Harf dizisi başına: "anti-ilaç" → "Anti-İlaç"
        return unicode_tr(HARFLER.sub(lambda dizi: dizi[0][0].translate(BUYUK).title() + dizi[0][1:], " ".join(self.lower().split())))
