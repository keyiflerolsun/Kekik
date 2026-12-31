# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

import re

TANIMSIZ_KOMUT = "Bu komutu tanımıyorum. Komutları görmek için / yazın."

# Komut adı ASCII yazılır, üye Türkçe klavyeyle yazar: `yetiskin` adı `/yetişkin` ve `/YETİŞKİN` yazımını da tutar
HARFLER = {"c" : "[cç]", "g" : "[gğ]", "i" : "[iıİ]", "o" : "[oö]", "s" : "[sş]", "u" : "[uü]"}


def komut_deseni(bot_adi: str | None, *komutlar: str, degersiz: bool = False) -> re.Pattern:
    """`/komut değer`: önek `/`, `!` ya da `.`, büyük küçük harf fark etmez, değer ilk gruptadır (yoksa None). Telegram grupta komutu
    `/komut@bot` diye önerir: botun kendi adı kabul edilir, başka botun adıyla yazılan komut tutmaz. `degersiz` desen, yanında yazı
    olan komutu tutmaz."""
    adlar = "|".join("".join(HARFLER.get(harf, re.escape(harf)) for harf in komut) for komut in komutlar)
    ek    = f"(?:@{re.escape(bot_adi)})?" if bot_adi else ""
    deger = "" if degersiz else r"(?:\s+(\S[\s\S]*?))?"

    return re.compile(rf"^\s*[!./](?:{adlar}){ek}{deger}\s*$", re.IGNORECASE)


def yazilan_komut(metin: str) -> tuple[str, str | None] | None:
    """`/` ile başlayan komutun adı ve `@` ile seslendiği bot (yoksa None); metin komut değilse None."""
    komut = re.match(r"\s*/(\w+)(?:@(\w+))?(?=\s|$)", metin)
    return (komut[1], komut[2]) if komut else None


class Komutlar:
    """`Bot`'un komut kuralı: hangi komutlar var, üyenin yazdığı metin hangisine uyuyor, uymayana ne yanıt verilir."""

    def __init__(self):
        self._adlar = {}  # komut adı → yalnız yetkili mi kullanır

    @property
    def komutlar(self) -> list[str]:
        """Üyelerin kullanabildiği komutlar; yetkili komutları burada yoktur."""
        return sorted(ad for ad, yetkili in self._adlar.items() if not yetkili)

    def desen(self, *adlar: str, degersiz: bool = False) -> re.Pattern:
        """Komutun yazılışlarını tutan desen; kendi süzgecini yazan işleyici kullanır. Değer ilk gruptadır."""
        return komut_deseni(self.ad, *adlar, degersiz=degersiz)

    def kayitli_mi(self, metin: str) -> bool:
        """Metin bu botun bir komutu mu; yetkilinin komutları da sayılır."""
        return bool(self._adlar and self.desen(*self._adlar).match(metin))

    def komut_mu(self, metin: str) -> bool:
        """Metin bu bota yazılmış bir komut mu: botun komutu ya da `/` ile başlayan herhangi biri."""
        komut = yazilan_komut(metin)
        return self.kayitli_mi(metin) or (komut is not None and (komut[1] or self.ad).lower() == self.ad.lower())

    def tanimsiz_mi(self, event) -> bool:
        """Üyenin bu bota yazdığı, karşılığı olmayan komut mu. Grupta yalnız `/komut@bot` bu bota yazılmıştır, `/komut` başka botun olabilir.
        Yetkilinin komutları `komutlar`'da olmadığı için yetkili dışarıda kalır."""
        metin = event.raw_text or ""
        komut = yazilan_komut(metin)
        if komut is None or event.sender_id in self.ayar.yetkili or not (event.is_private or komut[1]):
            return False

        return self.komut_mu(metin) and not (self.komutlar and self.desen(*self.komutlar).match(metin))

    async def _tanimsiz_komut(self, event) -> None:
        """Olayı günlüğe yazar, özel sohbette yol gösterir; grupta sessiz kalır."""
        await self.log_yolla(event)
        if event.is_private:
            await event.reply(TANIMSIZ_KOMUT)
