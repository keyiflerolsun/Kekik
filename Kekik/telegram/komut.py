# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from functools import cached_property
import re

TANIMSIZ_KOMUT = "Bu komutu tanımıyorum. Komutları görmek için / yazın."

# Komut adı ASCII yazılır, üye Türkçe klavyeyle yazar: `yetiskin` adı `/yetişkin` ve `/YETİŞKİN` yazımını da tutar
HARFLER = {"c" : "[cç]", "g" : "[gğ]", "i" : "[iıİ]", "o" : "[oö]", "s" : "[sş]", "u" : "[uü]"}


def komut_deseni(bot_adi: str | None, *komutlar: str) -> re.Pattern:
    """`/komut değer`: önek `/`, `!` ya da `.`, büyük küçük harf fark etmez, değer ilk gruptadır (yoksa None). Telegram grupta komutu
    `/komut@bot` diye önerir: botun kendi adı kabul edilir, başka botun adıyla yazılan komut tutmaz."""
    adlar = "|".join("".join(HARFLER.get(harf, re.escape(harf)) for harf in komut) for komut in komutlar)
    ek    = f"(?:@{re.escape(bot_adi)})?" if bot_adi else ""
    return re.compile(rf"^\s*[!./](?:{adlar}){ek}(?:\s+(\S[\s\S]*?))?\s*$", re.IGNORECASE)


def yazilan_komut(metin: str) -> tuple[str, str | None] | None:
    """`/` ile başlayan komutun adı ve `@` ile seslendiği bot (yoksa None); metin komut değilse None."""
    komut = re.match(r"\s*/(\w+)(?:@(\w+))?(?=\s|$)", metin)
    return (komut[1], komut[2]) if komut else None


class Komutlar:
    """`Bot`'un komut kuralı: hangi komutlar var, üyenin yazdığı metin hangisine uyuyor, uymayana ne yanıt verilir."""

    @cached_property
    def komutlar(self) -> list[str]:
        """Kullanıcı komutları: `Command` altındaki `_` ile başlamayan eklentiler ve `start`. Yetkiliye iletilen
        mesaj süzgeci bunları komut sayar. Her mesajda sorulur, klasör bir kez taranır."""
        komutlar = [dosya.stem for dosya in self.eklenti_dosyalari() if "Command" in dosya.parts and not dosya.stem.startswith("_")]
        return sorted(set(komutlar) | {"start"})

    def komut(self, *adlar: str) -> re.Pattern:
        """Komutun deseni: `events.NewMessage(pattern=bot.komut("ara"))`. Değer `event.pattern_match[1]`'dedir."""
        return komut_deseni(self.ad, *adlar)

    def komut_mu(self, metin: str) -> bool:
        """Metin bu bota yazılmış bir komut mu: bilinen komut ya da `/` ile başlayan herhangi biri."""
        komut = yazilan_komut(metin)
        return bool(self.komut(*self.komutlar).match(metin)) or (komut is not None and (komut[1] or self.ad).lower() == self.ad.lower())

    def tanimsiz_mi(self, event) -> bool:
        """Üyenin bu bota yazdığı, karşılığı olmayan komut mu. Grupta yalnız `/komut@bot` bu bota yazılmıştır, `/komut` başka botun olabilir.
        Yetkilinin komutları `komutlar`'da olmadığı için yetkili dışarıda kalır."""
        metin = event.raw_text or ""
        komut = yazilan_komut(metin)
        if komut is None or event.sender_id in self.ayar.yetkili or not (event.is_private or komut[1]):
            return False

        return self.komut_mu(metin) and not self.komut(*self.komutlar).match(metin)

    async def _tanimsiz_komut(self, event) -> None:
        """Olayı günlüğe yazar, özel sohbette yol gösterir; grupta sessiz kalır."""
        await self.log_yolla(event)
        if event.is_private:
            await event.reply(TANIMSIZ_KOMUT)
